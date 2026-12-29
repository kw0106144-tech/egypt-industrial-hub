#!/usr/bin/env python3
"""Daily: open public tenders for Europe and the world, from two open-data APIs (EU TED, World Bank).
Writes /var/www/eihub/data/ext/<src>.json in our platform record format; sync_tenders.py merges it.
Only open notices (deadline today or later) that carry the buyer's e-mail or phone. Nothing is invented:
a field the notice lacks stays empty."""
import json, os, sys, time, urllib.request, datetime, tempfile
OUT = "/var/www/eihub/data/ext"
UA = {"User-Agent": "EgyptIndustrialHub/1.0 (+https://hub.elhousenigroup.com)", "Content-Type": "application/json"}
today = datetime.date.today(); T = today.isoformat()
I3 = dict(x.split(":") for x in ("AUT:at BEL:be BGR:bg HRV:hr CYP:cy CZE:cz DNK:dk EST:ee FIN:fi FRA:fr DEU:de GRC:gr HUN:hu IRL:ie ITA:it "
 "LVA:lv LTU:lt LUX:lu MLT:mt NLD:nl POL:pl PRT:pt ROU:ro SVK:sk SVN:si ESP:es SWE:se NOR:no ISL:is LIE:li CHE:ch GBR:gb ALB:al "
 "MKD:mk MNE:me SRB:rs BIH:ba MDA:md UKR:ua GEO:ge ARM:am AZE:az TUR:tr XKX:xk EGY:eg MAR:ma TUN:tn DZA:dz USA:us CAN:ca").split())
CPV = {"03": "agriculture", "09": "energy", "14": "manufacturing", "15": "agriculture", "16": "agriculture", "18": "trade", "19": "manufacturing",
       "22": "media", "24": "manufacturing", "30": "technology", "31": "energy", "32": "technology", "33": "health", "34": "logistics",
       "37": "sports", "38": "technology", "39": "trade", "41": "energy", "42": "manufacturing", "43": "construction", "44": "construction",
       "45": "construction", "48": "technology", "50": "operations", "51": "operations", "55": "tourism", "60": "logistics", "63": "logistics",
       "64": "technology", "65": "energy", "66": "finance", "70": "realestate", "71": "professional", "72": "technology", "73": "professional",
       "75": "government", "76": "energy", "77": "agriculture", "79": "professional", "80": "education", "85": "health", "90": "services",
       "92": "media", "98": "services"}
def req(url, body=None):
    for i in range(4):
        try:
            r = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers=UA, method="POST" if body else "GET")
            return json.load(urllib.request.urlopen(r, timeout=60))
        except Exception as e:
            err = e; time.sleep(5 * (i + 1))
    raise err
def pick(v, pref=("eng",)):
    if isinstance(v, dict):
        for p in pref:
            if v.get(p): v = v[p]; break
        else: v = next(iter(v.values()), "")
    if isinstance(v, list): v = v[0] if v else ""
    return str(v or "").strip()
def save(name, recs):
    os.makedirs(OUT, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=OUT)
    with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(recs, f, ensure_ascii=False, separators=(",", ":"))
    os.chmod(tmp, 0o640); os.replace(tmp, OUT + "/" + name); os.system("chown root:www-data %s %s/%s" % (OUT, OUT, name))
def ted():
    F = ["publication-number", "notice-title", "buyer-name", "buyer-email", "organisation-tel-buyer", "buyer-country", "buyer-city",
         "classification-cpv", "publication-date", "deadline-receipt-tender-date-lot"]
    q = {"query": "deadline-receipt-tender-date-lot>=%s AND notice-type IN (cn-standard cn-social cn-desg)" % today.strftime("%Y%m%d"),
         "fields": F, "limit": 250, "paginationMode": "ITERATION"}
    out, tok, n = {}, None, 0
    while n < 400:
        if tok: q["iterationNextToken"] = tok
        d = req("https://api.ted.europa.eu/v3/notices/search", q); n += 1
        for x in d.get("notices", []):
            dl = sorted(str(v)[:10] for v in (x.get("deadline-receipt-tender-date-lot") or []) if str(v)[:10] >= T)
            em, tel = pick(x.get("buyer-email")), pick(x.get("organisation-tel-buyer"))
            cpv = [str(c) for c in (x.get("classification-cpv") or [])]
            if not dl or not (em or tel) or (cpv and cpv[0][:2] == "35"): continue
            pn = x.get("publication-number"); cc = I3.get(pick(x.get("buyer-country")), "")
            title = pick(x.get("notice-title")); ent = pick(x.get("buyer-name")); city = pick(x.get("buyer-city"), ("mul", "eng"))
            ct = [c for c in (["email", em], ["phone", tel]) if c[1]]
            out["ted-" + pn] = ["ted-" + pn, cc, CPV.get(cpv[0][:2] if cpv else "", "services"), "", "", title, ", ".join(p for p in (ent, city) if p), "",
                                "", ent, pick(x.get("publication-date"))[:10], dl[-1], "", {"no": pn, "ct": ct, "email": em,
                                "src": "https://ted.europa.eu/en/notice/" + pn}]
        tok = d.get("iterationNextToken")
        if not tok or not d.get("notices"): break
        time.sleep(0.6)
    save("ted.json", list(out.values())); return len(out)
