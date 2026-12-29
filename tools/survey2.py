import json,glob,collections,os,subprocess
c=collections.Counter();s=collections.Counter()
for f in glob.glob('/var/www/tenders/*/.private/tenders-full.json'):
    d=json.load(open(f));R=d['records'] if isinstance(d,dict) else d
    for r in R:
        s[r[2]]+=1
        if '/eg/' in f: c[r[1]]+=1
print('SECTORS',dict(s))
print('EGFILE CC',dict(c))
print(subprocess.run("ls /opt/gic/gic | head -40; find /opt/gic /var/lib -maxdepth 3 \\( -name '*.db' -o -name '*.sqlite*' \\) 2>/dev/null | head; grep -i -E '^(DATABASE|DB_|POSTGRES)' /opt/gic/.env 2>/dev/null | sed 's/=.*/=***/'; docker ps --format '{{.Names}} {{.Image}}' 2>/dev/null | head",shell=True,capture_output=True,text=True).stdout)
