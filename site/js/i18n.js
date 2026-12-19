/* Hindi for the booth website. js/i18n-hi.js (built from scripts/i18n/site_hi_source.py) maps each English
 * line; patterns cover lines with numbers or names. With Hindi on, a watcher swaps every English line on the
 * page for its Hindi line, including text the page adds later. Kept in English: the sample SMS, the documents,
 * names and the voice assistant's card. The choice is remembered on this device. */
(function () {
  const KEY = "gha-site-lang";
  const HI = window.GHA_HI || { exact: {}, patterns: [] };
  const RX = HI.patterns.map(([rx, out]) => [new RegExp(rx), out]);
  const SKIP = "script,style,noscript,textarea,pre,code,.vdock,.doc pre,.letter,[data-no-tr]";
  const SKIP_ATTR = ".vdock,[data-no-tr]";
  let lang = "en";
  try { lang = localStorage.getItem(KEY) === "hi" ? "hi" : "en"; } catch (e) { /* private mode */ }
  if (new URLSearchParams(location.search).get("lang") === "hi") lang = "hi";

  const own = Object.prototype.hasOwnProperty;
  function line(s) {
    if (own.call(HI.exact, s)) return HI.exact[s];
    for (const [rx, out] of RX) {
      const m = s.match(rx);
      if (!m) continue;
      return out.replace(/\$(\d)/g, (_, i) => m[+i] ?? "").replace(/\{(\d)(,|;|\|and)?\}/g, (_, i, sep) => {
        const part = m[+i] ?? "";
        if (sep === ",") return part.split(", ").map(word).join(", ");
        if (sep === ";") return part.split("; ").map(word).join("; ");
        if (sep === "|and") return part.split(" and ").map(word).join(" और ");
        return word(part);
      });
    }
    return null;
  }
  const word = (s) => line(s) ?? s;
  function text(n) {
    const v = n.nodeValue, core = v.replace(/\s+/g, " ").trim();
    if (!core || !/[A-Za-z]/.test(core) || !n.parentElement || n.parentElement.closest(SKIP)) return;
    const h = line(core);
    if (h != null && h !== core) n.nodeValue = v.replace(/^(\s*)[\s\S]*?(\s*)$/, (_, a, b) => a + h + b);
  }
  function attrs(el) {
    if (el.closest(SKIP_ATTR)) return;
    for (const a of ["placeholder", "aria-label", "alt", "title"]) {
      const v = el.getAttribute(a);
      const h = v && line(v.trim());
      if (h != null && h !== v.trim()) el.setAttribute(a, h);
    }
  }
  function tree(node) {
    if (node.nodeType === 3) return text(node);
    if (node.nodeType !== 1) return;
    const w = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) text(n);
    attrs(node);
    node.querySelectorAll("[placeholder],[aria-label],[alt],[title]").forEach(attrs);
  }

  function button() {
    const b = document.createElement("button");
    b.type = "button";
    b.id = "lang-toggle";
    b.className = "btn btn-ghost btn-sm lang-toggle";
    b.setAttribute("data-no-tr", "");
    b.lang = lang === "hi" ? "en" : "hi";
    b.textContent = lang === "hi" ? "English" : "हिंदी";
    b.setAttribute("aria-label", lang === "hi" ? "Show this site in English" : "यह साइट हिंदी में देखें");
    b.addEventListener("click", (ev) => {
      if (!ev.isTrusted) return;
      try { localStorage.setItem(KEY, lang === "hi" ? "en" : "hi"); } catch (e) { /* ignore */ }
      const u = new URL(location.href);
      if (u.searchParams.has("lang")) { u.searchParams.delete("lang"); location.replace(u.toString()); }
      else location.reload();
    });
    return b;
  }

  function start() {
    const slot = document.getElementById("account") || document.querySelector(".login-wrap");
    if (slot) slot.prepend(button());
    if (lang !== "hi") return;
    document.documentElement.lang = "hi";
    document.title = document.title.split(" · ").map(word).join(" · ");
    // links to the app open it in Hindi too
    const fixLinks = () => document.querySelectorAll("a.app-link").forEach((a) => {
      const u = new URL(a.getAttribute("href"), location.href);
      if (u.origin !== location.origin || u.pathname.startsWith("/booth") || u.searchParams.get("lang") === "hi") return;
      u.searchParams.set("lang", "hi");
      a.href = u.toString();
    });
    tree(document.body);
    fixLinks();
    new MutationObserver((list) => {
      for (const m of list) {
        if (m.type === "childList") m.addedNodes.forEach(tree);
        else if (m.type === "characterData") text(m.target);
        else if (m.target.nodeType === 1) attrs(m.target);
      }
      fixLinks();
    }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true,
      attributeFilter: ["placeholder", "aria-label", "alt", "title", "href"] });
  }
  window.SiteLang = { lang, line };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