WBG = {"CW": "construction", "CS": "professional", "NC": "services", "GO": "trade"}
def wb():
    out, stop = {}, (today - datetime.timedelta(days=240))
    for nt in ("Invitation for Bids", "Request for Expression of Interest"):
        for page in range(40):
            d = req("https://search.worldbank.org/api/v2/procnotices?format=json&rows=500&os=%d&notice_type_exact=%s&fl=*"
                    % (page * 500, urllib.request.quote(nt)))
            L = d.get("procnotices") or []
            old = 0
            for x in L:
                try: nd = datetime.datetime.strptime(x.get("noticedate", ""), "%d-%b-%Y").date()
                except Exception: nd = today
                if nd < stop: old += 1; continue
                dl = str(x.get("submission_deadline_date") or "")[:10]
                em, tel = (x.get("contact_email") or "").strip(), (x.get("contact_phone_no") or "").strip()
                if dl < T or not (em or tel) or x.get("notice_status") not in (None, "Published"): continue
                cc = (x.get("contact_ctry_code") or "").lower()
                ct = [c for c in (["name", x.get("contact_name") or ""], ["email", em], ["phone", tel],
                                  ["address", (x.get("contact_address") or "").replace("\n", ", ")]) if c[1]]
                val = ("%s %s" % (x.get("bid_currency_code") or "", x.get("bid_estimate_amount") or "")).strip() if x.get("bid_estimate_amount") else ""
                desc = " — ".join(p for p in (x.get("bid_description"), x.get("project_name"), x.get("procurement_method_name")) if p)
                out["wb-" + x["id"]] = ["wb-" + x["id"], cc, WBG.get(x.get("procurement_group"), "services"), "", "",
                                        x.get("bid_description") or x.get("noticetitle") or "", desc, "", "", x.get("contact_organization") or x.get("agency_name") or "",
                                        nd.isoformat(), dl, "", {"no": x.get("bid_reference_no") or "", "val": val, "ct": ct, "email": em}]
            if not L or old == len(L): break
            time.sleep(0.6)
    save("wb.json", list(out.values())); return len(out)

import csv, io
def canada():
    raw = urllib.request.urlopen(urllib.request.Request("https://canadabuys.canada.ca/opendata/pub/openTenderNotice-ouvertAvisAppelOffres.csv",
                                 headers={"User-Agent": UA["User-Agent"]}), timeout=120).read().decode("utf-8-sig")
    out = {}
    for x in csv.DictReader(io.StringIO(raw)):
        g = lambda pre: next((v for k, v in x.items() if k and k.startswith(pre) and v), "").strip()
        dl = g("tenderClosingDate")[:10]; em, tel = g("contactInfoEmail"), g("contactInfoPhone")
        if dl < T or not (em or tel): continue
        ref = "ca-" + (g("referenceNumber") or g("solicitationNumber")); cat = g("procurementCategory")
        ct = [c for c in (["name", g("contactInfoName")], ["email", em], ["phone", tel]) if c[1]]
        ent = g("contractingEntityName-nomEntitContractante-en") or g("contractingEntityName")
        out[ref] = [ref, "ca", {"*CNST": "construction", "*GD": "trade", "*SRV": "services", "*SRVTGD": "services"}.get(cat.split(",")[0].strip(), "services"),
                    "", "", g("title-titre-eng"), g("tenderDescription-descriptionAppelOffres-eng")[:1500], "", "", ent,
                    g("publicationDate")[:10], dl, "", {"no": g("solicitationNumber"), "ct": ct, "email": em}]
    save("ca.json", list(out.values())); return len(out)
