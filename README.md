# Mirob: Sardoba Flood Impact Analysis

Uzspace Hackathon 2026, **Challenge 1: Flood Impact Analysis - Flood Extent and Exposed Assets**

- **Team:** Nexora Studio
- **Event:** Sardoba Dam breach, Syrdarya Region, Uzbekistan, 1 May 2020
- **Live site (no install needed):** https://no1gen.github.io/nexora-studio-project/
- **Flood map directly:** https://no1gen.github.io/nexora-studio-project/dashboard.html

### Team

| Member | Role | Responsible for |
|---|---|---|
| Mahmud Nasriddinov | `Team Lead` | `coordination` `planning` `submission` |
| Muhammadali Abdurahmanov | `Lead Developer` | `backend` `pipeline code` `SAR change detection` `web map` |
| Nizom Abdurahimov | `Assistant Developer` | `exposure of roads and cropland` `outputs` |
| Bahodir Toshtemirov | `Co-presenter` | `demo` `Q&A` `validation` |
| Hayrullo Nurahmadov | `Presenter` | `MVP video` `presentation` `Q&A` |

## New in version 2

| Addition | What it gives | Where |
|---|---|---|
| **Confidence levels and ranges** | Every number now has a range. The flood map is unchanged (8,954.9 ha, confident level). Two lower levels are shown but never counted: *probable* (only one radar channel passes, 896.7 ha) and *weak signal* (both channels fell by 2 to 3 dB, 1,825.5 ha). Range of new water: 6,363.5 ha (stricter -4 dB rule) to 11,677.1 ha (all three levels). | `outputs/confidence_ranges.csv`, `outputs/flood_confidence.tif`, Overview tab |
| **Route on dry roads** | For each priority place: the usual way from the largest town, and the way that uses only road pieces outside the mapped water, with the extra kilometres. The start pin can be dragged. | `src/access_routes.py`, `outputs/priority_access.csv`, Priorities tab |
| **Three languages** | English, Russian, Uzbek, switch in the top bar. | `src/i18n_words.py`, `docs/i18n*.js` |
| **Second site** | The same code run on another flood, built from open data only: monsoon floods in Sindh, Pakistan, August 2022 (30 km x 30 km west of the Indus). Result: 35,087 ha of new water (39% of the area, range 29,744 to 41,582 ha), 30,953 ha of cropland, 236 km of drivable roads. **Not validated**: there are no reference points for this site. | `src/second_site.py`, `src/run_site.py`, `outputs/site2_sindh/`, switch above the tabs |

Rules we kept while adding these:

- **No parameter was changed.** The confidence levels reuse settings that already existed before the 36-point check was read: the single-channel "unsure" zones and the -2 dB and -4 dB ends of the sensitivity sweep. They change how the result is reported, not the method.
- Of the 5 missed validation points, 1 lies in the probable level, 1 in the weak-signal level and 3 show no radar sign of water. No dry reference point falls in a lower level. This is reported for information; it is not a second score.
- **Routes are a planning hint.** The road map is current OpenStreetMap, not May 2020. A road inside mapped water is potentially exposed, not confirmed closed. Roads outside the pilot area are not in the data pack, so a real detour may exist that the graph cannot see. Field tracks and service roads are allowed and count double in the search (assumed half speed); 5 of the 13 places have no connected road within 1.5 km in the data.
- **The second site is a transfer test, not a result.** Its radar images are calibrated to sigma0 by our script (the Sardoba pack is terrain-corrected gamma0), so the two "dark after" limits are recomputed for that scene with the same Otsu rule. Everything else is identical.
- To rebuild the second site: `python src/second_site.py` (downloads about 125 MB of open data), then `python src/run_site.py`.
- The Russian and Uzbek texts were machine-drafted and should be read by a native speaker before official use.

## What this project does

*Mirob* is the Central Asian name for the person who distributes irrigation water and knows where it goes. This tool does the same job after a flood: it shows where the water went.

It maps likely new flooding after the Sardoba Dam breach from two Copernicus Sentinel-1A radar images (23 April 2020 before, 5 May 2020 after), separates it from permanent water, and estimates how much cropland and road length lies inside the flood footprint. It also ranks locations to inspect first and checks the map against 36 reference points.

An asset inside the mapped footprint is **potentially exposed**. This does not establish confirmed damage, road closure, or the presence of people.

## Results (inside `01_aoi/pilot_boundary.gpkg`, EPSG:32642)

