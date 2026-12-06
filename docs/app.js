const BRAND = { name: 'Mirob', team: 'Nexora Studio' };   // change here to rename

const D = window.FLOOD_DATA, P = D.run.parameters, TOT = D.run.totals_in_aoi;
const S = Object.fromEntries(D.summary.map(r => [r.metric, r.value]));
const $ = (id) => document.getElementById(id);
const fmt = (v, d = 0) => Number(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const pct = (a, b) => (100 * a / b).toFixed(1) + '%';

$('brandName').textContent = BRAND.name;
document.title = 'Flood Impact Analysis - Nexora Studio - Uzspace Hackathon 2026';

// ---------------------------------------------------------------- map
const map = L.map('map', { preferCanvas: true, zoomControl: false }).fitBounds(D.bounds, { padding: [10, 10] });
L.control.zoom({ position: 'bottomright' }).addTo(map);
L.control.scale({ imperial: false, position: 'bottomright' }).addTo(map);
['base', 'sar', 'mask', 'vec', 'pts'].forEach((p, i) => { map.createPane(p).style.zIndex = 200 + i * 50; });
const bases = {
  Satellite: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { pane: 'base', maxZoom: 18, attribution: 'Esri World Imagery' }),
  Streets: L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { pane: 'base', maxZoom: 19, attribution: '&copy; OpenStreetMap contributors' }),
};
const img = (file, opacity, pane = 'mask') => L.imageOverlay('layers/' + file, D.bounds, { pane, opacity, interactive: false });
const sar = { pre: img('sar_pre_vv.webp', 1, 'sar'), post: img('sar_post_vv.webp', 1, 'sar') };
const CAT = { correctly_detected_flooding: ['Water, found', '--tp'], false_positives: ['Dry, marked as water', '--fp'], missed_flooding: ['Water, missed', '--fn'], correctly_non_flooded: ['Dry, marked dry', '--tn'], uncertain_cases: ['Reference unsure', '--un'] };
const prioM = {}, valM = {};
// Roads cut at the water edge. Drivable classes are solid, tracks and paths are dashed.
const roadLayer = (drivable) => L.geoJSON(D.exposed_roads, { pane: 'vec', bubblingMouseEvents: false,
  filter: (f) => !!f.properties.is_drivable === drivable,
  style: { color: css('--road'), weight: drivable ? 4 : 2, opacity: 1, dashArray: drivable ? null : '3 5' },
  onEachFeature: (f, l) => l.bindPopup(`<b>${esc(f.properties.highway)} road</b> ${esc(f.properties.ref || f.properties.name || '')}<br>${f.properties.exposed_km.toFixed(2)} km inside the water<br><span class="muted">${drivable ? 'Drivable' : 'Not a drivable class'} · estimate, road map is current, not 2020</span>`) });
