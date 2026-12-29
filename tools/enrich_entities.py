#!/usr/bin/env python3
"""Weekly: official contacts of the issuing entities, read from each entity's OWN website.
Only e-mails on the entity's own domain, phones from the site's tel: links or numbers with the country code,
and the site's own contact page. A site that cannot be read, or whose pages do not name the entity, adds nothing.
Output: data/ent_contacts.json {key: {email, phone, contact, site, checked}}; sync_tenders.py uses it."""
import json, re, os, sys, ssl, urllib.request, urllib.parse, datetime, tempfile, time
OUT = "/var/www/eihub/data/ent_contacts.json"
CC = {"sa": "966", "om": "968", "bh": "973", "kw": "965", "ae": "971", "qa": "974", "eg": "20"}
# country | name as the platforms write it | official domain | words that must appear on the site
E = """sa|الهيئة السعودية للمياه|swa.gov.sa|المياه
sa|المؤسسة العامة للتدريب التقني والمهني|tvtc.gov.sa|التدريب
sa|جامعة الملك سعود بن عبد العزيز للعلوم الصحية|ksau-hs.edu.sa|الصحية
sa|الهيئة السعودية لتنظيم الكهرباء|sera.gov.sa|الكهرباء
sa|وزارة الشؤون الاسلامية والدعوة والارشاد|moia.gov.sa|الإسلامية
sa|الهيئة العامة للطرق|rga.gov.sa|الطرق
sa|المؤسسة العامة للري|sio.gov.sa|الري
sa|وزارة النقل والخدمات اللوجستية|mot.gov.sa|النقل
sa|أمانة محافظة الأحساء|alhasa.gov.sa|الأحساء
sa|هيئة الهلال الأحمر السعودي|srca.org.sa|الهلال
sa|أمانة منطقة الرياض|alriyadh.gov.sa|الرياض
sa|صندوق تنمية الموارد البشرية|hrdf.org.sa|الموارد
sa|وزارة البلديات والإسكان|momah.gov.sa|البلديات
sa|وزارة العدل|moj.gov.sa|العدل
sa|وزارة الموارد البشرية والتنمية الاجتماعية|hrsd.gov.sa|الموارد
sa|جامعة الملك فيصل|kfu.edu.sa|فيصل
sa|المركز الوطني لتنمية الغطاء النباتي ومكافحة التصحر|ncvc.gov.sa|النباتي
sa|إعانة نادي الإبل|camelclub.gov.sa|الإبل
sa|وزارة البيئة والمياه والزراعة|mewa.gov.sa|البيئة
sa|شركة نيوم|neom.com|NEOM
sa|وزارة الحج والعمرة|haj.gov.sa|الحج
sa|صندوق التنمية الصناعية|sidf.gov.sa|الصناعية
sa|الهيئة السعودية للبيانات والذكاء الاصطناعي|sdaia.gov.sa|البيانات
sa|الهيئة العامة للعناية بشؤون المسجد الحرام والمسجد النبوي|gph.gov.sa|المسجد
sa|أمانة العاصمة المقدسة|holymakkah.gov.sa|المقدسة
sa|صندوق التنمية الزراعية|adf.gov.sa|الزراعية
sa|الهيئة العامة للغذاء والدواء|sfda.gov.sa|الغذاء
sa|المركز الوطني للنخيل و التمور|ncpd.gov.sa|النخيل
sa|وزارة الاتصالات وتقنية المعلومات|mcit.gov.sa|الاتصالات
sa|جامعة تبوك|ut.edu.sa|تبوك
sa|وزارة الطاقة|moenergy.gov.sa|الطاقة
sa|جامعة الحدود الشمالية|nbu.edu.sa|الشمالية
sa|مؤسسة البريد السعودي|splonline.com.sa|البريد
sa|وزارة الصحة|moh.gov.sa|الصحة
sa|جامعة حائل|uoh.edu.sa|حائل
sa|صندوق التنمية الوطني|ndf.gov.sa|التنمية
sa|الهيئة العامة لتنظيم الإعلام|gmedia.gov.sa|الإعلام
sa|الهيئة الملكية لمدينة الرياض|rcrc.gov.sa|الرياض
sa|مدينة الملك عبدالله للطاقة الذرية والمتجددة|kacare.gov.sa|الطاقة
sa|أمانة محافظة جدة|jeddah.gov.sa|جدة
sa|وزارة الصناعة والثروة المعدنية|mim.gov.sa|الصناعة
sa|جامعة الأمير سطام بن عبدالعزيز|psau.edu.sa|سطام
sa|هيئة حقوق الانسان|hrc.gov.sa|حقوق
sa|جامعة القصيم|qu.edu.sa|القصيم
sa|جامعة الامام محمد بن سعود|imamu.edu.sa|الإمام
sa|دارة الملك عبدالعزيز|darah.org.sa|دارة
sa|ميناء جدة الاسلامي|mawani.gov.sa|موانئ
om|وزارة الصحة|moh.gov.om|الصحة
om|وزارة التعليم|moe.gov.om|التعليم
om|وزارة الإسكان والتخطيط العمراني|mohup.gov.om|الإسكان
om|وزارة الثروة الزراعية والسمكية وموارد المياه|maf.gov.om|الزراعية
om|جامعة التقنية والعلوم التطبيقية|utas.edu.om|التقنية
om|هيئة البيئة|ea.gov.om|البيئة
om|هيئة الطيران المدني|caa.gov.om|الطيران
om|بلديه ظفار|dm.gov.om|ظفار
om|وزارة النقل والاتصالات وتقنية المعلومات|mtcit.gov.om|النقل
om|مستشفى جامعة السلطان قابوس|squ.edu.om|قابوس
om|وزارة التراث والسياحة|mht.gov.om|التراث
om|بلدية مسقط|mm.gov.om|مسقط
om|وزارة الاقتصاد|economy.gov.om|الاقتصاد
om|شركة النقل الوطنية العمانية ش.م.ع.م ( مواصلات)|mwasalat.om|Mwasalat
bh|مجلس المناقصات والمزايدات|tenderboard.gov.bh|المناقصات
bh|هيئة الكهرباء والماء|ewa.bh|الكهرباء
bh|بابكو للتكرير|bapcoenergies.com|Bapco
kw|وزارة الكهرباء والماء والطاقة المتجددة|mew.gov.kw|الكهرباء
kw|شركة نفط الكويت|kockw.com|Kuwait Oil
kw|وزارة الصحة|moh.gov.kw|الصحة
kw|وزارة التربية|moe.edu.kw|التربية
kw|وزارة المالية|mof.gov.kw|المالية
kw|وزارة الشؤون الاجتماعية|mosa.gov.kw|الشؤون
kw|شركة البترول الوطنية الكويتية|knpc.com|KNPC
kw|الهيئة العامة للقوى العاملة|manpower.gov.kw|القوى
kw|بلدية الكويت|baladia.gov.kw|بلدية
kw|وزارة العدل|moj.gov.kw|العدل
kw|وزارة الاتصالات|moc.gov.kw|الاتصالات
ae|هيئة كهرباء ومياه دبي|dewa.gov.ae|DEWA
ae|بلدية دبي|dm.gov.ae|Dubai Municipality
ae|وزارة الصحة ووقاية المجتمع|mohap.gov.ae|MOHAP
qa|هيئة الأشغال العامة (أشغال)|ashghal.gov.qa|Ashghal
qa|قطر للطاقة|qatarenergy.qa|QatarEnergy
qa|مؤسسة حمد الطبية|hamad.qa|Hamad"""
def norm(s):
    s = re.sub(r"[\u0640\u064B-\u0652]", "", str(s or "")).replace("ی", "ي").replace("ـ", "")
    s = re.sub("[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"\s+", " ", s.split(" — ")[0].split(" - ")[0]).strip()
CTX = ssl.create_default_context()
def get(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; EgyptIndustrialHub/1.0)",
                                                                        "Accept-Language": "ar,en"}), timeout=25, context=CTX)
        return r.geturl(), r.read(1500000).decode("utf-8", "ignore")
    except Exception:
        return None, ""