| Metric | Value | Note |
|---|---|---|
| Likely newly flooded area | **8,954.9 ha** | permanent water and reservoir drawdown excluded |
| Potentially exposed cropland | **4,554.8 ha** | ESA WorldCover 2020 class 40 (matches the event year) |
| Potentially exposed drivable roads | **28.22 km** | indicative: OSM geometry postdates May 2020 |
| Potentially exposed roads, all classes | **71.14 km** | indicative; 39.1 km of this is rural `track` |

Road breakdown by OSM `highway` class: [`outputs/exposed_roads_by_class.csv`](outputs/exposed_roads_by_class.csv).

### Sample check on the 36 validation points

| Diagnostic category | Reference | Map output | Count | Examples and notes |
|---|---|---|---|---|
| Correctly detected flooding | Flooded | Flooded | 9 | VAL-01, VAL-11, VAL-12: VV backscatter dropped by about 10 dB or more |
| False positives | Non-flooded | Flooded | 0 | none in this sample |
| Missed flooding | Flooded | Non-flooded | 5 | VAL-04, VAL-06, VAL-07: no radar drop at all (water gone by 5 May, or hidden by vegetation); VAL-10 and VAL-13: only one polarisation dropped by 3 dB |
| Correctly non-flooded | Non-flooded | Non-flooded | 14 | VAL-20: VV dropped 5.1 dB but VH did not, the two-polarisation rule kept it out |
| Uncertain cases | uncertain | Any | 8 | all 8 mapped as non-flooded |
| **Total** | | | **36** | |

Per-point results with a one-line reason for each point: [`outputs/validation_results.csv`](outputs/validation_results.csv). Full report: [`outputs/validation.json`](outputs/validation.json).

On the 28 labelled points (uncertain ones left out) the sample scores are accuracy 0.82, precision 1.00, recall 0.64, F1 0.78. They are reported for completeness and describe this sample only.

These counts describe the checked sample only. They are not an area-wide accuracy estimate. The pattern (0 false positives, 5 misses) says the map is conservative: it is more likely to under-report flooding than to over-report it.

## Method

Loading and checking the data is in [`src/load_data.py`](src/load_data.py); detection, exposure, the sample check and the priority list are in [`src/flood_pipeline.py`](src/flood_pipeline.py). Every parameter is a named constant at the top of that file.

1. **Speckle filter.** Lee filter, 5x5 window, applied in linear power to pre and post VV and VH.
2. **Directional change.** `difference = post - pre` in dB. A pixel is a candidate only if backscatter **decreased** by at least 3 dB (power at least halved). An undirected absolute difference is not used, so the reservoir drawdown, which *raises* backscatter on drained margins, cannot be counted as flooding.
3. **Water-like after the event.** Post-event VV <= -12.0 dB and VH <= -18.7 dB. These are the Otsu thresholds of the post-event image over land (-12.02 and -18.72 dB). The pipeline recomputes and prints them on each run.
4. **Both polarisations must agree.** VV and VH must each pass steps 2 and 3. Wet irrigated soil often darkens one polarisation only. Patches where only one passes are exported as "uncertain zones" and are not counted in any total (2 of them are in the priority list).
5. **Permanent water.** `03_water/permanent_water_mask.tif == 1` is excluded (default rule of the challenge), grown by 2 pixels (20 m) to keep mixed shoreline pixels out.
6. **Clean-up.** 3x3 morphological opening, flood patches under 0.5 ha (50 pixels) removed, holes under 0.5 ha filled.
7. **Exposure.** Flood mask x `cropland_mask_2020.tif`. Road lines from `osm_roads.gpkg` are clipped to the flood polygons and only the clipped length is counted. Drivable total uses `is_drivable == True`.
8. **CRS.** All areas and lengths are computed in EPSG:32642 on the native 10 m grid. Only the priority-location coordinates and the web map layers are converted to EPSG:4326 / 3857, for display.

### How the parameters were chosen

Only the 10 development points (`dev_examples.gpkg`) were used. The 36 validation points were not used to tune anything, and no parameter was changed after the sample check was run.

First, six ways of thresholding were scored on the development points ([`outputs/dev_option_scores.csv`](outputs/dev_option_scores.csv)):

| Option | DEV flooded found | DEV non-flooded correct | Flooded area (ha) |
|---|---|---|---|
| Otsu on VV change only (-1.58 dB) | 4/5 | 4/4 | 15,816 |
| Otsu on VH change only (-0.87 dB) | 4/5 | 4/4 | 16,626 |
| Manual -3 dB, VV only | 4/5 | 4/4 | 12,773 |
| Manual -3 dB, VH only | 4/5 | 4/4 | 10,204 |
| Manual -3 dB, VV and VH | 4/5 | 4/4 | 9,088 |
| **Manual -3 dB, VV and VH, dark after (used)** | **4/5** | **4/4** | **8,955** |

