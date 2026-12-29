import json,glob,ast,collections,os,datetime
T=datetime.date.today().isoformat()
def lst(v):
    if isinstance(v,list): return v
    try: x=ast.literal_eval(v) if isinstance(v,str) and v.strip().startswith('[') else []; return x if isinstance(x,list) else []
    except Exception: return []
for f in sorted(glob.glob('/var/www/tenders/*/.private/tenders-full.json')):
    d=json.load(open(f)); R=d['records'] if isinstance(d,dict) else d
    c=collections.Counter(); op=cl=ct=0
    for r in R:
        c[r[1]]+=1
        det=r[13] if len(r)>13 and isinstance(r[13],dict) else {}
        has=bool(det.get('email') or [x for x in lst(det.get('ct')) if isinstance(x,(list,tuple)) and str(x[0]).lower() in ('phone','email','tel','mobile','fax')])
        if (r[11] or '')>=T: op+=1; ct+=has
        else: cl+=1
    print(f.split('/')[4], len(R), 'open',op,'open_with_contacts',ct,'closed',cl, dict(c.most_common(12)))
for p in ['/opt/gic','/opt/gic/data','/var/www/globalicenter']:
    if os.path.isdir(p): print(p, os.listdir(p)[:30])
