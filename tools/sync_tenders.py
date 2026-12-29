#!/usr/bin/env python3
"""Hourly: build the hub's tender library from our own platforms (all countries).
Public  -> data/tall.json (list, no contacts), data/td.json (details, cleaned)
Members -> data/tc.json (contacts, tender number, value) - never served publicly.
Rules: open tenders only with the issuing entity's contacts; closed ones always kept and marked closed;
military/security entities dropped; no source names or links.
"""
import json, re, os, ast, tempfile, glob, datetime, hashlib
OUT = "/var/www/eihub/data"
PLAT = {"bh": "bh", "ksa": "sa", "kw": "kw", "om": "om", "qa": "qa", "uae": "ae"}
GULF = {"sa", "ae", "qa", "kw", "om", "bh"}
AFRICA = set("dz ao bj bw bf bi cv cm cf td km cg cd ci dj er sz et ga gm gh gn gw ke ls lr ly mg mw ml mr mu ma mz na ne ng rw st sn sc sl so za ss sd tz tg tn ug zm zw gq eh".split())
EUROPE = set("al ad at by be ba bg hr cy cz dk ee fi fr de gr hu is ie it xk lv li lt lu mt md mc me nl mk no pl pt ro ru sm rs sk si es se ch ua gb va".split())
BAN = re.compile(r"عسكر|دفاع|الجيش|القوات المسلحة|شرطة|الداخلية|أمن الدولة|الحرس|military|defen[cs]e|army|police|armed forces|national guard", re.I)
SEC = {"operations": "التشغيل والصيانة", "energy": "الطاقة والمرافق", "technology": "التكنولوجيا والاتصالات", "trade": "التجارة والتوريدات",
       "health": "الصحة والمستلزمات الطبية", "construction": "المقاولات والإنشاءات", "education": "التعليم والتدريب", "logistics": "النقل واللوجستيات",
       "realestate": "العقارات", "manufacturing": "الصناعة والتصنيع", "industry": "الصناعة والتصنيع", "tourism": "السياحة والضيافة", "sports": "الرياضة",
       "finance": "المالية والتأمين", "media": "الإعلام والتسويق", "agriculture": "الزراعة والأغذية", "professional": "الخدمات الاستشارية والمهنية",
       "securities": "الأمن والسلامة", "government": "الخدمات الحكومية", "services": "الخدمات العامة"}
EM = re.compile(r"\S*@\s?[\w.-]+")
PH = re.compile(r"(\+?\d[\d\s\-()]{6,}\d)")
URL = re.compile(r"(https?://\S+|www\.\S+|\b[\w-]+\.(com|org|net|gov|eg|io|sa|ae|qa|kw|om|bh)(\.\w\w)?\b\S*)", re.I)
NUM = re.compile(r"(رقم\s*(المناقصة|الطرح|الممارسة|العملية|الطلب|المرجع)\s*[:：]?\s*)[^\s.،,؛]+")
LBL = re.compile(r"((العنوان|عنوان|ثمن كراسة الشروط|ثمن الكراسة|سعر الكراسة|رسوم المستندات|رسوم الكراسة|قيمة الكراسة|التأمين الابتدائي|التأمين المؤقت|التأمين النهائي|القيمة التقديرية|Address|Tender documents|Document fee|Documents fee|Bid bond|Estimated value)\s*[:：]\s*)(?:(?!\.\s)[^؛\n])+")
DATE = re.compile(r"^\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*$")
MONEY = re.compile(r"((EGP|USD|US\$|\$|SAR|AED|QAR|KWD|OMR|BHD|ج\.م\.?)\s*\d[\d,.]*(\s*(ألف|مليون|million|thousand))?|\d[\d,.]*(\s*(ألف|مليون|million|thousand))?\s*(جنيه(اً|ا)?(\s*مصري)?|ج\.م\.?|EGP|دولار|USD|ريال|درهم|دينار|SAR|AED|QAR|KWD|OMR|BHD))", re.I)
def clean(s, no=""):
    s = str(s or "")
    if no: s = s.replace(str(no), "🔒")
    s = NUM.sub(lambda m: m.group(1) + "🔒", s)
    s = LBL.sub(lambda m: m.group(1) + "🔒 للمشتركين", s)
    s = MONEY.sub("🔒", s)
    s = EM.sub("🔒", s); s = URL.sub("🔒", s)
    s = PH.sub(lambda m: m.group(0) if (len(re.sub(r"\D", "", m.group(0))) < 7 or DATE.match(m.group(0))) else "🔒", s)
    return s.strip()
def lst(v):
    if isinstance(v, list): return v
    try:
        x = ast.literal_eval(v) if isinstance(v, str) and v.strip().startswith("[") else []
        return x if isinstance(x, list) else []
    except Exception: return []
def region(cc):
    if cc == "eg": return "eg"
    if cc in GULF: return "gulf"
    if cc in AFRICA: return "africa"
    if cc in EUROPE: return "europe"
    return "world"
