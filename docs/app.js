const BRAND = { name: 'Mirob', team: 'Nexora Studio' };   // change here to rename

const BASE = window.SITE_BASE || '', SITE = window.FLOOD_DATA.site;   // SITE is null for Sardoba, set for the second test site
const D = window.FLOOD_DATA, P = D.run.parameters, TOT = D.run.totals_in_aoi;
const S = Object.fromEntries(D.summary.map(r => [r.metric, r.value]));
const $ = (id) => document.getElementById(id);
const fmt = (v, d = 0) => Number(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const RG = Object.fromEntries(D.run.confidence_ranges.map(r => [r.scenario, r])), LV = D.run.confidence_levels_ha;
const pct = (a, b) => (100 * a / b).toFixed(1) + '%';

$('brandName').textContent = BRAND.name;
// dates of the two radar images, e.g. "23 Apr 2020"
const dayOf = (iso) => new Date(iso.slice(0, 10) + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
const DAY = { pre: dayOf(D.run.dates.pre), post: dayOf(D.run.dates.post) };
$('sideL').textContent = 'Before · ' + DAY.pre; $('sideR').textContent = 'After · ' + DAY.post;
$('navNote').textContent = `Sentinel-1 · ${DAY.pre.replace(/ \d{4}$/, '')} → ${DAY.post}`;
const SECOND_SITE_READY = true;    // set to true once docs/sites/sindh/ has been built by src/run_site.py
if (SECOND_SITE_READY || SITE) $('siteSw').innerHTML = [['', 'Sardoba, Uzbekistan · 2020'], ['sindh', 'Sindh, Pakistan · 2022']].map(([k, n]) => `<a class="${(SITE ? SITE.key : '') === k ? 'on' : ''}" href="dashboard.html${k ? '?site=' + k : ''}">${n}</a>`).join('');
if (SITE) $('siteNote').hidden = false;
document.title = 'Mirob · Flood map';

// ---------------------------------------------------------------- map
const map = L.map('map', { preferCanvas: true, zoomControl: false, maxZoom: 18, zoomSnap: 0.25 }).fitBounds(D.bounds, { padding: [10, 10] });
L.control.zoom({ position: 'bottomright' }).addTo(map);
L.control.scale({ imperial: false, position: 'bottomright' }).addTo(map);
['base', 'sar', 'mask', 'vec', 'pts'].forEach((p, i) => { map.createPane(p).style.zIndex = 200 + i * 50; });
// On high-density screens ask for tiles one level deeper and draw them at half size, so the photo stays sharp.
const HD = devicePixelRatio > 1 ? { tileSize: 128, zoomOffset: 1, maxNativeZoom: 16 } : { maxNativeZoom: 17 };
const bases = {
  // the same satellite photo, shown grey and dim so the result layers stand out (see .dim-tiles in style.css)
  Dark: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { pane: 'base', maxZoom: 18, ...HD, className: 'dim-tiles', attribution: 'Esri World Imagery' }),
  Satellite: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { pane: 'base', maxZoom: 18, ...HD, attribution: 'Esri World Imagery' }),
};
const BASE_NAME = { Dark: 'Dimmed', Satellite: 'Satellite' };
// Result areas are drawn as vector shapes, so their edges stay sharp at any zoom.
// The small picture of the same mask is shown first and replaced when the shapes have loaded.
const sharp = (png, opacity, file, style) => {
  const group = L.layerGroup([L.imageOverlay(BASE + 'layers/' + png, D.bounds, { pane: 'mask', opacity, interactive: false })]);
  let asked = false;
  group.on('add', () => {
    if (asked) return; asked = true;
    fetch(BASE + 'geojson/' + file).then(r => r.json()).then(g => { group.clearLayers(); group.addLayer(L.geoJSON(g, { pane: 'mask', interactive: false, style })); }).catch(() => {});
  });
  return group;
};
const img = (file, opacity, pane = 'mask') => L.imageOverlay(BASE + 'layers/' + file, D.bounds, { pane, opacity, interactive: false });
const sar = { pre: img('sar_pre_vv.webp', 1, 'sar'), post: img('sar_post_vv.webp', 1, 'sar') };
const CAT = { correctly_detected_flooding: ['Water, found', '--tp'], false_positives: ['Dry, marked as water', '--fp'], missed_flooding: ['Water, missed', '--fn'], correctly_non_flooded: ['Dry, marked dry', '--tn'], uncertain_cases: ['Reference unsure', '--un'] };
const prioM = {}, valM = {};
// Roads cut at the water edge. Drivable classes are solid, tracks and paths are dashed.
const roadLayer = (drivable) => L.geoJSON(D.exposed_roads, { pane: 'vec', bubblingMouseEvents: false,
  filter: (f) => !!f.properties.is_drivable === drivable,
  style: { color: css('--road'), weight: drivable ? 4 : 2, opacity: 1, dashArray: drivable ? null : '3 5' },
  onEachFeature: (f, l) => l.bindPopup(`<b>${esc(f.properties.highway)} road</b> ${esc(f.properties.ref || f.properties.name || '')}<br>${f.properties.exposed_km.toFixed(2)} km inside the water<br><span class="muted">${drivable ? 'Drivable' : 'Not a drivable class'} · estimate, road map is current, not from the flood date</span>`) });
