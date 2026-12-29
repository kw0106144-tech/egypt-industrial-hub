import json,glob,datetime,collections,ast
T=datetime.date.today().isoformat();C={'bh':'bh','ksa':'sa','kw':'kw','om':'om','qa':'qa','uae':'ae'}
ent=collections.Counter()
def lst(v):
    if isinstance(v,list):return v
    try:return ast.literal_eval(v) if isinstance(v,str) and v.startswith('[') else []
    except Exception:return []
for f in glob.glob('/var/www/tenders/*/.private/tenders-full.json'):
    s=f.split('/')[4];d=json.load(open(f));R=d['records'] if isinstance(d,dict) else d
    for r in R:
        if len(r)<12 or (r[11] or '')<T: continue
        det=r[13] if len(r)>13 and isinstance(r[13],dict) else {}
        ct=lst(det.get('ct'))
        if det.get('email') or any(str(c[0]).lower() in('phone','email','tel','mobile','fax','contact') for c in ct if isinstance(c,(list,tuple)) and len(c)==2): continue
        cc=r[1] if s=='eg' else C[s]
        ent[(cc,(r[8] or r[9] or '').split(' — ')[0].strip())]+=1
L=ent.most_common()
print(len(L), sum(v for _,v in L[:120]))
print(' | '.join('%s:%s:%d'%(k[0],k[1],v) for k,v in L[:120]))
