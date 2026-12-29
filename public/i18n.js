/* Egypt Industrial Hub: English / French layer over the Arabic page.
   Arabic stays the source. Text nodes and a few attributes are swapped from i18n-<lang>.json
   (x = exact texts, p = patterns with {n} numbers and {m} months). Unknown text stays as it is. */
(function () {
  var L = window.LANG || "ar";
  if (L === "ar") return;
  var AR = /[\u0600-\u06FF]/, D = null, ATTR = ["placeholder", "title", "aria-label", "alt"];
  var MONRE = "(يناير|فبراير|مارس|أبريل|إبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)";
  function digits(t) {
    return t.replace(/[٠-٩]/g, function (d) { return "٠١٢٣٤٥٦٧٨٩".indexOf(d); }).replace(/٬/g, ",").replace(/٫/g, ".").replace(/٪/g, "%");
  }
  function num(n) {
    if (L !== "fr") return n;
    return n.replace(/,/g, "\u202f").replace(/\.(?=\d)/g, ",");
  }
  function one(t) {
    t = digits(t);
    if (D.x[t] != null) return D.x[t];
    var nums = [], mons = [];
    var k = t.replace(/[0-9][0-9,.]*/g, function (m) { nums.push(m); return "{n}"; });
    if (!AR.test(k)) return t.replace(/[0-9][0-9,.]*/g, function (m) { return num(m); });
    var k2 = k.replace(new RegExp("(\\{n\\} )" + MONRE + "(?= \\{n\\}|$)", "g"), function (a, b, m) { mons.push(m); return b + "{m}"; });
    var p = D.p[k2] != null ? D.p[k2] : (D.p[k] != null ? (mons = [], D.p[k]) : null);
    if (p == null) return null;
    var i = 0, j = 0;
    return p.replace(/\{n\}/g, function () { return num(nums[i++] || ""); })
            .replace(/\{m\}/g, function () { var m = mons[j++]; var x = D.mo.indexOf(m === "إبريل" ? "أبريل" : m); return x >= 0 ? D.m[x] : m; });
  }
  function parens(t) {
    var m = t.match(/^(.*?)\s*\(([0-9٠-٩][0-9٠-٩٬,.]*)\)$/);
    if (!m) return null; var b = one(m[1]); if (b == null) b = split(m[1], 1);
    return b == null ? null : b + " (" + num(digits(m[2])) + ")";
  }
  var SEPS = [/(\s*·\s*)/, /( – | - |، )/];
  function split(t, lvl) {
    if (lvl >= SEPS.length) return null;
    var parts = t.split(SEPS[lvl]);
    if (parts.length < 2) return split(t, lvl + 1);
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i];
      if (i % 2) { out.push(p === "، " ? ", " : (p.indexOf("·") >= 0 ? (i === 1 && !parts[0].trim() ? "· " : " · ") : p)); continue; }
      if (!p.trim() || !AR.test(p)) { out.push(digits(p)); continue; }
      var q = p.trim(), r = one(q);
      if (r == null) r = parens(q);
      if (r == null) r = split(q, lvl + 1);
      if (r == null) return null;
      out.push(r);
    }
    return out.join("");
  }
  function seg(t) { var r = parens(t); return r != null ? r : split(t, 0); }
  function T(s) {
    if (!s || !AR.test(s)) return null;
    var t = s.replace(/\s+/g, " ").trim(); if (!t) return null;
    var r = one(t); if (r == null) r = seg(t);
    if (r == null) return null;
    var lead = /^\s/.test(s) ? " " : "", trail = /\s$/.test(s) ? " " : "";
    return lead + r + trail;
  }
  window.tr = function (s) { if (!D) return s; var r = T(String(s)); return r == null ? s : r; };
  function skip(el) { return !el || el.closest("script,style,textarea,[data-noi18n]"); }
  function skipA(el) { return !el || el.closest("script,style,[data-noi18n]"); }
  function doNode(n) {
    if (n.nodeType === 3) {
      if (skip(n.parentElement)) return;
      var r = T(n.nodeValue); if (r != null && r !== n.nodeValue) n.nodeValue = r;
    } else if (n.nodeType === 1) {
      if (skipA(n)) return;
      for (var a = 0; a < ATTR.length; a++) {
        var v = n.getAttribute && n.getAttribute(ATTR[a]);
        if (v) { var r2 = T(v); if (r2 != null) n.setAttribute(ATTR[a], r2); }
      }
      if (n.tagName === "INPUT" && (n.type === "submit" || n.type === "button") && n.value) { var r3 = T(n.value); if (r3 != null) n.value = r3; }
      var w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT), c;
      while ((c = w.nextNode())) {
        if (c.nodeType === 3) { if (!skip(c.parentElement)) { var r4 = T(c.nodeValue); if (r4 != null && r4 !== c.nodeValue) c.nodeValue = r4; } }
        else if (!skipA(c)) {
          for (var b = 0; b < ATTR.length; b++) { var v2 = c.getAttribute(ATTR[b]); if (v2) { var r5 = T(v2); if (r5 != null) c.setAttribute(ATTR[b], r5); } }
        }
      }
    }
  }
  function title() {
    var r = T(document.title); if (r != null) document.title = r;
    var m = document.querySelector('meta[name="description"]'); if (m) { var r2 = T(m.content); if (r2 != null) m.content = r2; }
  }
  function start() {
    doNode(document.body); title();
    new MutationObserver(function (ms) {
      for (var i = 0; i < ms.length; i++) {
        var m = ms[i];
        if (m.type === "characterData") doNode(m.target);
        else if (m.type === "attributes") doNode(m.target);
        else for (var j = 0; j < m.addedNodes.length; j++) doNode(m.addedNodes[j]);
      }
    }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTR });
    new MutationObserver(title).observe(document.querySelector("title"), { childList: true });
    document.documentElement.classList.remove("i18n-wait");
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest(".lng a[data-l]"); if (!a) return;
    e.preventDefault(); try { localStorage.setItem("eih-lang", a.getAttribute("data-l")); } catch (x) {}
    location.href = location.pathname + "?lang=" + a.getAttribute("data-l") + location.hash;
  });
  fetch("i18n-" + L + ".json?v=1").then(function (r) { return r.json(); }).then(function (d) {
    D = d;
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
  }).catch(function () { document.documentElement.classList.remove("i18n-wait"); });
})();