const LAY = {
  flood: { name: 'New water, confident', sw: '--water', on: true, layer: sharp('flood.png', 0.75, 'flood.geojson', { color: '#8cc8ff', weight: 0.7, opacity: 0.9, fillColor: css('--water'), fillOpacity: 0.7 }) },
  crop: { name: 'Cropland in the water', sw: '--crop', on: false, layer: sharp('cropland_exposed.png', 0.9, 'flooded_cropland.geojson', { stroke: false, fillColor: css('--crop'), fillOpacity: 0.85 }) },
  roadsDrv: { name: 'Drivable roads in the water', sw: '--road', cls: 'line', on: true, layer: roadLayer(true) },
  roadsOther: { name: 'Tracks and paths in the water', sw: '', cls: 'dash', on: true, layer: roadLayer(false) },
  prio: { name: 'Places to check first', sw: '--brand', cls: 'dot', on: true, layer: L.layerGroup(D.priority.map(p => (prioM[p.location_id] = L.marker([p.lat, p.lon], { pane: 'pts', icon: L.divIcon({ className: '', html: `<div class="pin">${p.priority_rank}</div>`, iconSize: [26, 26], iconAnchor: [13, 13] }) })
      .bindPopup(`<b>#${p.priority_rank} · ${esc(p.asset_type.replace('_', ' '))}</b><br>${esc(p.priority_reason)}<br><span class="muted">Confidence: ${esc(p.confidence)} · ${esc(p.location_id)} · ${p.lat.toFixed(5)}, ${p.lon.toFixed(5)}</span><br><a href="https://www.google.com/maps?q=${p.lat.toFixed(5)},${p.lon.toFixed(5)}" target="_blank" rel="noopener">Open in a phone map ↗</a>`)))) },
  perm: { name: 'Older water', sw: '--perm', on: true, layer: img('permanent_water.png', 0.9) },
  aoi: { name: 'Study area', sw: '', cls: 'aoi', on: true, layer: L.geoJSON(D.aoi, { pane: 'vec', interactive: false, style: { color: '#ffffff', weight: 2.2, fill: false, dashArray: '7 6' } }) },
  val: { name: '36 check points', sw: '--tp', cls: 'dot', on: false, more: true, layer: L.layerGroup(D.validation.map(v => (valM[v.point_id] = L.circleMarker([v.lat, v.lon], { pane: 'pts', bubblingMouseEvents: false, radius: 8, color: '#fff', weight: 2, fillColor: css(CAT[v.category][1]), fillOpacity: 1 })
      .bindPopup(`<b>${esc(v.point_id)}</b> · ${CAT[v.category][0]}<br>Reference: <b>${esc(v.suggested_label.replace('_', '-'))}</b> · Our map: <b>${esc(v.model_output.replace('_', '-'))}</b><br><span class="muted">Signal change VV ${v.d_vv_db} dB · VH ${v.d_vh_db} dB</span>`)))) },
  unc: { name: 'Probable water, not counted', sw: '--unc', on: false, layer: img('uncertain.png', 0.9) },
  weak: { name: 'Weak signal, not counted', sw: '--weak', on: false, layer: img('weak.png', 0.85) },
  roadsAll: { name: 'Main road network', sw: '--ink-2', cls: 'line', on: false, more: true, layer: L.geoJSON(D.all_roads, { pane: 'vec', interactive: false, style: { color: '#ffffff', weight: 1.5, opacity: .85 } }) },
};
const VIEWS = { flood: 'Flood map', pre: 'Before', post: 'After', swipe: 'Compare' };
const state = { view: 'flood', base: 'Dark' };
const sw = (k) => `<span class="sw ${LAY[k].cls || ''}" style="background:var(${LAY[k].sw || '--ink'})"></span>`;

// drag handle that splits the before and after images
const swipe = $('swipe'); let frac = 0.5;
function clipSwipe() {
  if (state.view !== 'swipe') return;
  const m = $('mapwrap').getBoundingClientRect(), x = m.left + m.width * frac;
  swipe.style.left = (m.width * frac - 2) + 'px';
  for (const [key, left] of [['pre', true], ['post', false]]) {
    const im = sar[key].getElement(); if (!im) continue;
    const r = im.getBoundingClientRect(), f = Math.min(100, Math.max(0, (x - r.left) / r.width * 100));
    im.style.clipPath = left ? `inset(0 ${100 - f}% 0 0)` : `inset(0 0 0 ${f}%)`;
  }
}
swipe.addEventListener('pointerdown', (e) => {
  swipe.setPointerCapture(e.pointerId); map.dragging.disable();
  const move = (ev) => { const r = $('mapwrap').getBoundingClientRect(); frac = Math.min(.97, Math.max(.03, (ev.clientX - r.left) / r.width)); clipSwipe(); };
  swipe.addEventListener('pointermove', move);
  swipe.addEventListener('pointerup', () => { swipe.removeEventListener('pointermove', move); map.dragging.enable(); }, { once: true });
});
map.on('move zoom zoomend moveend resize', clipSwipe);

