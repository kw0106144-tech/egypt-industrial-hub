import json,glob,datetime,collections,ast,re
T=datetime.date.today().isoformat();P={'bh':'bh','ksa':'sa','kw':'kw','om':'om','qa':'qa','uae':'ae','eg':None}
ent=collections.Counter();web=0;keys=collections.Counter();n=0;ex=[]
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
        n+=1;ent[(s,r[8] or r[9])]+=1
        for c in ct:
            if isinstance(c,(list,tuple)) and len(c)==2: keys[str(c[0])]+=1
        if any(str(c[0]).lower() in('website','url') for c in ct if isinstance(c,(list,tuple))): web+=1
        for k in det: keys['det:'+k]+=1
        if len(ex)<3: ex.append({k:str(v)[:80] for k,v in det.items()})
print(n,'entities',len(ent),'with website',web)
print(keys.most_common(25))
print(ent.most_common(15))
print(ex)