All six score the same: ten points are too few to separate them, while the area ranges from about 9,000 to 16,600 ha. The choice therefore rests on the brief, not on the points: it warns that wet irrigated fields darken the signal, so both polarisations are required, and among equal scores the most cautious option is taken.

Then the drop threshold itself was varied for the chosen rule:

| Drop threshold | Flooded area (ha) | DEV flooded detected | DEV non-flooded correct |
|---|---|---|---|
| -2.0 dB | 11,020 | 4/5 | 4/4 |
| -2.5 dB | 10,062 | 4/5 | 4/4 |
| **-3.0 dB (used)** | **8,955** | **4/5** | **4/4** |
| -3.5 dB | 7,710 | 3/5 | 4/4 |
| -4.0 dB | 6,364 | 2/5 | 4/4 |

-3 dB is the strictest threshold that still detects 4 of the 5 flooded development points, and it has a physical meaning (half the power). DEV-02 is missed at every threshold: its backscatter did not drop. The table also shows the honest uncertainty of the headline number: between -2 and -4 dB the area moves from about 6,400 to 11,000 ha. File: [`outputs/sensitivity_drop_threshold.csv`](outputs/sensitivity_drop_threshold.csv).

### Priority inspection locations

13 ranked locations in [`outputs/priority_locations.csv`](outputs/priority_locations.csv) and `.geojson`. Four kinds of candidates are generated and ranked by `type weight x relative size`:

- major road corridors (trunk, primary, secondary, tertiary) with the longest stretch inside the footprint;
- the largest contiguous flooded cropland blocks;
- settlement edges: built-up area (WorldCover class 50) inside or within 100 m of the flood;
- uncertain zones where only one polarisation indicates water.

## Limitations

- **Timing.** The post image is from 5 May, four days after the breach. It is not the peak extent everywhere.
- **Validation independence.** The detection uses Sentinel-1 only. No Sentinel-2 imagery is used, so the Sentinel-2 based reference labels are independent. The reference image is from 4 May and the radar from 5 May: water may have spread or receded in that day.
- **Missed flooding.** Water under crops or between buildings stays bright on radar (double bounce) and is missed. Settlement exposure is therefore under-estimated.
- **False detections.** Freshly irrigated smooth fields can pass both tests. The two-polarisation rule reduces this but cannot remove it.
- **Roads.** OSM geometry is current, not May 2020. Road totals are indicative.
- **Cropland.** WorldCover 2020 is an annual map; it does not say which fields carried a crop on 5 May.
- **No terrain filter.** The area is flat, so no DEM or HAND filtering was applied.

## Repository layout

```
download_data.py        downloads and unzips the organisers' data pack into data/
run_all.py              one command: reproduces every result from the data pack
src/load_data.py        loads every layer, prints CRS / resolution / extent / counts, clips to the boundary
src/flood_pipeline.py   detection, the four numbers, sample check, priority list -> outputs/
src/build_web.py        layers, pictures and data for the website -> docs/
docs/index.html         landing page: what the project is, before/after slider, results
docs/dashboard.html     the flood map (with app.js, style.css, base.css, data.js)
outputs/                deliverables
requirements.txt        tested dependency list (pinned versions)
```

### Deliverables in `outputs/`

Required by the brief: `summary_metrics.csv`, `exposed_roads_by_class.csv`, `validation_results.csv`, `priority_locations.csv`, `priority_locations.geojson`, `new_flood_extent.gpkg`, `exposed_roads.gpkg`, `exposed_cropland.gpkg`, `exposed_cropland.tif` (analysis layers in EPSG:32642).

Extra: `results.json` (the four numbers, their definitions, parameters, cross-checks), `validation.json`, `dev_option_scores.csv`, `sensitivity_drop_threshold.csv`, `dev_check.csv`, `flood_by_landcover.csv`, `new_flood_extent.tif`, `run_info.json`, `quicklook_before_20200423.png`, `quicklook_after_20200505.png`, and `geojson/` (flood, flooded cropland, exposed roads, pilot boundary in EPSG:4326 for web maps and GIS).

## How to run

**To only look at the result, open the live site.** Nothing to install: https://no1gen.github.io/nexora-studio-project/

To reproduce everything from the raw data you need Python 3.11 or newer (tested with 3.12 on macOS) and about 500 MB of disk. The whole run takes a couple of minutes on an ordinary laptop.