function apply() {
  const radar = state.view !== 'flood';
  Object.values(sar).forEach(l => map.removeLayer(l));
  (state.view === 'swipe' ? ['pre', 'post'] : sar[state.view] ? [state.view] : []).forEach(k => { sar[k].addTo(map); sar[k].getElement().style.clipPath = ''; });
  swipe.style.display = $('sideL').style.display = $('sideR').style.display = state.view === 'swipe' ? 'block' : 'none';
  if (state.view === 'swipe') requestAnimationFrame(clipSwipe);
  Object.entries(bases).forEach(([k, l]) => (!radar && k === state.base) ? l.addTo(map) : map.removeLayer(l));
  // radar views show the raw picture; result layers come back on the flood map
  Object.entries(LAY).forEach(([k, o]) => (o.on && (!radar || k === 'aoi')) ? o.layer.addTo(map) : map.removeLayer(o.layer));
  $('views').innerHTML = Object.entries(VIEWS).map(([k, v]) => `<button data-view="${k}" class="${k === state.view ? 'on' : ''}">${v}</button>`).join('');
  const chk = (k) => `<label><input type="checkbox" data-layer="${k}" ${LAY[k].on ? 'checked' : ''}>${sw(k)}<span>${LAY[k].name}</span></label>`;
  $('layersBox').innerHTML = `<h3>Layers</h3>${Object.keys(LAY).filter(k => !LAY[k].more).map(chk).join('')}
    <h3>More</h3>${Object.keys(LAY).filter(k => LAY[k].more).map(chk).join('')}
    <h3>Background</h3>${Object.keys(bases).map(k => `<label><input type="radio" name="base" data-base="${k}" ${k === state.base ? 'checked' : ''}><span>${BASE_NAME[k]}</span></label>`).join('')}`;
  $('baseSw').innerHTML = Object.keys(bases).map(k => `<button data-base="${k}" class="${k === state.base ? 'on' : ''}">${BASE_NAME[k]}</button>`).join('');
  let lg = '';
  if (radar) lg = `<span class="sw grad"></span><span>Dark = water, bright = land</span>${sw('aoi')}<span>${LAY.aoi.name}</span>`;
  else { Object.entries(LAY).forEach(([k, o]) => { if (o.on && k !== 'val') lg += `${sw(k)}<span>${o.name}</span>`; });
    if (LAY.val && LAY.val.on) Object.values(CAT).forEach(([n, c]) => lg += `<span class="sw dot" style="background:var(${c})"></span><span>${n}</span>`); }
  $('legend').innerHTML = lg;
}
$('views').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; state.view = b.dataset.view; map.closePopup(); apply(); };
$('baseSw').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; state.base = b.dataset.base; state.view = 'flood'; apply(); };
$('layersBtn').onclick = () => { const box = $('layersBox'); box.hidden = !box.hidden; $('layersBtn').setAttribute('aria-expanded', String(!box.hidden)); };
$('layersBox').onchange = (e) => { const t = e.target; if (t.dataset.layer) LAY[t.dataset.layer].on = t.checked; if (t.dataset.base) state.base = t.dataset.base; if (state.view !== 'flood') state.view = 'flood'; apply(); };
document.querySelectorAll('.mapui').forEach(n => { L.DomEvent.disableClickPropagation(n); L.DomEvent.disableScrollPropagation(n); });
const show = (k) => { if (!LAY[k].on || state.view !== 'flood') { LAY[k].on = true; state.view = 'flood'; apply(); } };

// ---------------------------------------------------------------- check any point
const G = D.inspector, RE = 6378137;
let inspData = null;
const loadInspector = () => inspData ||= new Promise((ok, fail) => {
  const im = new Image();
  im.onload = () => { const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0); ok(x.getImageData(0, 0, c.width, c.height).data); };
  im.onerror = fail; im.src = BASE + 'layers/inspector.png';
});
function sample(data, lat, lon) {
  const mx = RE * lon * Math.PI / 180, my = RE * Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360));
  const col = Math.floor((mx - G.x0) / G.res), row = Math.floor((G.y1 - my) / G.res);
  if (col < 0 || row < 0 || col >= G.w || row >= G.h) return null;
  const a = (row * G.w + col) * 4, b = ((row + G.h) * G.w + col) * 4, db = (q) => q / 255 * G.db_range + G.db_min;
  if (!data[a] || !data[a + 1]) return null;
  return { preVV: db(data[a]), postVV: db(data[a + 1]), flags: data[a + 2], preVH: db(data[b]), postVH: db(data[b + 1]), lc: data[b + 2] };
}
function inspectHtml(s, lat, lon) {
  const where = `<span class="muted">${lat.toFixed(5)}, ${lon.toFixed(5)}</span>`;
  if (!s || !(s.flags & 16)) return `<div class="px">Outside the study area.<br>${where}</div>`;
  const dVV = s.postVV - s.preVV, dVH = s.postVH - s.preVH, f = (v) => (v > 0 ? '+' : '') + v.toFixed(1);
  const drop = dVV <= P.drop_db && dVH <= P.drop_db, dark = s.postVV <= P.post_vv_max_db && s.postVH <= P.post_vh_max_db;
  let verdict, why;
  if (s.flags & 1) { verdict = ['Likely new water', '--water', '#fff']; why = `The radar signal fell by more than ${Math.abs(P.drop_db)} dB in both channels and is as dark as water afterwards.`; }
  else if (s.flags & 2) { verdict = ['Water that was already there', '--perm', '#fff']; why = 'River, canal or reservoir on the permanent water map. Not counted as flooding.'; }
  else if (s.flags & 8) { verdict = ['Probable water, not counted', '--unc', '#231c00']; why = 'Only one of the two radar channels looks like water. It could be shallow water or a wet irrigated field. Worth a field check.'; }
  else if (s.flags & 32) { verdict = ['Weak signal, not counted', '--weak', '#06223f']; why = `Both channels fell, but by less than ${Math.abs(P.drop_db)} dB. Possibly shallow or draining water.`; }
  else { verdict = ['Not flooded', '--surface', 'var(--ink)'];
    why = !drop ? `The signal did not fall by ${Math.abs(P.drop_db)} dB in both channels.` : !dark ? 'The signal fell, but the surface is still too bright to be open water.' : `It passes the signal test but the patch is too small (under ${P.min_patch_px / 100} ha) or on a shoreline.`; }
  return `<div class="px"><span class="verdict" style="background:var(${verdict[1]});color:${verdict[2]}">${verdict[0]}</span><br>${why}
    <table class="num"><tr><th>Radar signal</th><th class="n">Before</th><th class="n">After</th><th class="n">Change</th></tr>
      <tr><td>VV channel</td><td class="n">${f(s.preVV)}</td><td class="n">${f(s.postVV)}</td><td class="n"><b>${f(dVV)} dB</b></td></tr>
      <tr><td>VH channel</td><td class="n">${f(s.preVH)}</td><td class="n">${f(s.postVH)}</td><td class="n"><b>${f(dVH)} dB</b></td></tr></table>
    <span class="muted">Land type: ${esc(D.worldcover_classes[s.lc] || 'n/a')} · ${where}</span></div>`;
}
map.on('click', (e) => {
  if (!$('layersBox').hidden) { $('layersBox').hidden = true; $('layersBtn').setAttribute('aria-expanded', 'false'); return; }
  const { lat, lng } = e.latlng, pop = L.popup({ maxWidth: 320 }).setLatLng(e.latlng).setContent('Reading…').openOn(map);
  loadInspector().then(d => pop.setContent(inspectHtml(sample(d, lat, lng), lat, lng))).catch(() => pop.setContent('Could not load the data for this point.'));
});
window.__inspect = (lat, lon) => loadInspector().then(d => sample(d, lat, lon));   // used for testing

