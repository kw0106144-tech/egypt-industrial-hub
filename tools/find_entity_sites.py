#!/usr/bin/env python3
"""Finds the official website of each issuing entity whose open tenders lack contacts, with Serper (Google results).
Serper only points to the site; e-mails and phones are then read from the entity's own site by enrich_entities.py.
A site is accepted only if it is an official-looking domain and the result's title names the entity.
Key: /root/.eih-serper-key (typed by the owner). Results cached in data/serper-cache.json so no query is paid twice."""
import json, re, os, sys, glob, ast, datetime, urllib.request, urllib.parse, tempfile, time
sys.path.insert(0, os.path.dirname(__file__))
from enrich_entities import norm
DATA = "/var/www/eihub/data"; CACHE = DATA + "/serper-cache.json"; OUT = DATA + "/ent_sites.json"
MAXQ = int(os.environ.get("MAXQ", "350"))
C = {"bh": "bh", "ksa": "sa", "kw": "kw", "om": "om", "qa": "qa", "uae": "ae"}
CNAME = {"sa": "السعودية", "om": "عمان", "kw": "الكويت", "bh": "البحرين", "ae": "الإمارات", "qa": "قطر", "eg": "مصر"}
BAN = re.compile(r"عسكر|دفاع|الجيش|القوات|شرطة|الداخلية|أمن الدولة|الحرس|الأمن|military|defen[cs]e|army|police|guard", re.I)
BADDOM = re.compile(r"(etimad|tender|monaqasat|bayt|linkedin|facebook|twitter|x\.com|instagram|youtube|wikipedia|google|maps|tiktok|zawya|argaam|"
                    r"gulfbusiness|yellowpages|dalil|daleeli|saudiyellow|bidding|biddetail|scribd|pdf|blogspot|wordpress|news|sabq|okaz|alriyadh\.com|spa\.gov)", re.I)
OKDOM = re.compile(r"\.(gov|edu|org|com|net|med)\.(sa|om|kw|bh|ae|qa|eg)$|\.(sa|om|kw|bh|ae|qa|eg)$|\.(gov|edu)$|\.com$|\.org$|\.net$", re.I)
PORTALS = {"balady.gov.sa", "gov.om", "my.gov.sa", "u.ae", "bahrain.bh", "hukoomi.gov.qa", "e.gov.kw", "gov.sa", "gov.ae", "gov.bh", "gov.kw", "gov.qa"}
STOP = set(norm(w) for w in "و ال في من على عن الى إلى لل بال وزارة هيئة الهيئة العامة العام شركة مؤسسة المؤسسة جامعة مكتب الديوان السعودية سلطنة دولة مملكة".split())
def words(s):
    return [w for w in re.findall(r"[\u0600-\u06FFa-zA-Z]{3,}", norm(s)) if w not in STOP]
def missing():
    T = datetime.date.today().isoformat(); out = {}
    try: have = json.load(open(DATA + "/ent_contacts.json"))
    except Exception: have = {}
    def lst(v):
        if isinstance(v, list): return v
        try: return ast.literal_eval(v) if isinstance(v, str) and v.startswith("[") else []
        except Exception: return []
    for f in glob.glob("/var/www/tenders/*/.private/tenders-full.json"):
        s = f.split("/")[4]; d = json.load(open(f)); R = d["records"] if isinstance(d, dict) else d
        for r in R:
            if len(r) < 12 or (r[11] or "") < T: continue
            det = r[13] if len(r) > 13 and isinstance(r[13], dict) else {}
            ct = lst(det.get("ct"))
            if det.get("email") or any(str(c[0]).lower() in ("phone", "email", "tel", "mobile", "fax", "contact") for c in ct if isinstance(c, (list, tuple)) and len(c) == 2): continue
            cc = r[1] if s == "eg" else C.get(s, "")
            name = (r[8] or r[9] or "").split(" — ")[0].strip()
            if not name or BAN.search(name + " " + (r[9] or "")): continue
            k = cc + "|" + norm(name); h = have.get(k) or {}
            if h.get("email") or h.get("phone") or h.get("contact"): continue
            out[k] = out.get(k, [cc, name, 0]); out[k][2] += 1
    return sorted(out.values(), key=lambda x: -x[2])
def serper(q, gl, key):
    r = urllib.request.Request("https://google.serper.dev/search", data=json.dumps({"q": q, "gl": gl, "hl": "ar", "num": 10}).encode(),
                               headers={"X-API-KEY": key, "Content-Type": "application/json"}, method="POST")
    return json.load(urllib.request.urlopen(r, timeout=30))
def pick(name, res):
    need = words(name)
    if not need: return None
    cands = []
    kg = res.get("knowledgeGraph") or {}
    if kg.get("website"): cands.append((kg.get("title", ""), kg["website"], 2))
    for o in res.get("organic", [])[:6]: cands.append((o.get("title", ""), o.get("link", ""), 0))
    for title, link, bonus in cands:
        host = urllib.parse.urlparse(link).netloc.lower().split(":")[0]
        if host.startswith("www."): host = host[4:]
        if not host or BADDOM.search(host) or not OKDOM.search(host) or host in PORTALS: continue
        if re.search(r"\.(com|net)$", host) and not bonus: continue
        tw = set(words(title)); hit = sum(1 for w in need if w in tw)
        if hit / len(need) >= 0.6 or (bonus and hit / len(need) >= 0.4):
            return host, max(need, key=len)
    return None
def main():
    try: key = open("/root/.eih-serper-key").read().strip()
    except Exception: print("no key"); return
    try: cache = json.load(open(CACHE))
    except Exception: cache = {}
    try: sites = json.load(open(OUT))
    except Exception: sites = {}
    for k in list(sites):
        if k in cache:
            p = pick(sites[k]["name"], cache[k])
            if not p: del sites[k]
            else: sites[k]["domain"], sites[k]["word"] = p
    todo = missing(); q = 0; found = 0
    for cc, name, n in todo:
        k = cc + "|" + norm(name)
        if k not in cache:
            if q >= MAXQ: break
            try: cache[k] = serper(name + " " + CNAME.get(cc, "") + " الموقع الرسمي", cc if cc != "eg" else "eg", key); q += 1
            except Exception as e: print("serper error", type(e).__name__); break
            time.sleep(0.3)
        p = pick(name, cache[k])
        if k in sites and not p: del sites[k]
        if p: sites[k] = {"cc": cc, "name": name, "domain": p[0], "word": p[1], "tenders": n}; found += 1
    for path, obj in ((CACHE, cache), (OUT, sites)):
        fd, tmp = tempfile.mkstemp(dir=DATA)
        with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False)
        os.chmod(tmp, 0o640); os.replace(tmp, path); os.system("chown root:www-data " + path)
    print("entities missing", len(todo), "queries now", q, "sites found now", found, "sites total", len(sites))
if __name__ == "__main__": main()