```bash
git clone --depth 1 https://github.com/no1gen/nexora-studio-project.git
cd nexora-studio-project
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**1. Get the data pack (it is not in this repository, as the brief requires).**

```bash
python download_data.py
```

This downloads `uzspace_ch1_sardoba_flood_pack.zip` (about 88 MB) from the Challenge 1 Google Drive folder and unzips it into `data/`. If the download fails, get the zip by hand from that folder (also on hackathon.uzspace.uz) and unzip it so that this path exists:

```
data/uzspace_ch1_sardoba_flood_pack/01_aoi/pilot_boundary.gpkg
```

**2. Run the analysis.**

```bash
python run_all.py
```

It loads and checks every layer, builds the flood mask, computes the four numbers, runs the sample check, and rebuilds the website data. Results appear in `outputs/`. The numbers come out identical on every run; the `.gpkg` files only get a new internal timestamp. A data pack in another place can be given with `python run_all.py --pack /path/to/pack`.

**3. View the website locally.**

```bash
python -m http.server 8000 --directory docs
```

Open http://localhost:8000.

## The website

Static files in `docs/`, no server code, published with GitHub Pages.

**Landing page** (`index.html`): what the project is, a slider between the real radar images of 23 April and 5 May, the four results, the method in three steps, the 36-point check, and a link to the flood map.

**Flood map** (`dashboard.html`):

- **Map views:** Flood map, Before, After, Compare (drag a handle between the two radar images).
- **Check any point:** click the map to read the radar signal before and after, the change in dB, the verdict for that point and the reason in plain words.
- **Overview:** the four required numbers with their share of the area or network, the sample-check counts, roads by OSM class, new water by land type, GeoJSON downloads.
- **Priorities:** ranked places to inspect; click one to fly there.
- **Accuracy:** the 36 validation points in a matrix and a per-point list.
- **How it works:** the rule step by step, sensitivity to the threshold, limits, data, run settings.
- **Layers:** result layers, the 36 check points, unsure zones, background map.
- A four-step guided tour is shown on first visit and can be skipped.

The pictures on the landing page are the same Sentinel-1 data, noise-filtered and resampled for display. All measurements use the original 10 m grid.

## Data sources

| Data | Source | Licence |
|---|---|---|
| Sentinel-1A IW GRD RTC, rel. orbit 151, 2020-04-23 and 2020-05-05 | Copernicus, via the challenge data pack | Copernicus open data policy |
| Permanent water mask | EC JRC Global Surface Water + ESA WorldCover 2020 | open, attribution |
| Cropland, built-up | ESA WorldCover 2020 v100 | CC BY 4.0 |
| Roads | OpenStreetMap contributors | ODbL |
| Reference points | Copernicus Sentinel-2 L2A, 2020-04-19 and 2020-05-04 | Copernicus open data policy |

Contains modified Copernicus Sentinel data [2020].

## Use of AI tools

Significant AI-assisted components, disclosed as the rules require:

- **Code.** The Python scripts (`download_data.py`, `run_all.py`, `src/*.py`) and the website (`docs/*.html`, `*.css`, `*.js`) were written with an AI coding assistant (Claude Code) under the team's direction.
- **Logo.** The Mirob logo mark was generated with an AI image model (Higgsfield, Recraft V4.1). The untouched output is kept as `docs/brand/mirob-mark.original.svg`.
- **Video opening.** The first 74 seconds of the MVP video (aerial views, clouds, title cards, music) were generated with an AI video tool (Higgsfield) from our own screenshots, radar pictures and numbers. The aerial footage is illustrative, not real footage of the event. The closing frame of the video says so.
- **Video narration.** The voice in the MVP video is an AI voice (ElevenLabs) reading a script written for the team; the slides and the video were assembled with the same AI coding assistant. Everything shown on screen is the real prototype and real Sentinel-1 imagery.
- **Text.** The first draft of this README was AI-assisted and then edited by the team.
- **Not AI-generated:** the satellite data, reference layers and validation labels (all from the organisers' data pack), every satellite picture and map on the website, and every number in `outputs/`, which is computed by the pipeline from that data and can be reproduced with the commands above. No AI upscaling or image generation was applied to any satellite image.

What the team did: chose the challenge and the change-detection approach, set and checked the parameters on the 10 development points, ran the pipeline, inspected results on the map point by point, reviewed the 36-point sample check and its errors, and decided what the dashboard must show. No AI output is used as validation: the sample check compares the map with the organisers' independent Sentinel-2 reference labels.