// ---------------------------------------------------------------- sidebar
document.querySelector('.tabs').onclick = (e) => { const b = e.target.closest('button'); if (!b) return;
  document.querySelectorAll('.tabs button').forEach(x => x.classList.toggle('on', x === b)); document.querySelectorAll('.pane').forEach(x => x.classList.toggle('on', x.id === b.dataset.tab));
  // the 36 check points are only shown while the Accuracy tab is open
  if (LAY.val) LAY.val.on = b.dataset.tab === 'val'; if (b.dataset.tab === 'prio') LAY.prio.on = true;
  if (b.dataset.tab === 'val' || b.dataset.tab === 'prio') state.view = 'flood'; apply(); };

const V = D.validation_report, HAS_CHECK = D.validation.length > 0;
if (!HAS_CHECK) { delete LAY.val; document.querySelector('.tabs [data-tab="val"]').hidden = true; }
const bars = (rows, max, col) => `<div class="bars">${rows.map(([k, sub, v, txt]) => `<span>${k}${sub ? ` <small>${sub}</small>` : ''}</span><div class="track"><b style="width:${Math.max(1, 100 * v / max)}%;background:${col(sub)}"></b></div><span class="num">${txt}</span>`).join('')}</div>`;
const FIG = [
  ['New water', `${pct(S.likely_newly_flooded_area, D.run.aoi_ha)} of the study area`, S.likely_newly_flooded_area, 'ha', 0, false, 'flooded_ha'],
  ['Cropland in the water', `${pct(S.potentially_exposed_cropland, TOT.cropland_ha)} of all cropland here`, S.potentially_exposed_cropland, 'ha', 0, false, 'cropland_ha'],
  ['Drivable roads in the water', `${pct(S.potentially_exposed_drivable_roads, TOT.roads_drivable_km)} of drivable roads`, S.potentially_exposed_drivable_roads, 'km', 1, true, 'drivable_roads_km'],
  ['All mapped roads in the water', `${pct(S.potentially_exposed_all_roads, TOT.roads_all_km)}, includes field tracks and paths`, S.potentially_exposed_all_roads, 'km', 1, true, 'all_roads_km'],
];
const rdRows = D.roads_by_class.filter(r => r.exposed_km >= 0.05).map(r => [esc(r.highway.replace('_', ' ')), r.is_drivable ? '' : 'not drivable', r.exposed_km, `${r.exposed_km.toFixed(1)} km`]);
const lcRows = D.landcover.filter(r => r.flooded_ha >= 5).map(r => [esc(r.name), '', r.flooded_ha, `${fmt(r.flooded_ha)} ha`]);
$('ov').innerHTML = `<h2>What the flood reached</h2>
  <div class="figs">${FIG.map(([l, sub, v, u, d, est, key]) => `<div class="fig"><div class="v num">${fmt(v, d)}<span>${u}</span></div><div class="l">${l}${est ? '<span class="est">estimate</span>' : ''}<small>${sub}</small><small class="rng num">range ${fmt(RG.conservative[key], d)} – ${fmt(RG.upper[key], d)} ${u}</small></div></div>`).join('')}</div>
  <h2>How sure the map is</h2>
  <div class="levels">${[['flood', 'Confident', LV.confident, 'counted'], ['unc', 'Probable', LV.probable, 'not counted'], ['weak', 'Weak signal', LV.weak_signal, 'not counted']].map(([k, name, ha, tag]) => `<button class="level" data-level="${k}">${sw(k)}<b>${name}</b><span class="num">${fmt(ha)} ha</span><small>${tag}</small></button>`).join('')}</div>
  <p class="muted">Only the confident level is in the numbers above. The range runs from a stricter rule (−4 dB) to all three levels together. Click a level to show it on the map.</p>
  <div class="callout"><b>Potentially exposed</b>, not confirmed damage. Road figures are estimates: the road map is current, not from the flood date.</div>
  <h2>Roads in the water</h2>${bars(rdRows, rdRows[0][2], (sub) => sub ? 'var(--line-2)' : 'var(--road)')}
  <h2>New water by land type</h2>${bars(lcRows, lcRows[0][2], () => 'var(--water)')}
  <h2>Download</h2>
  <ul class="files">${Object.entries(D.geojson_files).map(([f, i]) => `<li><a href="${BASE}geojson/${esc(f)}" download>${esc(f)}</a><small>${i.mb} MB</small></li>`).join('')}</ul>`;

const TYPE = { road: 'Road', cropland: 'Cropland', settlement_edge: 'Settlement at the water edge', mixed: 'Unsure zone' };
$('prio').innerHTML = `<h2>Where to go first</h2>
  <p><a class="chip" href="field-sheet.html${SITE ? '?site=' + SITE.key : ''}">Printable field sheet</a></p>
  ${D.priority.map(p => `<button class="place" data-prio="${esc(p.location_id)}"><span class="rk">${p.priority_rank}</span><span><div class="t">${TYPE[p.asset_type] || esc(p.asset_type)}</div><div class="d">${esc(p.priority_reason)}</div>${window.ROUTES ? `<span class="go" role="link" tabindex="0" data-route="${esc(p.location_id)}">Route on dry roads →</span>` : ''}</span></button>`).join('')}`;

