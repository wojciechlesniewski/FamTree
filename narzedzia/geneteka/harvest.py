import json, sys, re, os
from gq import gq_all, rows
# python3 harvest.py Nazwisko1,Nazwisko2 ["Parafia1|Parafia2"] [kod_województwa]
# Drugi argument to wyrażenie regularne z nazwami parafii i wsi; zostają tylko wiersze, które je zawierają.
FILT=re.compile(sys.argv[2] if len(sys.argv)>2 else '')
W=sys.argv[3] if len(sys.argv)>3 else '13sk'
os.makedirs('harvest',exist_ok=True)
for ln in sys.argv[1].split(','):
    fn=f'harvest/{ln}.json'
    if os.path.exists(fn): continue
    out={}
    for bdm in 'BSD':
        acc=[]
        for fr,to in [(1600,1799),(1800,1849),(1850,1879),(1880,1899),(1900,1921)]:
            acc+=rows(gq_all(bdm, ln=ln, fr=str(fr), to=str(to), w=W))
        out[bdm]=[r for r in dict.fromkeys(acc) if FILT.search(r)]
    json.dump(out,open(fn,'w'),ensure_ascii=False,indent=0)
    print(ln,{k:len(v) for k,v in out.items()},flush=True)