CONTACT = re.compile(r'href=["\']([^"\'#]*(contact|tawasol|اتصل|تواصل|contactus|contact-us)[^"\']*)["\']', re.I)
def phones(html, cc):
    tel = [urllib.parse.unquote(t) for t in re.findall(r'href=["\']tel:([^"\']+)', html, re.I)]
    tel += re.findall(r"(?:\+|00)%s[\s\-]?\d[\d\s\-]{6,12}\d" % cc, html)
    if cc == "966": tel += re.findall(r"\b(?:920|800)\s?\d{3}\s?\d{3,4}\b", html)
    out = []
    for t in tel:
        t = re.sub(r"[^\d+]", "", t)
        d = t[1:] if t.startswith("+") else (t[2:] if t.startswith("00") else None)
        ok = False
        if d is not None: ok = d.startswith(cc) and not d[len(cc):].startswith("0") and 7 <= len(d) - len(cc) <= 10
        elif cc == "966": ok = bool(re.fullmatch(r"920\d{6}|9200\d{5}|800\d{7}|0\d{8,9}", t))
        elif cc in ("968", "973", "965", "974"): ok = bool(re.fullmatch(r"[1-9]\d{7}", t))
        elif cc == "971": ok = bool(re.fullmatch(r"0\d{8,9}|800\d{3,7}", t))
        if ok and t not in out: out.append(t)
    return out[:2]