def ocds(base, name, cc, since_param):
    out, seen = {}, set()
    url = base + ("&%s=%s" % (since_param, (today - datetime.timedelta(days=150)).isoformat() + "T00:00:00"))
    for n in range(400):
        d = req(url)
        for r in d.get("releases", []):
            t = r.get("tender") or {}
            dl = str((t.get("tenderPeriod") or {}).get("endDate") or "")[:10]
            if dl < T or (t.get("status") not in (None, "active", "planned")): continue
            buyer = next((p for p in r.get("parties", []) if "buyer" in (p.get("roles") or [])), {})
            cp = buyer.get("contactPoint") or {}
            em, tel = (cp.get("email") or "").strip(), (cp.get("telephone") or "").strip()
            title = (t.get("title") or "").strip()
            if not (em or tel) or not title: continue
            key = (title.lower(), dl, (buyer.get("name") or "").lower())
            if key in seen: continue
            seen.add(key)
            cpv = str(((t.get("classification") or {}).get("id")) or ((((t.get("items") or [{}])[0]).get("classification") or {}).get("id")) or "")
            sec = CPV.get(cpv[:2]) or {"works": "construction", "goods": "trade", "services": "services"}.get(t.get("mainProcurementCategory"), "services")
            if cpv[:2] == "35": continue
            city = ((buyer.get("address") or {}).get("locality") or "")
            ct = [c for c in (["name", cp.get("name") or ""], ["email", em], ["phone", tel]) if c[1]]
            ref = name + "-" + str(r.get("ocid") or r.get("id"))[-40:]
            val = (t.get("value") or {})
            out[ref] = [ref, cc, sec, "", "", title, (t.get("description") or "")[:1500], "", "", ", ".join(p for p in (buyer.get("name") or "", city) if p),
                        str(r.get("date") or "")[:10], dl, "", {"no": str(r.get("ocid") or ""), "val": ("%s %s" % (val.get("currency", ""), val.get("amount", ""))).strip() if val.get("amount") else "",
                        "ct": ct, "email": em}]
        nxt = (d.get("links") or {}).get("next")
        if not nxt or not d.get("releases"): break
        url = nxt; time.sleep(0.4)
    save(name + ".json", list(out.values())); return len(out)
def ukcf(): return ocds("https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search?stages=tender&limit=100", "ukcf", "gb", "publishedFrom")
def ukfts(): return ocds("https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages?stages=tender&limit=100", "ukfts", "gb", "updatedFrom")

def usa():
    """SAM.gov needs the owner's own free API key, typed by him into /root/.eih-sam-key (never in the repo)."""
    try: key = open("/root/.eih-sam-key").read().strip()
    except Exception: print("usa: no key yet (skipped)"); return 0
    out, frm = {}, (today - datetime.timedelta(days=90)).strftime("%m/%d/%Y")
    for page in range(8):
        d = req("https://api.sam.gov/opportunities/v2/search?api_key=%s&postedFrom=%s&postedTo=%s&ptype=o,k,p&limit=1000&offset=%d"
                % (urllib.request.quote(key), frm, today.strftime("%m/%d/%Y"), page * 1000))
        L = d.get("opportunitiesData") or []
        for x in L:
            dl = str(x.get("responseDeadLine") or "")[:10]
            pocs = x.get("pointOfContact") or []
            em = next((p.get("email") for p in pocs if p.get("email")), "") or ""
            tel = next((p.get("phone") for p in pocs if p.get("phone")), "") or ""
            dept = x.get("fullParentPathName") or x.get("department") or ""
            if dl < T or not (em or tel) or re.search(r"DEFENSE|ARMY|NAVY|AIR FORCE|HOMELAND|MARINE|POLICE|SECURITY", dept, re.I): continue
            ct = [c for c in (["name", next((p.get("fullName") for p in pocs if p.get("fullName")), "")], ["email", em], ["phone", tel]) if c[1]]
            naics = str(x.get("naicsCode") or "")
            sec = {"23": "construction", "54": "professional", "33": "manufacturing", "31": "manufacturing", "32": "manufacturing", "42": "trade",
                   "48": "logistics", "49": "logistics", "51": "technology", "56": "services", "61": "education", "62": "health", "22": "energy"}.get(naics[:2], "services")
            ref = "us-" + str(x.get("noticeId"))
            out[ref] = [ref, "us", sec, "", "", (x.get("title") or "").strip(), dept.replace(".", " — "), "", "", dept.split(".")[-1].strip(),
                        str(x.get("postedDate") or "")[:10], dl, "", {"no": x.get("solicitationNumber") or "", "ct": ct, "email": em}]
        if len(L) < 1000: break
        time.sleep(1)
    save("us.json", list(out.values())); return len(out)
import re
for name, fn in (("ted", ted), ("wb", wb), ("ca", canada), ("ukcf", ukcf), ("ukfts", ukfts), ("us", usa)):
    try: print(name, fn())
    except Exception as e: print(name, "FAILED (previous file kept):", e, file=sys.stderr)