const LAY = {
  flood: { name: 'New water', sw: '--water', on: true, layer: img('flood.png', 0.75) },
  crop: { name: 'Cropland in the water', sw: '--crop', on: false, layer: img('cropland_exposed.png', 0.9) },
  roadsDrv: { name: 'Drivable roads in the water', sw: '--road', cls: 'line', on: true, layer: roadLayer(true) },
  roadsOther: { name: 'Other roads in the water (tracks, paths)', sw: '', cls: 'dash', on: true, layer: roadLayer(false) },
  prio: { name: 'Places to check first', sw: '--brand', cls: 'dot', on: true, layer: L.layerGroup(D.priority.map(p => (prioM[p.location_id] = L.marker([p.lat, p.lon], { pane: 'pts', icon: L.divIcon({ className: '', html: `<div class="pin">${p.priority_rank}</div>`, iconSize: [26, 26], iconAnchor: [13, 13] }) })
      .bindPopup(`<b>#${p.priority_rank} · ${esc(p.asset_type.replace('_', ' '))}</b><br>${esc(p.priority_reason)}<br><span class="muted">Confidence: ${esc(p.confidence)} · ${esc(p.location_id)} · ${p.lat.toFixed(5)}, ${p.lon.toFixed(5)}</span><br><a href="https://www.google.com/maps?q=${p.lat.toFixed(5)},${p.lon.toFixed(5)}" target="_blank" rel="noopener">Open in a phone map ↗</a>`)))) },
  perm: { name: 'Water that was already there', sw: '--perm', on: true, layer: img('permanent_water.png', 0.9) },
  aoi: { name: 'Study area', sw: '', cls: 'aoi', on: true, layer: L.geoJSON(D.aoi, { pane: 'vec', interactive: false, style: { color: '#ffffff', weight: 2.2, fill: false, dashArray: '7 6' } }) },
  val: { name: '36 check points', sw: '--tp', cls: 'dot', on: false, more: true, layer: L.layerGroup(D.validation.map(v => (valM[v.point_id] = L.circleMarker([v.lat, v.lon], { pane: 'pts', bubblingMouseEvents: false, radius: 8, color: '#fff', weight: 2, fillColor: css(CAT[v.category][1]), fillOpacity: 1 })
      .bindPopup(`<b>${esc(v.point_id)}</b> · ${CAT[v.category][0]}<br>Reference: <b>${esc(v.suggested_label.replace('_', '-'))}</b> · Our map: <b>${esc(v.model_output.replace('_', '-'))}</b><br><span class="muted">Signal change VV ${v.d_vv_db} dB · VH ${v.d_vh_db} dB</span>`)))) },
  unc: { name: 'Unsure zones (not counted)', sw: '--unc', on: false, more: true, layer: img('uncertain.png', 0.9) },
  roadsAll: { name: 'Main road network', sw: '--ink-2', cls: 'line', on: false, more: true, layer: L.geoJSON(D.all_roads, { pane: 'vec', interactive: false, style: { color: '#ffffff', weight: 1.5, opacity: .85 } }) },
};
const VIEWS = { flood: 'Flood map', pre: 'Before', post: 'After', swipe: 'Compare' };
const state = { view: 'flood', base: 'Satellite' };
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
  $('layersBox').innerHTML = `<h3>On the flood map</h3>${Object.keys(LAY).filter(k => !LAY[k].more).map(chk).join('')}
    <h3>More</h3>${Object.keys(LAY).filter(k => LAY[k].more).map(chk).join('')}
    <h3>Background</h3>${Object.keys(bases).map(k => `<label><input type="radio" name="base" data-base="${k}" ${k === state.base ? 'checked' : ''}><span>${k === 'Satellite' ? 'Satellite photo' : 'Street map'}</span></label>`).join('')}`;
  let lg = '';
  if (radar) lg = `<span class="sw grad"></span><span>Radar: dark = smooth water, bright = rough land</span>${sw('aoi')}<span>${LAY.aoi.name}</span>`;
  else { Object.entries(LAY).forEach(([k, o]) => { if (o.on && k !== 'val') lg += `${sw(k)}<span>${o.name}</span>`; });
    if (LAY.val.on) Object.values(CAT).forEach(([n, c]) => lg += `<span class="sw dot" style="background:var(${c})"></span><span>${n}</span>`); }
  $('legend').innerHTML = lg;
}
$('views').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; state.view = b.dataset.view; map.closePopup(); apply(); };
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
  im.onerror = fail; im.src = 'layers/inspector.png';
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
  else if (s.flags & 8) { verdict = ['Unsure, not counted', '--unc', '#231c00']; why = 'Only one of the two radar channels looks like water. It could be a wet irrigated field.'; }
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
  LAY.val.on = b.dataset.tab === 'val'; if (b.dataset.tab === 'prio') LAY.prio.on = true;
  if (b.dataset.tab === 'val' || b.dataset.tab === 'prio') state.view = 'flood'; apply(); };