const n = (c) => D.validation.filter(v => v.category === c).length;
if (HAS_CHECK) $('val').innerHTML = `<h2>Checked against 36 reference points</h2>
  <div class="matrix"><span></span><span class="h">Our map: water</span><span class="h">Our map: dry</span>
    <span class="rh">Really water</span><div class="cell"><b style="color:var(--tp)">${n('correctly_detected_flooding')}</b><span>found</span></div><div class="cell"><b style="color:var(--fn)">${n('missed_flooding')}</b><span>missed</span></div>
    <span class="rh">Really dry</span><div class="cell"><b style="color:var(--fp)">${n('false_positives')}</b><span>false alarms</span></div><div class="cell"><b>${n('correctly_non_flooded')}</b><span>correct</span></div></div>
  <p class="muted">${n('uncertain_cases')} more points are unsure in the reference itself.</p>
  <p class="muted">Of the ${n('missed_flooding')} missed points, ${V.confidence_levels_at_points.missed_flooding.probable || 0} lies in the probable level and ${V.confidence_levels_at_points.missed_flooding.weak_signal || 0} in the weak-signal level; ${V.confidence_levels_at_points.missed_flooding.none || 0} show no radar sign of water at all. No dry reference point falls in either lower level.</p>
  <div class="scores">${[['accuracy', 'accuracy'], ['precision', 'precision'], ['recall', 'recall'], ['f1', 'F1']].map(([k, label]) => `<div class="card"><b>${V.sample_scores_on_labelled_points[k].toFixed(2)}</b><span>${label}</span></div>`).join('')}</div>
  <div class="callout">A check of 36 points, <b>not an accuracy score for the whole map</b>. Settings were chosen on 10 separate training points; nothing was adjusted to these 36.</div>
  <h2>Every point</h2><table><tr><th>Point</th><th>Reference</th><th>Our map</th></tr>
  ${D.validation.map(v => `<tr class="row" tabindex="0" data-val="${esc(v.point_id)}"><td><span class="dotc" style="background:var(${CAT[v.category][1]})"></span>${esc(v.point_id)}</td><td>${esc(v.suggested_label.replace('_', '-'))}</td><td>${esc(v.model_output.replace('_', '-'))}</td></tr>`).join('')}</table>`;

const snRows = D.sensitivity.map(r => [`${r.drop_db.toFixed(1)} dB`, r.chosen ? 'used' : '', r.flooded_ha, `${fmt(r.flooded_ha)} ha`]);
$('mth').innerHTML = `<h2>How new water is found</h2>
  <p class="muted">Radar sees smooth water as dark. A place that was bright before the breach and dark after it is probably under water.</p>
  <ol class="s">
    <li><b>Clean the images.</b> A speckle filter (Lee, ${P.lee_window}×${P.lee_window} pixels) removes radar noise.</li>
    <li><b>Find where the signal fell.</b> After minus before must be ${P.drop_db} dB or lower, meaning the signal lost at least half its power.</li>
    <li><b>Check it looks like water now.</b> After the breach: VV ≤ ${P.post_vv_max_db} dB and VH ≤ ${P.post_vh_max_db} dB.</li>
    <li><b>Both radar channels must agree.</b> Wet irrigated soil can fool one channel. If only one agrees, the place is marked "probable" and not counted.</li>
    <li><b>Remove old water.</b> Rivers, canals and the reservoir are taken out. The reservoir lost water, so its signal rose: step 2 never counts it.</li>
    <li><b>Drop tiny patches</b> under ${P.min_patch_px / 100} ha.</li>
    <li><b>Overlay.</b> Put the water on the cropland map and cut the roads at the water edge. Areas and lengths are measured in metres (${esc(D.run.crs)}).</li></ol>
  <h2>How much the result depends on step 2</h2><p class="muted">Flooded area for different thresholds.${SITE ? '' : ' −3 dB is the strictest value that still finds 4 of 5 flooded training points.'}</p>
  ${bars(snRows, Math.max(...D.sensitivity.map(r => r.flooded_ha)), (sub) => sub ? 'var(--ink)' : 'var(--line-2)')}
  <h2>Where it can be wrong</h2><ol class="s">
    <li>Water under crops or between houses stays bright on radar and is missed.</li>
    <li>A freshly irrigated smooth field can look like water.</li>
    <li>The map shows one day. Water that had already drained is not on it.</li>
    <li>The road map is current, not from the flood date.</li></ol>
  <h2>Data</h2><p class="muted">${SITE ? `Copernicus Sentinel-1A radar (${DAY.pre} and ${DAY.post}, same orbit; ${esc(SITE.radar)}), ${esc(SITE.land_cover)}, ${esc(SITE.roads)}. No reference points exist for this site. Contains modified Copernicus Sentinel data [${DAY.post.slice(-4)}].` : 'Copernicus Sentinel-1A radar (23 Apr and 5 May 2020, same orbit), EC JRC Global Surface Water, ESA WorldCover 2020, OpenStreetMap roads, Sentinel-2 reference points. Contains modified Copernicus Sentinel data [2020].'}</p>
  <h2>Settings of this run</h2><table>${Object.entries(P).map(([k, v]) => `<tr><td><code>${esc(k)}</code></td><td class="n">${v}</td></tr>`).join('')}</table>`;

