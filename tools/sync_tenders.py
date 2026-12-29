#!/usr/bin/env python3
"""Hourly: copy Egypt tender details for the hub.
Public part  -> data/td.json  (no contacts, no tender number, no value, no source)
Members part -> data/tc.json  (contacts, number, value) - outside the web root, served only to subscribers later.
"""
import json, re, os, ast, tempfile
SRC = "/var/www/tenders/eg/.private/tenders-full.json"
OUT = "/var/www/eihub/data"
EM = re.compile(r"\S+@\S+")
LBL = re.compile(r"((العنوان|عنوان|ثمن كراسة الشروط|ثمن الكراسة|سعر الكراسة|رسوم المستندات|رسوم الكراسة|قيمة الكراسة|التأمين الابتدائي|التأمين المؤقت|التأمين النهائي|القيمة التقديرية|Address|Tender documents|Document fee|Documents fee|Bid bond|Estimated value)\s*[:：]\s*)(?:(?!\.\s)[^؛\n])+")
PH = re.compile(r"(\+?\d[\d\s\-()]{6,}\d)")
URL = re.compile(r"(https?://\S+|www\.\S+|\b[\w-]+\.(com|org|net|gov|eg|io)(\.eg)?\b\S*)", re.I)
NUM = re.compile(r"(رقم\s*(المناقصة|الطرح|الممارسة|العملية|الطلب|المرجع)\s*[:：]?\s*)[^\s.،,؛]+")
DATE = re.compile(r"^\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*$")
MONEY = re.compile(r"((EGP|USD|US\$|\$|ج\.م\.?)\s*\d[\d,.]*(\s*(ألف|مليون|million|thousand))?|\d[\d,.]*(\s*(ألف|مليون|million|thousand))?\s*(جنيه(اً|ا)?(\s*مصري)?|ج\.م\.?|EGP|دولار|USD))", re.I)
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
def save(path, obj):
    fd, tmp = tempfile.mkstemp(dir=OUT); 
    with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.chmod(tmp, 0o640); os.replace(tmp, path)
d = json.load(open(SRC, encoding="utf-8")); R = d["records"] if isinstance(d, dict) else d
pub, mem = {}, {}
for r in R:
    if len(r) < 12 or r[1] != "eg": continue
    det = r[13] if len(r) > 13 and isinstance(r[13], dict) else {}
    no = det.get("no") or ""
    work = [clean(w, no) for w in lst(det.get("work"))][:12]
    ct = [c for c in lst(det.get("ct")) if isinstance(c, (list, tuple)) and len(c) == 2 and str(c[0]).lower() not in ("website", "source", "url")]
    pub[r[0]] = {"d": clean(r[6], no)[:900], "w": work, "p": r[10], "c": r[11], "k": det.get("comp") or "",
                 "has": {"ct": bool(ct or det.get("email")), "no": bool(det.get("no")), "val": bool(det.get("val") or det.get("usd"))}}
    mem[r[0]] = {"no": det.get("no") or "", "val": det.get("val") or "", "usd": det.get("usd") or "",
                 "ct": [[str(a), str(b)] for a, b in ct], "email": det.get("email") or ""}
save(OUT + "/td.json", pub); save(OUT + "/tc.json", mem)
os.system("chown root:www-data %s/td.json %s/tc.json" % (OUT, OUT))
print("tenders", len(pub))
