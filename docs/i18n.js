// Language switch: English (source), Russian, Uzbek.
// The pages are written in English. This file swaps visible text after it is drawn, using the
// word lists in i18n.ru.js and i18n.uz.js. A phrase that is not in the list stays in English.
// Numbers inside a phrase are kept: the lists store them as "#" (or "#1", "#2" when the order changes).
(function () {
  const LANGS = { en: 'EN', ru: 'RU', uz: 'UZ' };
  let lang = new URLSearchParams(location.search).get('lang');
  try { if (lang in LANGS) localStorage.setItem('lang', lang); else lang = localStorage.getItem('lang'); } catch (e) {}
  if (!(lang in LANGS)) lang = 'en';
  window.LANG = lang;
  document.documentElement.lang = lang;

  const NUM = /[−-]?\d[\d,.]*\d|[−-]?\d/g;                       // a number, with thousands commas or a decimal point
  const squeeze = (s) => s.replace(/\s+/g, ' ').trim();
  const dict = (window.I18N || {})[lang] || {};
  const rules = ((window.I18N_RULES || {})[lang] || []).map(([re, to]) => [new RegExp(re), to]);
  const missed = window.I18N_MISSED = new Set();                    // phrases with no translation (for checking)
  const seen = window.I18N_SEEN = new Set();                        // every English phrase met (used to build the lists)

  function translate(text) {
    const key = squeeze(text);
    if (!key || !/[A-Za-z]/.test(key)) return null;
    seen.add(key);
    let out = dict[key];
    if (out == null) {
      const nums = key.match(NUM) || [], general = dict[key.replace(NUM, '#')];
      if (general != null && nums.length) { let i = 0; out = general.replace(/(#)?#(\d)?/g, (m, hash, n) => (hash || '') + (nums[n ? n - 1 : i++] ?? '')); }   // "##" = a literal # before a number
      else { const rule = rules.find(([re]) => re.test(key)); if (rule) out = key.replace(rule[0], rule[1]); }
      if (out == null) { if (lang !== 'en') missed.add(key); return null; }
    }
    return text.replace(/^(\s*)[\s\S]*?(\s*)$/, (m, a, b) => a + out + b);
  }

  const SKIP = { SCRIPT: 1, STYLE: 1, CODE: 1, NOSCRIPT: 1 }, ATTRS = ['title', 'aria-label', 'placeholder', 'alt'];
  function visit(root) {
    if (root.nodeType === 3) return swap(root);
    if (root.nodeType !== 1 || SKIP[root.tagName] || root.closest('[data-keep]')) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode: (n) => n.nodeType === 1 && (SKIP[n.tagName] || n.hasAttribute('data-keep')) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
    for (let n = root; n; n = walker.nextNode()) {
      if (n.nodeType === 3) swap(n);
      else for (const a of ATTRS) { const v = n.getAttribute(a); if (v && n['__' + a] !== v) { const t = translate(v); if (t != null) { n['__' + a] = t; n.setAttribute(a, t); } } }
    }
  }
  function swap(node) {
    if (node.__done === node.nodeValue) return;                     // our own change, or already handled
    const t = translate(node.nodeValue);
    node.__done = t ?? node.nodeValue;
    if (t != null) node.nodeValue = t;
  }

  function start() {
    visit(document.body);
    const t = translate(document.title); if (t != null) document.title = t;
    new MutationObserver((list) => { for (const m of list) { if (m.type === 'characterData') swap(m.target); else m.addedNodes.forEach(visit); } })
      .observe(document.body, { childList: true, subtree: true, characterData: true });
    // the switch itself, at the right end of the top bar
    const bar = document.querySelector('.nav');
    if (bar) {
      const box = document.createElement('div');
      box.className = 'lang'; box.setAttribute('data-keep', ''); box.setAttribute('role', 'group'); box.setAttribute('aria-label', 'Language');
      box.innerHTML = Object.entries(LANGS).map(([k, v]) => `<button data-lang="${k}" class="${k === lang ? 'on' : ''}">${v}</button>`).join('');
      box.onclick = (e) => { const b = e.target.closest('[data-lang]'); if (!b) return; try { localStorage.setItem('lang', b.dataset.lang); } catch (err) {}
        const u = new URL(location.href); u.searchParams.delete('lang'); location.href = u.toString(); if (u.toString() === location.href) location.reload(); };
      if (!bar.querySelector('.nav-note, .nav-cta')) box.style.marginLeft = 'auto';
      bar.appendChild(box);
    }
  }
  if (lang === 'en') { window.I18N = { en: {} }; }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