const V = D.validation_report;
const bars = (rows, max, col) => `<div class="bars">${rows.map(([k, sub, v, txt]) => `<span>${k}${sub ? ` <small>${sub}</small>` : ''}</span><div class="track"><b style="width:${Math.max(1, 100 * v / max)}%;background:${col(sub)}"></b></div><span class="num">${txt}</span>`).join('')}</div>`;
const FIG = [
  ['New water', `${pct(S.likely_newly_flooded_area, D.run.aoi_ha)} of the study area`, S.likely_newly_flooded_area, 'ha', 0, false],
  ['Cropland in the water', `${pct(S.potentially_exposed_cropland, TOT.cropland_ha)} of all cropland here`, S.potentially_exposed_cropland, 'ha', 0, false],
  ['Drivable roads in the water', `${pct(S.potentially_exposed_drivable_roads, TOT.roads_drivable_km)} of drivable roads`, S.potentially_exposed_drivable_roads, 'km', 1, true],
  ['All mapped roads in the water', `${pct(S.potentially_exposed_all_roads, TOT.roads_all_km)}, includes field tracks and paths`, S.potentially_exposed_all_roads, 'km', 1, true],
];
const rdRows = D.roads_by_class.filter(r => r.exposed_km >= 0.05).map(r => [esc(r.highway.replace('_', ' ')), r.is_drivable ? '' : 'not drivable', r.exposed_km, `${r.exposed_km.toFixed(1)} km`]);
const lcRows = D.landcover.filter(r => r.flooded_ha >= 5).map(r => [esc(r.name), '', r.flooded_ha, `${fmt(r.flooded_ha)} ha`]);
$('ov').innerHTML = `<h2>What the flood reached</h2><p class="muted">Inside the study area, four days after the breach.</p>
  <div class="figs">${FIG.map(([l, sub, v, u, d, est]) => `<div class="fig"><div class="v num">${fmt(v, d)}<span>${u}</span></div><div class="l">${l}${est ? '<span class="est">estimate</span>' : ''}<small>${sub}</small></div></div>`).join('')}</div>
  <div class="callout">These are areas and roads <b>potentially exposed</b> to water. A satellite cannot confirm damage, a closed road, or people in danger. Road figures are estimates because the road map is from today, not May 2020.</div>
  <h2>Sample check on 36 reference points</h2><p class="muted">How our map answered at points with a known answer.</p>
  <div class="cards">${[['correctly_detected_flooding', 'water found', '--tp'], ['missed_flooding', 'water missed', '--fn'], ['false_positives', 'false alarms', '--fp'], ['correctly_non_flooded', 'dry, correct', '--ink'], ['uncertain_cases', 'reference unsure', '--ink-2']]
    .map(([k, label, col]) => `<div class="card"><b style="color:var(${col})">${V.categories[k]}</b><span>${label}</span></div>`).join('')}</div>
  <p class="muted" style="margin-top:8px">A check of these 36 points only, not an accuracy score for the whole map. See the Accuracy tab.</p>
  <h2>Roads in the water, by road type</h2>${bars(rdRows, rdRows[0][2], (sub) => sub ? 'var(--line-2)' : 'var(--road)')}
  <h2>New water, by land type</h2>${bars(lcRows, lcRows[0][2], () => 'var(--water)')}
  <h2>Download the layers</h2><p class="muted">GeoJSON in EPSG:4326 for web maps and GIS. All measurements were made in EPSG:32642.</p>
  <ul class="files">${Object.entries(D.geojson_files).map(([f, i]) => `<li><a href="geojson/${esc(f)}" download>${esc(f)}</a><small>${fmt(i.features)} features · ${i.mb} MB</small></li>`).join('')}</ul>`;

const TYPE = { road: 'Road', cropland: 'Cropland', settlement_edge: 'Settlement at the water edge', mixed: 'Unsure zone' };
$('prio').innerHTML = `<h2>Where to go first</h2><p class="muted">${D.priority.length} places ranked for field checks. Click one to see it on the map.</p>
  <p><a class="chip" href="field-sheet.html">Printable field sheet with coordinates</a></p>
  ${D.priority.map(p => `<button class="place" data-prio="${esc(p.location_id)}"><span class="rk">${p.priority_rank}</span><span><div class="t">${TYPE[p.asset_type] || esc(p.asset_type)}</div><div class="d">${esc(p.priority_reason)}</div><div class="d">Confidence: ${esc(p.confidence)}</div></span></button>`).join('')}`;

const n = (c) => D.validation.filter(v => v.category === c).length;
$('val').innerHTML = `<h2>How well does the map match reality?</h2>
  <p class="muted">The organisers gave 36 points where a second satellite (Sentinel-2, optical) shows whether there was water. We compared them with our map.</p>
  <div class="matrix"><span></span><span class="h">Our map: water</span><span class="h">Our map: dry</span>
    <span class="rh">Really water</span><div class="cell"><b style="color:var(--tp)">${n('correctly_detected_flooding')}</b><span>found</span></div><div class="cell"><b style="color:var(--fn)">${n('missed_flooding')}</b><span>missed</span></div>
    <span class="rh">Really dry</span><div class="cell"><b style="color:var(--fp)">${n('false_positives')}</b><span>false alarms</span></div><div class="cell"><b>${n('correctly_non_flooded')}</b><span>correct</span></div></div>
  <p>${n('uncertain_cases')} more points are marked "uncertain" in the reference itself, so they are reported separately. Total: ${D.validation.length}.</p>
  <p><b>No false alarms and ${n('missed_flooding')} misses:</b> the map is cautious. It is more likely to under-report water than to over-report it.</p>
  <h2>Scores on the 28 labelled points</h2>
  <div class="scores">${[['accuracy', 'accuracy'], ['precision', 'precision'], ['recall', 'recall'], ['f1', 'F1']].map(([k, label]) => `<div class="card"><b>${V.sample_scores_on_labelled_points[k].toFixed(2)}</b><span>${label}</span></div>`).join('')}</div>
  <p class="muted">Precision: of the points we called water, how many were. Recall: of the real water points, how many we found. Sample only.</p>
  <div class="callout">This is a check of 36 points, not an accuracy score for the whole map. The detection settings were chosen on 10 separate training points; nothing was adjusted to these 36. The reference image is from 4 May and the radar from 5 May, so some water may have drained in between.</div>
  <h2>Every point</h2><table><tr><th>Point</th><th>Reference</th><th>Our map</th></tr>
  ${D.validation.map(v => `<tr class="row" tabindex="0" data-val="${esc(v.point_id)}"><td><span class="dotc" style="background:var(${CAT[v.category][1]})"></span>${esc(v.point_id)}</td><td>${esc(v.suggested_label.replace('_', '-'))}</td><td>${esc(v.model_output.replace('_', '-'))}</td></tr>`).join('')}</table>`;