def one(line):
        cc, name, dom, word = line.split("|")
        rec = {"site": "", "email": "", "phone": "", "contact": "", "checked": datetime.date.today().isoformat()}
        html, base = "", ""
        for u in ("https://www." + dom + "/", "https://" + dom + "/"):
            base, html = get(u)
            if html: break
        if not html or (word not in html and norm(word) not in norm(html)):
            return cc + "|" + norm(name), rec
        host = urllib.parse.urlparse(base).netloc
        if not host.endswith(dom): return cc + "|" + norm(name), rec
        rec["site"] = "https://" + host + "/"
        pages = [html]
        links = []
        for m in CONTACT.finditer(html):
            u = urllib.parse.urljoin(base, m.group(1))
            if urllib.parse.urlparse(u).netloc.endswith(dom) and u not in links: links.append(u)
        links = [u for u in links if not re.search(r"plugins|wp-content|wp-json|\.(js|css|png|jpg|pdf)(\?|$)|newsroom|press|media-contact", u, re.I)]
        for u in links[:2]:
            fu, h = get(u)
            if h and fu and urllib.parse.urlparse(fu).netloc.endswith(dom):
                pages.append(h); rec["contact"] = rec["contact"] or fu
        alltxt = "\n".join(pages)
        ems = [e for e in re.findall(r"[\w.+-]+@([\w-]+\.)*" + re.escape(dom).replace("\\.", r"\.") + r"\b", alltxt)]
        full = [m.group(0) for m in re.finditer(r"[\w.+-]+@(?:[\w-]+\.)*" + re.escape(dom) + r"\b", alltxt)]
        pref = sorted(set(full), key=lambda e: (0 if re.match(r"(tender|procure|purchas|bid|munaqas|info|contact|cs|care)", e, re.I) else 1, e))
        rec["email"] = pref[0] if pref else ""
        ph = phones(alltxt, CC[cc]); rec["phone"] = ph[0] if ph else ""
        return cc + "|" + norm(name), rec
def run():
    import concurrent.futures as cf, socket
    socket.setdefaulttimeout(25)
    res = {}
    ex = cf.ThreadPoolExecutor(16)
    lines = E.strip().splitlines()
    try:
        for v in json.load(open("/var/www/eihub/data/ent_sites.json")).values():
            lines.append("%s|%s|%s|%s" % (v["cc"], v["name"].replace("|", " "), v["domain"], v["word"]))
    except Exception: pass
    futs = [ex.submit(one, l) for l in lines]
    try:
        for f in cf.as_completed(futs, timeout=900):
            try: k, v = f.result(); res[k] = v
            except Exception: pass
    except cf.TimeoutError: pass
    ex.shutdown(wait=False, cancel_futures=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(OUT))
    with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(res, f, ensure_ascii=False, indent=0)
    os.chmod(tmp, 0o640); os.replace(tmp, OUT); os.system("chown root:www-data " + OUT)
    ok = [k for k, v in res.items() if v["email"] or v["phone"] or v["contact"]]
    print("entities", len(res), "with contacts", len(ok), "email", sum(1 for v in res.values() if v["email"]),
          "phone", sum(1 for v in res.values() if v["phone"]), "contact page only", sum(1 for v in res.values() if v["contact"] and not (v["email"] or v["phone"])))
if __name__ == "__main__":
    run(); sys.stdout.flush(); os._exit(0)