// ---------------------------------------------------------------- drive there: route on dry roads from a start point
// The same search as src/access_routes.py. Tracks and service roads count double (slower); distances shown are real km.
const R = window.ROUTES, routeLayer = L.layerGroup();
let startM = null, routeFor = null;
const metres = (a, b) => { const k = Math.PI / 180, x = (b[1] - a[1]) * k * Math.cos((a[0] + b[0]) * k / 2), y = (b[0] - a[0]) * k; return 6371000 * Math.hypot(x, y); };
function search(from, dryOnly) {
  const near = R.nodes.map(() => []);
  R.edges.forEach(([a, b, len, wet, rough], i) => { if (dryOnly && wet) return; const c = len * (rough ? R.rough_cost : 1); near[a].push([b, c, i]); near[b].push([a, c, i]); });
  const cost = new Map([[from, 0]]), came = new Map(), done = new Set(), open = [[0, from]];
  while (open.length) {
    let m = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[m][0]) m = i;
    const [d, u] = open.splice(m, 1)[0]; if (done.has(u)) continue; done.add(u);
    for (const [v, c, i] of near[u]) if (d + c < (cost.get(v) ?? Infinity)) { cost.set(v, d + c); came.set(v, [u, i]); open.push([d + c, v]); }
  }
  return { cost, came };
}
const nearestNode = (ll, ok) => { let best = -1, bd = Infinity; R.nodes.forEach((n, i) => { if (!ok(i)) return; const d = metres(ll, n); if (d < bd) { bd = d; best = i; } }); return [best, bd]; };
function trace(came, from, to) {
  const line = [R.nodes[to]]; let km = 0, track = 0, wet = 0, n = to;
  while (n !== from) { const [u, i] = came.get(n), e = R.edges[i], mid = []; for (let k = 0; k < e[5].length; k += 2) mid.push([e[5][k], e[5][k + 1]]);
    line.push(...(e[0] === u ? mid.reverse() : mid), R.nodes[u]); km += e[2] / 1000; track += e[4] * e[2] / 1000; wet += e[3] * e[2] / 1000; n = u; }
  return { line, km, track, wet };
}
function showRoute(id) {
  if (!R) return; routeFor = id; routeLayer.clearLayers().addTo(map);
  const p = D.priority.find(x => x.location_id === id), place = [p.lat, p.lon];
  if (!startM) { startM = L.marker([R.start.lat, R.start.lon], { draggable: true, pane: 'pts', icon: L.divIcon({ className: '', html: '<div class="pin start">S</div>', iconSize: [26, 26], iconAnchor: [13, 13] }) }).bindTooltip('Start. Drag me to another place.').addTo(map);
    startM.on('dragend', () => routeFor && showRoute(routeFor)); }
  const s = startM.getLatLng(), from = nearestNode([s.lat, s.lng], () => true)[0], all = search(from, false), dry = search(from, true);
  const [target, off] = nearestNode(place, (i) => all.cost.has(i));
  let html;
  if (target < 0 || off > R.snap_limit_m) html = `<b>No road within ${fmt(R.snap_limit_m / 1000, 1)} km</b> of this place in the road data${target < 0 ? '' : ` (nearest is ${fmt(off)} m away)`}.`;
  else {
    const normal = trace(all.came, from, target), reached = dry.cost.has(target), [stop, gap] = reached ? [target, off] : nearestNode(place, (i) => dry.cost.has(i)), way = trace(dry.came, from, stop);
    if (normal.wet > 0.01) L.polyline(normal.line, { pane: 'vec', color: '#ffffff', weight: 3, opacity: .9, dashArray: '2 7', interactive: false }).addTo(routeLayer);
    L.polyline(way.line, { pane: 'vec', color: css('--route'), weight: 6, opacity: .95, interactive: false }).addTo(routeLayer);
    if (!reached) L.polyline([R.nodes[stop], place], { pane: 'vec', color: css('--route'), weight: 3, dashArray: '4 6', interactive: false }).addTo(routeLayer);
    const extra = way.km - normal.km;
    html = reached
      ? `<b>Dry route: ${way.km.toFixed(1)} km</b>${extra > 0.05 ? `, ${extra.toFixed(1)} km longer than the usual way (${normal.km.toFixed(1)} km, of which ${normal.wet.toFixed(1)} km is in mapped water)` : ', the usual way stays dry'}.`
      : `<b>Dry roads end ${fmt(gap)} m before this place.</b> Drive ${way.km.toFixed(1)} km on dry roads, the rest is in or beyond mapped water. Usual way: ${normal.km.toFixed(1)} km, ${normal.wet.toFixed(1)} km of it in mapped water.`;
    if (way.track > 0.05) html += ` ${way.track.toFixed(1)} km of the dry route is on field tracks.`;
    map.flyToBounds(L.latLngBounds(way.line).extend(place), { padding: [60, 60], duration: .6 });
  }
  $('routeBox').hidden = false;
  $('routeBox').innerHTML = `<button class="x" data-route-close aria-label="Close">×</button><div class="t">Driving to #${p.priority_rank}</div>${html}<small>Planning hint only. Road map is current, not from the flood date; roads in mapped water are potentially exposed, not confirmed closed; roads outside the study area are not in the data. Drag the S pin to change the start.</small>`;
}
$('routeBox').onclick = (e) => { if (e.target.closest('[data-route-close]')) { $('routeBox').hidden = true; routeLayer.clearLayers(); routeFor = null; } };

$('side').addEventListener('click', (e) => {
  const rt = e.target.closest('[data-route]');
  if (rt) { e.stopPropagation(); show('prio'); map.closePopup(); showRoute(rt.dataset.route); return; }
  const p = e.target.closest('[data-prio]'), v = e.target.closest('[data-val]');
  const lv = e.target.closest('[data-level]');
  if (lv) { LAY[lv.dataset.level].on = true; state.view = 'flood'; apply(); }
  if (p) { show('prio'); const m = prioM[p.dataset.prio]; map.flyTo(m.getLatLng(), 14, { duration: .6 }); m.openPopup(); }
  if (v) { show('val'); const m = valM[v.dataset.val]; map.flyTo(m.getLatLng(), 14, { duration: .6 }); m.openPopup(); }
});
$('side').addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.matches('tr.row, .go')) e.target.click(); });
apply();

// ---------------------------------------------------------------- open a tab or view from the address (dashboard.html#prio)
function openTab(id) { const b = document.querySelector(`.tabs [data-tab="${id}"]`); if (b) b.click(); }
const hash = location.hash.slice(1);
if (['prio', 'val', 'mth'].includes(hash)) openTab(hash);
if (hash === 'compare') { state.view = 'swipe'; apply(); }

