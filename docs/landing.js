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
    const dots = document.getElementById('dots');
    if (dots) dots.innerHTML = D.validation.slice()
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
  const film = document.getElementById('film'), hero = film.closest('.hero');
  if (calm) { film.removeAttribute('autoplay'); film.pause(); }
  else {
    film.playbackRate = 0.8;
    // do not decode video nobody can see
    new IntersectionObserver(([e]) => { e.isIntersecting ? film.play().catch(() => {}) : film.pause(); }).observe(hero);
  }

  // ---------------------------------------------------------------- everything tied to scroll position
  // One handler, one frame at a time: header state, hero drift, and the radar layers of the story.
  const nav = document.getElementById('nav');
  const story = document.getElementById('how'), beats = [...story.querySelectorAll('.beat')];
  const tag = document.getElementById('stageTag'), rail = [...story.querySelectorAll('.rail li')];
  const clamp = (v) => Math.max(0, Math.min(1, v));
  let centers = [], heroH = 1, storyTop = 0, storyEnd = 0, bandTop = 0, bandH = 1, lastStep = -1, queued = false;
  const band = document.getElementById('band'), bandFilm = band.querySelector('video');
  const measure = () => {
    centers = beats.map((b) => { const r = b.getBoundingClientRect(); return r.top + scrollY + r.height / 2; });
    heroH = hero.offsetHeight; storyTop = story.offsetTop; storyEnd = storyTop + story.offsetHeight;
    bandTop = band.offsetTop; bandH = band.offsetHeight;
  };
  const frame = () => {
    queued = false;
    const y = scrollY, vh = innerHeight;
    // header stays in place: clear at the very top, dark glass after
    nav.classList.toggle('top', y < 24);
    // hero: film grows a little and the text lifts away
    if (!calm && y <= heroH) hero.style.setProperty('--h', (y / heroH).toFixed(3));
    // second film drifts a little slower than the page
    if (!calm && y + vh > bandTop && y < bandTop + bandH) band.style.setProperty('--b', Math.max(-1, Math.min(1, ((y + vh / 2) - (bandTop + bandH / 2)) / vh)).toFixed(3));
    // story: s runs 0..4 with the scroll; each layer follows its own part of it
    if (y + vh < storyTop || y > storyEnd) return;
    const mid = y + vh / 2;
    let s = 0;
    if (mid >= centers[centers.length - 1]) s = centers.length - 1;
    else for (let i = 0; i < centers.length - 1; i++) {
      if (mid >= centers[i] && mid < centers[i + 1]) {
        const t = clamp(((mid - centers[i]) / (centers[i + 1] - centers[i]) - 0.2) / 0.6);
        s = i + t * t * (3 - 2 * t); break;
      }
    }
    const st = story.style;
    st.setProperty('--a', clamp(s).toFixed(3)); st.setProperty('--w', clamp(s - 1).toFixed(3));
    st.setProperty('--r', clamp(s - 2).toFixed(3)); st.setProperty('--d', clamp(s - 3).toFixed(3));
    st.setProperty('--fill', (s / (centers.length - 1)).toFixed(3));
    const step = Math.round(s);
    if (step !== lastStep) {
      lastStep = step; tag.textContent = beats[step].dataset.tag;
      beats.forEach((b, j) => b.classList.toggle('on', j === step));
      rail.forEach((li, j) => li.classList.toggle('on', j <= step));
    }
  };
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };
  measure(); frame();
  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', () => { measure(); onScroll(); });
  addEventListener('load', () => { measure(); onScroll(); });

  // second film plays only while it is on screen
  if (!calm) new IntersectionObserver(([e]) => { e.isIntersecting ? bandFilm.play().catch(() => {}) : bandFilm.pause(); }, { rootMargin: '200px' }).observe(band);
  else { bandFilm.removeAttribute('autoplay'); bandFilm.pause(); }

  // children of staggered blocks get their place in the queue
  document.querySelectorAll('[data-stagger]').forEach((box) => [...box.children].forEach((el, i) => el.style.setProperty('--i', i)));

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
  let touched = false; range.addEventListener('pointerdown', () => { touched = true; });
  if (!calm) new IntersectionObserver(([e], o) => {
    if (!e.isIntersecting) return; o.disconnect();
    const t0 = performance.now(), dur = 2200;
    const sway = (t) => {
      const k = (t - t0) / dur; if (k >= 1 || touched) return;
      const x = 46 + 20 * Math.sin(k * Math.PI * 2) * (1 - k);
      range.value = x; cmp.style.setProperty('--x', x + '%'); requestAnimationFrame(sway);
    };
    requestAnimationFrame(sway);
  }, { threshold: 0.5 }).observe(cmp);
  const water = cmp.querySelector('.water');
  document.getElementById('showWater').addEventListener('change', (e) => { water.hidden = !e.target.checked; });
})();
