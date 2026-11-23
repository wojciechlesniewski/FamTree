import json, subprocess, sys, time, re, html, urllib.parse
UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
def _params(bdm, ln, fn, ln2, fn2, fr, to, w, rid, exac):
    p={'op':'gt','lang':'pol','bdm':bdm,'w':w,'rid':rid or bdm,'search_lastname':ln,'search_name':fn,'search_lastname2':ln2,'search_name2':fn2,'from_date':fr,'to_date':to}
    if exac: p['exac']=1
    return p
def gq(bdm, ln='', fn='', ln2='', fn2='', fr='', to='', w='13sk', rid=None, exac=1, start=0, length=50):
    p=_params(bdm, ln, fn, ln2, fn2, fr, to, w, rid, exac)
    ref='https://geneteka.genealodzy.pl/index.php?'+urllib.parse.urlencode(p)
    q=dict(p, draw=1, start=start, length=length)
    url='https://geneteka.genealodzy.pl/api/getAct.php?'+urllib.parse.urlencode(q)
    args=['curl','-sS','-m','40','-A',UA,'-H','X-Requested-With: XMLHttpRequest','-H','Accept: application/json, text/javascript, */*; q=0.01','-H','Referer: '+ref,'-b','/tmp/gcj','-c','/tmp/gcj',url]
    j={'data':[]}
    for i in range(6):
        r=subprocess.run(args,capture_output=True,text=True)
        try: jj=json.loads(r.stdout)
        except Exception: time.sleep(3+2*i); continue
        tot=jj.get('recordsFiltered') or 0
        j=jj
        if len(jj.get('data',[]))>=min(max(tot-start,0),length): break
        time.sleep(3+2*i)
    time.sleep(1.2)
    return j
def gq_all(bdm, maxrows=1500, **kw):
    j=gq(bdm, **kw); data=list(j.get('data',[])); tot=j.get('recordsFiltered') or 0
    s=50
    while s<min(tot,maxrows):
        data+=gq(bdm, start=s, **kw).get('data',[]); s+=50
    return {'recordsTotal':tot,'data':data}
def clean(c):
    tips=re.findall(r'title="([^"]*)"', c or '')
    tips=[html.unescape(t) for t in tips if t and not re.search('Indeks dodał|Zgłoś|przechowywania|[Ss]kan',t)]
    t=re.sub(r'<[^>]+>',' ',c or ''); t=html.unescape(re.sub(r'\s+',' ',t)).strip()
    return t, tips
def rows(j):
    out=[]
    for r in j.get('data',[]):
        cells=[]; tips=[]
        for c in r:
            t,tp=clean(str(c)); cells.append(t); tips+=tp
        out.append(' | '.join(cells)+(' || '+' ; '.join(re.sub(r'\s+',' ',x) for x in tips) if tips else ''))
    return out
if __name__=='__main__':
    kw=dict(x.split('=',1) for x in sys.argv[1:]); bdm=kw.pop('bdm')
    j=gq_all(bdm, **kw); print('total',j.get('recordsTotal'),len(j['data']))
    for x in rows(j): print(x)