// ---------------------------------------------------------------- short guided tour (4 steps, can be skipped)
const TOUR = [
  ['Real radar images', 'This is the satellite radar picture from 23 April 2020, before the dam broke. Bright is land, dark is water.', () => { state.view = 'pre'; apply(); }],
  ['Four days after the breach', 'The same area on 5 May 2020. The new dark zone in the upper right is flood water.', () => { state.view = 'post'; apply(); }],
  ['Blue is new water', 'Mirob marks water that was not there before. Click anywhere on the map to see why a point was, or was not, marked.', () => { state.view = 'flood'; apply(); openTab('ov'); }],
  ['Where to go first', 'Numbered pins are places ranked for field checks. The list is on the right: click one to fly there.', () => { openTab('prio'); }],
];
let tourStep = 0;
function showTour() {
  const [title, text, run] = TOUR[tourStep], last = tourStep === TOUR.length - 1;
  run();
  $('tour').hidden = false;
  $('tour').innerHTML = `<div class="step"><span class="pill">${tourStep + 1} / ${TOUR.length}</span><span class="dots">${TOUR.map((_, i) => `<i class="${i <= tourStep ? 'on' : ''}"></i>`).join('')}</span></div>
    <h3>${title}</h3><p>${text}</p><div class="row"><button class="skip" data-tour="end">${last ? '' : 'Skip'}</button><button class="next" data-tour="${last ? 'end' : 'next'}">${last ? 'Done' : 'Next'}</button></div>`;
}
function endTour() { $('tour').hidden = true; state.view = 'flood'; apply(); openTab('ov'); try { localStorage.setItem('tourDone', '1'); } catch (e) {} }
$('tour').onclick = (e) => { const a = e.target.closest('[data-tour]'); if (!a) return; if (a.dataset.tour === 'next') { tourStep += 1; showTour(); } else endTour(); };
// ---------------------------------------------------------------- one-button demo: the site shows by itself what it can do
// Every step uses the real controls of the page (views, layers, tabs, the point inspector, the route tool).
const sleepers = []; let demoOn = false, demoRaf = null, demoAt = 0;
const wait = (ms) => new Promise((ok) => sleepers.push(setTimeout(ok, ms)));
const fitAll = (d = 1.4) => map.flyToBounds(D.bounds, { padding: [10, 10], duration: d });
const wetPlace = D.priority.find(p => p.asset_type === 'cropland') || D.priority[0];   // a point that is certainly inside mapped water
function sweep(from, to, ms) {            // move the before/after divider smoothly
  return new Promise((ok) => { const t0 = performance.now(); const tick = (t) => { const k = Math.min(1, (t - t0) / ms), e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    frac = from + (to - from) * e; clipSwipe(); if (k < 1 && demoOn) demoRaf = requestAnimationFrame(tick); else ok(); }; demoRaf = requestAnimationFrame(tick); });
}
const layersOn = (keys, on) => { keys.forEach(k => { if (LAY[k]) LAY[k].on = on; }); state.view = 'flood'; apply(); };
// A pointer that glides to the control used in each step and pulses on it, so the visitor sees where to click.
const hand = document.createElement('div'); hand.id = 'demoHand'; hand.hidden = true; document.body.appendChild(hand);
hand.innerHTML = '<svg width="30" height="30" viewBox="0 0 24 24"><path d="M5 3l14 8-6.2 1.4L10.4 19z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg><i></i>';
async function pointAt(target) {          // a CSS selector, an element, or [lat, lon] on the map
  if (!demoOn) return;
  document.querySelectorAll('.demo-spot').forEach(x => x.classList.remove('demo-spot'));
  let x, y;
  if (Array.isArray(target)) { const r = $('map').getBoundingClientRect(), q = map.latLngToContainerPoint(target); x = r.left + q.x; y = r.top + q.y; }
  else { const el = typeof target === 'string' ? document.querySelector(target) : target; if (!el) return;
    el.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); await wait(250);
    const r = el.getBoundingClientRect(); x = r.left + Math.min(r.width / 2, 90); y = r.top + r.height / 2; el.classList.add('demo-spot'); }
  hand.hidden = false; hand.classList.remove('tap'); hand.style.transform = `translate(${x}px, ${y}px)`;
  await wait(850); hand.classList.add('tap'); await wait(380);
}
const DEMO = [
  ['Before', `Real Sentinel-1 radar, ${DAY.pre}. Bright is land, dark is water.`, 5200, async () => { openTab('ov'); fitAll(); await pointAt('#views [data-view="pre"]'); state.view = 'pre'; apply(); }],
  ['After', `The same area on ${DAY.post}. New dark zones are water.`, 5200, async () => { await pointAt('#views [data-view="post"]'); state.view = 'post'; apply(); }],
  ['Compare', 'This button puts the two images side by side. Drag the divider to compare them yourself.', 8000, async () => { await pointAt('#views [data-view="swipe"]'); state.view = 'swipe'; frac = 0.5; apply(); await wait(400); await pointAt('#swipe'); await sweep(0.5, 0.88, 1500); await sweep(0.88, 0.14, 2400); await sweep(0.14, 0.5, 1300); }],
  ['The flood map', `Blue is new water: ${fmt(S.likely_newly_flooded_area)} ha. Older water, such as rivers and the reservoir, is taken out.`, 6000, async () => { await pointAt('#views [data-view="flood"]'); layersOn(['unc', 'weak', 'crop'], false); fitAll(); }],
  ['How sure the map is', `Three levels. Only the confident one is counted; ${fmt(LV.probable)} ha of probable water and ${fmt(LV.weak_signal)} ha of weak signal are shown but left out. Click a level to see it.`, 7500, async () => { await pointAt('[data-level="unc"]'); layersOn(['unc'], true); map.flyTo([wetPlace.lat, wetPlace.lon], 12.5, { duration: 1.6 }); await pointAt('[data-level="weak"]'); layersOn(['weak'], true); }],
  ['Ask any point why', 'Click anywhere on the map: it shows the radar signal before and after, and why the point was or was not marked.', 7500, async () => { layersOn(['unc', 'weak'], false); await wait(500); await pointAt([wetPlace.lat, wetPlace.lon]); map.fire('click', { latlng: L.latLng(wetPlace.lat, wetPlace.lon) }); }],
  ['Roads and fields in the water', `Red lines are roads cut at the water edge: ${fmt(S.potentially_exposed_drivable_roads, 1)} km drivable. The Layers button adds cropland: ${fmt(S.potentially_exposed_cropland)} ha. Potentially exposed, not confirmed damage.`, 8000, async () => { map.closePopup(); fitAll(); await pointAt('#layersBtn'); $('layersBox').hidden = false; await wait(300); await pointAt('#layersBox [data-layer="crop"]'); layersOn(['crop'], true); await wait(2600); $('layersBox').hidden = true; }],
  ['Where to go first', `This tab lists ${D.priority.length} places ranked for a field team, each with a reason and coordinates.`, 5600, async () => { layersOn(['crop'], false); await pointAt('.tabs [data-tab="prio"]'); openTab('prio'); }],
  ['Open a place', 'Click a place in the list: the map flies there and explains why it is listed.', 6800, async () => { await pointAt('.place'); const p = D.priority[0], m = prioM[p.location_id]; map.flyTo(m.getLatLng(), 14, { duration: 1.6 }); await wait(1700); if (demoOn) m.openPopup(); }],
  window.ROUTES && ['Route on dry roads', 'This link draws a way that stays on roads outside the mapped water (green). The dotted line is the usual way.', 8500, async () => { map.closePopup(); await pointAt('[data-route]'); showRoute(D.priority[0].location_id); }],
  HAS_CHECK && ['Checked honestly', `${n('correctly_detected_flooding')} flooded points found, ${n('missed_flooding')} missed, ${n('false_positives')} false alarms on 36 reference points that were never used for tuning.`, 7000, async () => { $('routeBox').hidden = true; routeLayer.clearLayers(); routeFor = null; await pointAt('.tabs [data-tab="val"]'); openTab('val'); fitAll(); }],
  ['Three languages', 'English, Russian and Uzbek: the switch is at the top right.', 4200, async () => { await pointAt('.lang'); }],
].filter(Boolean);
function demoCard(i) {
  const [title, text, ms] = DEMO[i];
  $('tour').hidden = false; $('tour').classList.add('demo');
  $('tour').innerHTML = `<i class="bar" style="transform:scaleX(${i / DEMO.length})"></i><div class="step"><span class="pill">${i + 1} / ${DEMO.length}</span><span class="dots">${DEMO.map((_, j) => `<i class="${j <= i ? 'on' : ''}"></i>`).join('')}</span></div>
    <h3>${title}</h3><p>${text}</p><div class="row"><button class="skip" data-demo="stop">Stop</button><button class="next" data-demo="next">Next</button></div>`;
  requestAnimationFrame(() => { const b = $('tour').querySelector('.bar'); if (b) { b.style.transition = `transform ${ms}ms linear`; b.style.transform = `scaleX(${(i + 1) / DEMO.length})`; } });
}
async function demoStep(i) {
  if (!demoOn) return;
  if (i >= DEMO.length) return stopDemo(true);
  demoAt = i; sleepers.forEach(clearTimeout); sleepers.length = 0; cancelAnimationFrame(demoRaf);
  demoCard(i); DEMO[i][3]();
  sleepers.push(setTimeout(() => demoStep(i + 1), DEMO[i][2]));
}
function startDemo() {
  if (demoOn) return stopDemo(false);
  demoOn = true; document.body.classList.add('demoing'); $('demoBtn').textContent = '■ Stop'; $('layersBox').hidden = true; map.closePopup(); demoStep(0);
}
function stopDemo(finished) {
  demoOn = false; sleepers.forEach(clearTimeout); sleepers.length = 0; cancelAnimationFrame(demoRaf); map.stop(); map.closePopup();
  document.body.classList.remove('demoing'); $('demoBtn').textContent = '▶ Show me how it works';
  $('routeBox').hidden = true; routeLayer.clearLayers(); routeFor = null; $('tour').classList.remove('demo'); hand.hidden = true; $('layersBox').hidden = true;
  document.querySelectorAll('.demo-spot').forEach(x => x.classList.remove('demo-spot'));
  layersOn(['unc', 'weak', 'crop'], false); openTab('ov'); fitAll(0.9);
  if (!finished) { $('tour').hidden = true; return; }
  $('tour').hidden = false;
  $('tour').innerHTML = `<h3>That is Mirob</h3><p>Now try it yourself: click any point, open a place, or switch the language at the top.</p><div class="row"><button class="skip" data-demo="again">Play again</button><button class="next" data-demo="close">Explore</button></div>`;
}
$('demoBtn').onclick = startDemo;
$('tour').addEventListener('click', (e) => { const a = e.target.closest('[data-demo]'); if (!a) return; e.stopPropagation();
  ({ stop: () => stopDemo(false), next: () => demoStep(demoAt + 1), again: () => { $('tour').hidden = true; startDemo(); }, close: () => { $('tour').hidden = true; } })[a.dataset.demo](); });
// the visitor takes over as soon as they touch the map
['mousedown', 'touchstart', 'wheel'].forEach((ev) => $('map').addEventListener(ev, (e) => { if (demoOn && e.isTrusted) stopDemo(false); }, { passive: true }));
if (hash === 'demo') setTimeout(startDemo, 900);

let tourDone = false; try { tourDone = localStorage.getItem('tourDone') === '1'; } catch (e) {}
// the tour no longer opens by itself; the map explains itself with the legend and the tabs
