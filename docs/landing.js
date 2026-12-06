// Landing page: numbers from the analysis, the scroll story, the before/after slider.
// The numbers typed into index.html are a fallback; data.js (written by the pipeline) overrides them.

(function () {
  const D = window.FLOOD_DATA;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  // ---------------------------------------------------------------- numbers
  const pct = {};
  if (D) {
    const S = Object.fromEntries(D.summary.map((r) => [r.metric, r.value]));
    const C = D.validation_report.categories;
    const T = D.run.totals_in_aoi;
    const whole = (v) => Math.round(v).toLocaleString('en-US');
    pct.flood_pct = 100 * S.likely_newly_flooded_area / D.run.aoi_ha;
    pct.crop_pct = 100 * S.potentially_exposed_cropland / T.cropland_ha;
    pct.drv_pct = 100 * S.potentially_exposed_drivable_roads / T.roads_drivable_km;
    pct.all_pct = 100 * S.potentially_exposed_all_roads / T.roads_all_km;
    const values = {
      flood_ha: whole(S.likely_newly_flooded_area),
      flood_pct: Math.round(pct.flood_pct),
      crop_ha: whole(S.potentially_exposed_cropland), crop_pct: pct.crop_pct.toFixed(1),
      drv_km: S.potentially_exposed_drivable_roads.toFixed(1), drv_pct: pct.drv_pct.toFixed(1),
      all_km: S.potentially_exposed_all_roads.toFixed(1), all_pct: pct.all_pct.toFixed(1),
      places: D.priority.length,
      tp: C.correctly_detected_flooding, fn: C.missed_flooding, fp: C.false_positives,
      tn: C.correctly_non_flooded, un: C.uncertain_cases,
    };
    document.querySelectorAll('[data-n]').forEach((el) => {
      if (values[el.dataset.n] !== undefined) el.textContent = values[el.dataset.n];
    });

    // One dot per reference point, grouped by result.
    const COL = { correctly_detected_flooding: '--tp', missed_flooding: '--fn', false_positives: '--fp', correctly_non_flooded: '--tn', uncertain_cases: '--un' };
    const order = Object.keys(COL);
    document.getElementById('dots').innerHTML = D.validation.slice()
      .sort((a, b) => order.indexOf(a.category) - order.indexOf(b.category))
      .map((v, i) => `<i style="--c: var(${COL[v.category]}); --i: ${i}" title="${esc(v.point_id)}"></i>`).join('');

    // First five places of the ranked list, each with a link that opens the spot in a phone map.
    const TYPE = { road: 'Road', cropland: 'Cropland', settlement_edge: 'Settlement at the water edge', mixed: 'Unsure zone' };
    document.getElementById('topPlaces').innerHTML = D.priority.slice(0, 5).map((p) =>
      `<li><span class="rk">${p.priority_rank}</span><div><b>${TYPE[p.asset_type] || esc(p.asset_type)}</b><p>${esc(p.priority_reason)}</p></div>
        <a class="mono" href="https://www.google.com/maps?q=${p.lat.toFixed(5)},${p.lon.toFixed(5)}" target="_blank" rel="noopener">${p.lat.toFixed(4)}, ${p.lon.toFixed(4)} ↗</a></li>`).join('');
  }

  // Count the hero numbers up once, keeping their format (thousands comma or one decimal).
  if (!calm) document.querySelectorAll('[data-count]').forEach((el) => {
    const text = el.textContent, end = parseFloat(text.replace(/,/g, '')), dec = (text.split('.')[1] || '').length;
    if (!isFinite(end)) return;
    const t0 = performance.now(), dur = 1100;
    const tick = (t) => {
      const k = Math.min(1, (t - t0) / dur), v = end * (1 - Math.pow(1 - k, 3));
      el.textContent = k === 1 ? text : (dec ? v.toFixed(dec) : Math.round(v).toLocaleString('en-US'));
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });

  // ---------------------------------------------------------------- background film
  const film = document.getElementById('film');
  if (calm) { film.removeAttribute('autoplay'); film.pause(); }
  else film.playbackRate = 0.8;

  // ---------------------------------------------------------------- scroll story
  // The beat nearest the middle of the screen decides which radar layer is shown.
  const story = document.getElementById('how'), beats = [...story.querySelectorAll('.beat')], tag = document.getElementById('stageTag');
  const setStep = (i) => {
    story.dataset.step = i; tag.textContent = beats[i].dataset.tag;
    beats.forEach((b, j) => b.classList.toggle('on', j === i));
  };
  setStep(0);
  const beatIO = new IntersectionObserver((entries) => {
    entries.forEach((e) => { if (e.isIntersecting) setStep(beats.indexOf(e.target)); });
  }, { rootMargin: '-48% 0px -48% 0px' });
  beats.forEach((b) => beatIO.observe(b));

  // ---------------------------------------------------------------- reveal blocks, fill share bars
  const SHARE_MAX = 15; // percent shown by a full bar
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add('in'); io.unobserve(e.target);
      e.target.querySelectorAll('[data-share]').forEach((s) => {
        const v = pct[s.dataset.share]; if (v !== undefined) s.firstElementChild.style.width = Math.min(100, 100 * v / SHARE_MAX) + '%';
      });
    });
  }, { threshold: 0.12 });
  document.querySelectorAll('.reveal').forEach((el) => io.observe(el));

  // ---------------------------------------------------------------- before / after slider
  const cmp = document.getElementById('cmp');
  const range = cmp.querySelector('input[type=range]');
  range.addEventListener('input', () => cmp.style.setProperty('--x', range.value + '%'));
  const water = cmp.querySelector('.water');
  document.getElementById('showWater').addEventListener('change', (e) => { water.hidden = !e.target.checked; });
})();
