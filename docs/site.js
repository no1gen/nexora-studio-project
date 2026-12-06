// Which flood to show on this page: no parameter = Sardoba, ?site=sindh = the second test site.
// Loads the matching data file and keeps the choice when the visitor moves between pages.
(function () {
  const key = new URLSearchParams(location.search).get('site') === 'sindh' ? 'sindh' : '';
  window.SITE_BASE = key ? 'sites/' + key + '/' : '';
  document.write('<script src="' + window.SITE_BASE + 'data.js?v=28"><\/script>');
  if (window.SITE_WANTS_ROUTES) document.write('<script src="' + window.SITE_BASE + 'routes.js?v=28"><\/script>');
  if (key) document.addEventListener('DOMContentLoaded', () => document.querySelectorAll('a[href]').forEach((a) => {
    const h = a.getAttribute('href');
    if (/^(dashboard|3d|field-sheet)\.html/.test(h) && !/site=/.test(h)) a.setAttribute('href', h.replace(/(\.html)(\?)?/, (m, e, q) => e + '?site=' + key + (q ? '&' : '')));
  }));
})();
