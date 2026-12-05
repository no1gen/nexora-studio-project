// Landing page: keep the numbers in sync with the analysis, and run the before/after slider.
// The numbers typed into index.html are a fallback; data.js (written by the pipeline) overrides them.

(function () {
  const D = window.FLOOD_DATA;
  if (D) {
    const S = Object.fromEntries(D.summary.map((r) => [r.metric, r.value]));
    const C = D.validation_report.categories;
    const whole = (v) => Math.round(v).toLocaleString('en-US');
    const values = {
      flood_ha: whole(S.likely_newly_flooded_area),
      flood_pct: Math.round(100 * S.likely_newly_flooded_area / D.run.aoi_ha),
      crop_ha: whole(S.potentially_exposed_cropland),
      drv_km: S.potentially_exposed_drivable_roads.toFixed(1),
      all_km: S.potentially_exposed_all_roads.toFixed(1),
      places: D.priority.length,
      tp: C.correctly_detected_flooding, fn: C.missed_flooding, fp: C.false_positives,
      tn: C.correctly_non_flooded, un: C.uncertain_cases,
    };
    document.querySelectorAll('[data-n]').forEach((el) => {
      if (values[el.dataset.n] !== undefined) el.textContent = values[el.dataset.n];
    });
  }

  // Before / after slider: the range input covers the picture, its value moves the split line.
  const cmp = document.getElementById('cmp');
  const range = cmp.querySelector('input[type=range]');
  range.addEventListener('input', () => cmp.style.setProperty('--x', range.value + '%'));

  // Optional blue water layer on the "after" side.
  const water = cmp.querySelector('.water');
  document.getElementById('showWater').addEventListener('change', (e) => { water.hidden = !e.target.checked; });
})();