const snRows = D.sensitivity.map(r => [`${r.drop_db.toFixed(1)} dB`, r.chosen ? 'used' : '', r.flooded_ha, `${fmt(r.flooded_ha)} ha`]);
$('mth').innerHTML = `<h2>How new water is found</h2>
  <p class="muted">Radar sees smooth water as dark. A place that was bright before the breach and dark after it is probably under water.</p>
  <ol class="s">
    <li><b>Clean the images.</b> A speckle filter (Lee, ${P.lee_window}×${P.lee_window} pixels) removes radar noise.</li>
    <li><b>Find where the signal fell.</b> After minus before must be ${P.drop_db} dB or lower, meaning the signal lost at least half its power.</li>
    <li><b>Check it looks like water now.</b> After the breach: VV ≤ ${P.post_vv_max_db} dB and VH ≤ ${P.post_vh_max_db} dB.</li>
    <li><b>Both radar channels must agree.</b> Wet irrigated soil can fool one channel. If only one agrees, the place is marked "unsure" and not counted.</li>
    <li><b>Remove old water.</b> Rivers, canals and the reservoir are taken out. The reservoir lost water, so its signal rose: step 2 never counts it.</li>
    <li><b>Drop tiny patches</b> under ${P.min_patch_px / 100} ha.</li>
    <li><b>Overlay.</b> Put the water on the cropland map and cut the roads at the water edge. Areas and lengths are measured in metres (${esc(D.run.crs)}).</li></ol>
  <h2>How much the result depends on step 2</h2><p class="muted">Flooded area for different thresholds. −3 dB is the strictest value that still finds 4 of 5 flooded training points.</p>
  ${bars(snRows, Math.max(...D.sensitivity.map(r => r.flooded_ha)), (sub) => sub ? 'var(--ink)' : 'var(--line-2)')}
  <h2>Where it can be wrong</h2><ol class="s">
    <li>Water under crops or between houses stays bright on radar and is missed.</li>
    <li>A freshly irrigated smooth field can look like water.</li>
    <li>The image is from day 4. Water that had already drained is not on the map.</li>
    <li>The road map is current, not from 2020.</li></ol>
  <h2>Data</h2><p class="muted">Copernicus Sentinel-1A radar (23 Apr and 5 May 2020, same orbit), EC JRC Global Surface Water, ESA WorldCover 2020, OpenStreetMap roads, Sentinel-2 reference points. Contains modified Copernicus Sentinel data [2020].</p>
  <h2>Settings of this run</h2><table>${Object.entries(P).map(([k, v]) => `<tr><td><code>${esc(k)}</code></td><td class="n">${v}</td></tr>`).join('')}</table>`;

$('side').addEventListener('click', (e) => {
  const p = e.target.closest('[data-prio]'), v = e.target.closest('[data-val]');
  if (p) { show('prio'); const m = prioM[p.dataset.prio]; map.flyTo(m.getLatLng(), 14, { duration: .6 }); m.openPopup(); }
  if (v) { show('val'); const m = valM[v.dataset.val]; map.flyTo(m.getLatLng(), 14, { duration: .6 }); m.openPopup(); }
});
$('side').addEventListener('keydown', (e) => { if (e.key === 'Enter' && e.target.matches('tr.row')) e.target.click(); });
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
let tourDone = false; try { tourDone = localStorage.getItem('tourDone') === '1'; } catch (e) {}
if (!tourDone && !hash && matchMedia('(min-width: 981px)').matches) showTour();
