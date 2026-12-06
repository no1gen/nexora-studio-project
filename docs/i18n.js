// Language switch: English (source), Russian, Uzbek.
// The pages are written in English. This file swaps visible text as soon as it is drawn, using the
// word lists in i18n.ru.js and i18n.uz.js (built by src/i18n_words.py). A phrase that is not in a
// list stays in English. Numbers inside a phrase are kept: the lists store them as "#"
// ("#1", "#2" when the order changes; "##" is a literal # before a number).
// Switching does not reload the page: every text keeps its English original and is redrawn.
(function () {
  const LANGS = { en: 'EN', ru: 'RU', uz: 'UZ' };
  let lang = new URLSearchParams(location.search).get('lang');
  try { if (lang in LANGS) localStorage.setItem('lang', lang); else lang = localStorage.getItem('lang'); } catch (e) {}
  if (!(lang in LANGS)) lang = 'en';

  const NUM = /[−-]?\d[\d,.]*\d|[−-]?\d/g;                     // a number, with thousands commas or a decimal point
  const squeeze = (s) => s.replace(/\s+/g, ' ').trim();
  const seen = window.I18N_SEEN = new Set(), missed = window.I18N_MISSED = new Set();   // for checking the lists
  let dict = {}, rules = [];
  function use(code) {
    lang = code; window.LANG = code; document.documentElement.lang = code;
    dict = (code !== 'en' && (window.I18N || {})[code]) || {};
    rules = ((code !== 'en' && (window.I18N_RULES || {})[code]) || []).map(([re, to]) => [new RegExp(re), to]);
  }
  use(lang);

  // English text -> text in the current language (the English itself when there is no translation)
  function translate(text) {
    const key = squeeze(text);
    if (!key || !/[A-Za-z]/.test(key)) return text;
    seen.add(key);
    if (lang === 'en') return text;
    let out = dict[key];
    if (out == null) {
      const nums = key.match(NUM) || [], general = dict[key.replace(NUM, '#')];
      if (general != null && nums.length) { let i = 0; out = general.replace(/(#)?#(\d)?/g, (m, hash, n) => (hash || '') + (nums[n ? n - 1 : i++] ?? '')); }
      else { const rule = rules.find(([re]) => re.test(key)); if (rule) out = key.replace(rule[0], rule[1]); }
      if (out == null) { missed.add(key); return text; }
    }
    return text.replace(/^(\s*)[\s\S]*?(\s*)$/, (m, a, b) => a + out + b);
  }

  const SKIP = { SCRIPT: 1, STYLE: 1, CODE: 1, NOSCRIPT: 1 }, ATTRS = ['title', 'aria-label', 'placeholder', 'alt'];
  // Each text node and attribute remembers its English original (__en) and what we last wrote (__shown).
  // If the page has changed the text since, the new text is the new English original.
  function swap(node) {
    if (node.nodeValue !== node.__shown) node.__en = node.nodeValue;
    const t = translate(node.__en);
    node.__shown = t;
    if (node.nodeValue !== t) node.nodeValue = t;
  }
  function swapAttrs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute(a); if (v == null) continue;
      const store = el.__attrs || (el.__attrs = {}), was = store[a];
      if (!was || was.shown !== v) store[a] = { en: v };
      const t = translate(store[a].en); store[a].shown = t;
      if (v !== t) el.setAttribute(a, t);
    }
  }
  function visit(root) {
    if (root.nodeType === 3) { if (!root.parentElement || !root.parentElement.closest('[data-keep], script, style, code')) swap(root); return; }
    if (root.nodeType !== 1 || SKIP[root.tagName] || root.closest('[data-keep]')) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode: (n) => n.nodeType === 1 && (SKIP[n.tagName] || n.hasAttribute('data-keep')) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
    for (let n = root; n; n = walker.nextNode()) { if (n.nodeType === 3) swap(n); else swapAttrs(n); }
  }
  let titleEn = document.title;
  function all() { visit(document.body); document.title = translate(titleEn); }

  // The switch itself, at the right end of the top bar.
  function addSwitch() {
    const bar = document.querySelector('.nav'); if (!bar) return;
    const box = document.createElement('div');
    box.className = 'lang'; box.setAttribute('data-keep', ''); box.setAttribute('role', 'group'); box.setAttribute('aria-label', 'Language');
    box.innerHTML = Object.entries(LANGS).map(([k, v]) => `<button data-lang="${k}" class="${k === lang ? 'on' : ''}">${v}</button>`).join('');
    box.onclick = (e) => {
      const b = e.target.closest('[data-lang]'); if (!b || b.dataset.lang === lang) return;
      try { localStorage.setItem('lang', b.dataset.lang); } catch (err) {}
      use(b.dataset.lang); all();
      box.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
      const u = new URL(location.href); if (u.searchParams.has('lang')) { u.searchParams.set('lang', lang); history.replaceState(null, '', u); }
    };
    if (!bar.querySelector('.nav-note, .nav-cta')) box.style.marginLeft = 'auto';
    bar.appendChild(box);
  }

  // This script is the last thing in the page, so everything already drawn is translated before the first paint;
  // anything the page draws later is translated in the same frame.
  addSwitch(); all();
  new MutationObserver((list) => {
    for (const m of list) {
      if (m.type === 'characterData') visit(m.target);
      else if (m.type === 'attributes') { if (!m.target.closest('[data-keep]')) swapAttrs(m.target); }
      else m.addedNodes.forEach(visit);
    }
  }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  const titleNode = document.querySelector('title');
  if (titleNode) new MutationObserver(() => { if (document.title !== translate(titleEn)) { titleEn = document.title; document.title = translate(titleEn); } }).observe(titleNode, { childList: true });
})();
