#!/usr/bin/env python3
"""App server: serves index.html and keeps the trees in files shared by all devices.

    python3 server.py          # http://localhost:8080
    python3 server.py test     # self-check

Environment: APP_PASSWORD, HOST (127.0.0.1), PORT (8080), DATA_DIR (data). Docs: docs/aplikacja.md
"""
import base64, binascii, hashlib, hmac, json, os, re, sys, threading, time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP = Path(__file__).resolve().parent
TREE_ID = re.compile(r'[A-Za-z0-9_-]{1,80}')
FILE_ID = re.compile(r'[0-9a-f]{64}')
MAX_BODY = 50 * 1024 * 1024
SNAPSHOT_EVERY = 600      # seconds between history snapshots of a tree that is being edited
SNAPSHOT_KEEP = 200       # snapshots kept per tree
IMAGE_MAGIC = ((b'\xff\xd8\xff', 'image/jpeg'), (b'\x89PNG\r\n', 'image/png'), (b'GIF8', 'image/gif'), (b'BM', 'image/bmp'))


class Conflict(Exception):
    """The stored tree is not the version the client was editing; args[0] is the stored revision."""


def revision(data):
    # A content hash, so edits made directly to the file are noticed too.
    return hashlib.sha256(data).hexdigest() if data is not None else ''


def person_count(data):
    try: return len(json.loads(data)['persons'])
    except (ValueError, KeyError, TypeError): return 0