def save(name, obj):
    fd, tmp = tempfile.mkstemp(dir=OUT)
    with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.chmod(tmp, 0o640); os.replace(tmp, OUT + "/" + name)
    os.system("chown root:www-data %s/%s" % (OUT, name))
today = datetime.date.today().isoformat()
def nrm(s):
    s = re.sub(r"[\u0640\u064B-\u0652]", "", str(s or "")).replace("ی", "ي").replace("ـ", "")
    s = re.sub("[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"\s+", " ", s.split(" — ")[0].split(" - ")[0]).strip()
try: ENTC = json.load(open(OUT + "/ent_contacts.json", encoding="utf-8"))
except Exception: ENTC = {}
rows, det_pub, det_mem, stats = {}, {}, {}, {"skip_mil": 0, "skip_open_noct": 0}
for f in sorted(glob.glob("/var/www/tenders/*/.private/tenders-full.json")) + sorted(glob.glob(OUT + "/ext/*.json")):
    site = "ext" if "/ext/" in f else f.split("/")[4]
    d = json.load(open(f, encoding="utf-8")); R = d["records"] if isinstance(d, dict) else d
    for r in R:
        if len(r) < 12: continue
        cc = r[1] if site in ("eg", "ext") else PLAT.get(site, "")
        if site == "eg" and cc == "xa": cc = "intl"
        det = r[13] if len(r) > 13 and isinstance(r[13], dict) else {}
        title = clean(r[4] or r[5] or ""); ent = clean(r[8] or r[9] or "")
        if not title: continue
        if BAN.search(title + " " + ent): stats["skip_mil"] += 1; continue
        ct = [[str(a), str(b)] for a, b in [c for c in lst(det.get("ct")) if isinstance(c, (list, tuple)) and len(c) == 2]
              if str(a).lower() not in ("website", "source", "url", "organization")]
        email = det.get("email") or ""
        has_ct = bool(email or [c for c in ct if c[0].lower() in ("phone", "email", "tel", "mobile", "fax", "contact")])
        close = r[11] or ""; st = "o" if close >= today else "c"
        if not has_ct and st == "o":
            ec = ENTC.get(cc + "|" + nrm(r[8] or r[9]))
            if ec and (ec.get("email") or ec.get("phone") or ec.get("contact")):
                ct += [c for c in (["email", ec.get("email")], ["phone", ec.get("phone")], ["contact page", ec.get("contact")], ["website", ec.get("site")]) if c[1]]
                email = email or ec.get("email") or ""; has_ct = True; stats["enriched"] = stats.get("enriched", 0) + 1
        if st == "o" and not has_ct: stats["skip_open_noct"] += 1; continue
        ref = r[0]
        if ref in rows and rows[ref][9] and not has_ct: continue
        rows[ref] = [ref, title, ent, cc, region(cc), SEC.get(r[2], "خدمات متنوعة"), r[10] or "", close, st, has_ct]
        ten = clean(r[5] or ""); een = clean(r[9] or ""); rows[ref] += [ten if ten != title else "", een if een != ent else ""]
        no = det.get("no") or ""
        det_pub[ref] = {"d": clean(r[6], no)[:900], "de": (clean(r[7], no)[:900] if len(r) > 7 and r[7] and r[7] != r[6] else ""), "w": [clean(w, no) for w in lst(det.get("work"))][:12], "p": r[10], "c": close,
                        "k": det.get("comp") or "", "has": {"ct": has_ct, "no": bool(no), "val": bool(det.get("val") or det.get("usd"))}}
        det_mem[ref] = {"no": no, "val": det.get("val") or "", "usd": det.get("usd") or "", "ct": ct, "email": email}
L = sorted(rows.values(), key=lambda x: (x[8] != "o", x[7] if x[8] == "o" else "", "" if x[8] == "o" else x[7]), reverse=False)
op = [x for x in L if x[8] == "o"]; cl = sorted([x for x in L if x[8] == "c"], key=lambda x: x[7], reverse=True)
op.sort(key=lambda x: x[7]); L = op + cl
save("tall.json", {"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(), "rows": [x[:9] + x[10:12] for x in L]})
os.makedirs(OUT + "/td", exist_ok=True); os.system("chown root:www-data %s/td; chmod 750 %s/td" % (OUT, OUT))
shards = {}
for k, v in det_pub.items(): shards.setdefault(hashlib.md5(k.encode()).hexdigest()[:2], {})[k] = v
for sh, obj in shards.items(): save("td/%s.json" % sh, obj)
save("tc.json", det_mem)
if os.path.exists(OUT + "/td.json"): os.remove(OUT + "/td.json")
from collections import Counter
print("total", len(L), "open", len(op), "closed", len(cl), stats, dict(Counter(x[4] for x in op)), dict(Counter(x[4] for x in cl)))