class Store:
    def __init__(self, data_dir):
        self.trees = Path(data_dir) / 'trees'
        self.history = self.trees / 'history'
        self.files = self.trees / 'files'
        self.lock = threading.Lock()
        for d in (self.history, self.files): d.mkdir(parents=True, exist_ok=True)
        self._write(self.trees / '.write-test', b'')
        (self.trees / '.write-test').unlink()

    @staticmethod
    def _read(path):
        try: return path.read_bytes()
        except FileNotFoundError: return None

    @staticmethod
    def _write(path, data):
        """Atomic: a crash leaves either the old or the new file, never half of one."""
        tmp = path.with_name(path.name + '.tmp')
        with open(tmp, 'wb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)

    def list(self):
        found = [(p.stem, self._read(p)) for p in sorted(self.trees.glob('*.json')) if TREE_ID.fullmatch(p.stem)]
        return [{'id': i, 'rev': revision(data)} for i, data in found if data is not None]

    def get(self, tree_id):
        return self._read(self.trees / f'{tree_id}.json')

    def _snapshot(self, tree_id, data, force):
        folder = self.history / tree_id
        folder.mkdir(exist_ok=True)
        old = sorted(folder.glob('*.json'))
        if old and not force and time.time() - old[-1].stat().st_mtime < SNAPSHOT_EVERY: return
        self._write(folder / (datetime.now(timezone.utc).strftime('%Y-%m-%dT%H-%M-%S-%f') + 'Z.json'), data)
        for p in old[:max(0, len(old) + 1 - SNAPSHOT_KEEP)]: p.unlink()

    def put(self, tree_id, data, base_rev, force_snapshot=False):
        tree = json.loads(data)
        if not isinstance(tree, dict) or tree.get('id') != tree_id or not isinstance(tree.get('persons'), list):
            raise ValueError('not a tree')
        with self.lock:
            current = self.get(tree_id)
            if revision(current) != base_rev: raise Conflict(revision(current))
            if current is not None and current != data:
                self._snapshot(tree_id, current, force_snapshot or len(tree['persons']) < person_count(current))
            self._write(self.trees / f'{tree_id}.json', data)
        return revision(data)

    def delete(self, tree_id):
        with self.lock:
            current = self.get(tree_id)
            if current is None: return
            self._snapshot(tree_id, current, True)
            (self.trees / f'{tree_id}.json').unlink()

    def add_file(self, data):
        """Attachments are stored once, under their hash, and never removed: old snapshots may still use them."""
        file_id = hashlib.sha256(data).hexdigest()
        with self.lock:
            if not (self.files / file_id).exists(): self._write(self.files / file_id, data)
        return file_id

    def get_file(self, file_id):
        return self._read(self.files / file_id)


def image_type(data):
    """Only real images get an image type; anything else is served as a download, never as a page."""
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP': return 'image/webp'
    return next((mime for magic, mime in IMAGE_MAGIC if data.startswith(magic)), 'application/octet-stream')


class Handler(BaseHTTPRequestHandler):
    store = None
    password = ''
    data_dir = None
    timeout = 60

    def reply(self, status, body=b'', content_type='application/json; charset=utf-8', **headers):
        if not isinstance(body, bytes): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        headers = {'Content-Type': content_type, 'Content-Length': str(len(body)), 'Cache-Control': 'no-store',
                   'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer',
                   **{k.replace('_', '-'): v for k, v in headers.items()}}
        for k, v in headers.items(): self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        if not self.password: return True
        kind, _, token = self.headers.get('Authorization', '').partition(' ')
        if kind.lower() == 'basic':
            try: given = base64.b64decode(token).partition(b':')[2]
            except (binascii.Error, ValueError): given = b''
            if hmac.compare_digest(given, self.password.encode()): return True
            time.sleep(1)     # slows down password guessing
        self.reply(401, {'error': 'password required'}, WWW_Authenticate='Basic realm="Drzewo rodzinne", charset="UTF-8"')
        return False

    def body(self):
        try: length = int(self.headers.get('Content-Length', ''))
        except ValueError: self.reply(411, {'error': 'length required'}); return None
        if not 0 <= length <= MAX_BODY: self.reply(413, {'error': 'too large'}); return None
        data = self.rfile.read(length)
        if len(data) != length: self.reply(400, {'error': 'incomplete body'}); return None
        return data

    def route(self):
        """-> ('trees'|'files', id or '') for API paths, otherwise (None, path)."""
        path = self.path.partition('?')[0]
        m = re.fullmatch(r'/api/(trees|files)(?:/([^/]+))?', path)
        if not m: return None, path
        kind, item = m[1], m[2] or ''
        if item and not (TREE_ID if kind == 'trees' else FILE_ID).fullmatch(item): return None, path
        return kind, item

    def writable(self):
        # Other sites cannot send this header, so they cannot write using the browser's saved password.
        if self.headers.get('X-Requested-With') == 'famtree': return True
        self.reply(403, {'error': 'missing X-Requested-With'})
        return False

    def do_GET(self):
        if not self.authorized(): return
        kind, item = self.route()
        if kind == 'trees' and not item: return self.reply(200, self.store.list())
        if kind == 'trees':
            data = self.store.get(item)
            if data is not None: return self.reply(200, data, X_Rev=revision(data))
        elif kind == 'files' and item:
            data = self.store.get_file(item)
            if data is not None: return self.reply(200, data, image_type(data), Cache_Control='private, max-age=31536000, immutable')
        elif item in ('/', '/index.html'):
            return self.reply(200, (APP / 'index.html').read_bytes(), 'text/html; charset=utf-8')
        elif item in ('/data/pakiet.json', '/przyklad/pakiet.json'):
            path = Path(self.data_dir) / 'pakiet.json' if item.startswith('/data') else APP / item[1:]
            if path.is_file(): return self.reply(200, path.read_bytes())
        self.reply(404, {'error': 'not found'})

    def do_PUT(self):
        if not self.authorized() or not self.writable(): return
        kind, item = self.route()
        if kind != 'trees' or not item: return self.reply(404, {'error': 'not found'})
        data = self.body()
        if data is None: return
        try: rev = self.store.put(item, data, self.headers.get('X-Base-Rev', ''), self.headers.get('X-Snapshot') == '1')
        except Conflict as e: return self.reply(409, {'rev': e.args[0]})
        except ValueError: return self.reply(400, {'error': 'not a tree'})
        self.reply(200, {'rev': rev})

    def do_POST(self):
        if not self.authorized() or not self.writable(): return
        if self.route() != ('files', ''): return self.reply(404, {'error': 'not found'})
        data = self.body()
        if data is not None: self.reply(200, {'id': self.store.add_file(data)})

    def do_DELETE(self):
        if not self.authorized() or not self.writable(): return
        kind, item = self.route()
        if kind != 'trees' or not item: return self.reply(404, {'error': 'not found'})
        self.store.delete(item)
        self.reply(200, {})


def make_server(host, port, data_dir, password):
    handler = type('BoundHandler', (Handler,), {'store': Store(data_dir), 'password': password, 'data_dir': data_dir})
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server


def main():
    host, port = os.environ.get('HOST', '127.0.0.1'), int(os.environ.get('PORT', '8080'))
    password, data_dir = os.environ.get('APP_PASSWORD', ''), Path(os.environ.get('DATA_DIR', APP / 'data'))
    if host not in ('127.0.0.1', 'localhost', '::1') and len(password) < 12:
        sys.exit('Set APP_PASSWORD (at least 12 characters): the server is reachable from other devices and the trees are private.')
    try: server = make_server(host, port, data_dir, password)
    except PermissionError as e:
        sys.exit(f'Cannot write to the data directory ({e.filename}). Check its owner.')
    print(f'Listening on http://{host}:{port}, data in {data_dir}', flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass


def test():
    import tempfile, urllib.error, urllib.request
    with tempfile.TemporaryDirectory() as tmp:
        password = 'pässwörd-ünïcode'
        server = make_server('127.0.0.1', 0, tmp, password)
        server.RequestHandlerClass.log_message = lambda *a: None
        threading.Thread(target=server.serve_forever, daemon=True).start()
        good = {'Authorization': 'Basic ' + base64.b64encode(f'x:{password}'.encode()).decode(), 'X-Requested-With': 'famtree'}

        def call(method, path, body=None, headers=good, **extra):
            req = urllib.request.Request(f'http://127.0.0.1:{server.server_port}{path}', body, {**headers, **extra}, method=method)
            try: r = urllib.request.urlopen(req)
            except urllib.error.HTTPError as e: r = e
            with r: return r.status, r.read(), r.headers

        def tree(n, tree_id='t1'): return json.dumps({'id': tree_id, 'persons': [{'id': i} for i in range(n)]}).encode()
        snapshots = lambda: len(list((Path(tmp) / 'trees/history/t1').glob('*.json')))

        assert call('GET', '/', headers={})[0] == 401 and call('GET', '/api/trees', headers={})[0] == 401
        assert call('GET', '/', headers={'Authorization': 'Basic ' + base64.b64encode(b'x:wrong').decode()})[0] == 401
        assert call('GET', '/')[1] == (APP / 'index.html').read_bytes()
        for path in ('/server.py', '/data/pakiet.json', '/../server.py', '/api/trees/..%2Fx', '/api/files/abc'): assert call('GET', path)[0] == 404, path
        assert call('PUT', '/api/trees/t1', tree(2), {'Authorization': good['Authorization']})[0] == 403
        assert call('PUT', '/api/trees/t1', b'{}')[0] == 400 and call('PUT', '/api/trees/t1', tree(2, 'other'))[0] == 400
        status, body, _ = call('PUT', '/api/trees/t1', tree(2)); r1 = json.loads(body)['rev']
        assert status == 200 and call('GET', '/api/trees/t1')[1] == tree(2) and call('GET', '/api/trees/t1')[2]['X-Rev'] == r1
        assert json.loads(call('GET', '/api/trees')[1]) == [{'id': 't1', 'rev': r1}]
        status, body, _ = call('PUT', '/api/trees/t1', tree(3), **{'X-Base-Rev': r1}); r2 = json.loads(body)['rev']
        assert status == 200 and snapshots() == 1
        status, body, _ = call('PUT', '/api/trees/t1', tree(9), **{'X-Base-Rev': r1})      # stale device
        assert status == 409 and json.loads(body)['rev'] == r2 and call('GET', '/api/trees/t1')[1] == tree(3)
        r3 = json.loads(call('PUT', '/api/trees/t1', tree(4), **{'X-Base-Rev': r2})[1])['rev']
        assert snapshots() == 1                                                              # throttled
        call('PUT', '/api/trees/t1', tree(1), **{'X-Base-Rev': r3}); assert snapshots() == 2  # people removed: always kept
        assert call('DELETE', '/api/trees/t1')[0] == 200 and call('GET', '/api/trees/t1')[0] == 404 and snapshots() == 3
        for data, mime in ((b'\xff\xd8\xffscan', 'image/jpeg'), (b'<script>', 'application/octet-stream')):
            file_id = json.loads(call('POST', '/api/files', data)[1])['id']
            status, body, headers = call('GET', '/api/files/' + file_id)
            assert (status, body, headers['Content-Type']) == (200, data, mime)
        server.shutdown(); server.server_close()
    print('test OK')


if __name__ == '__main__':
    test() if sys.argv[1:] == ['test'] else main()
