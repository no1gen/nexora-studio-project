# Mirob: Sardoba Flood Impact Analysis

Uzspace Hackathon 2026, **Challenge 1: Flood Impact Analysis - Flood Extent and Exposed Assets**

- **Team:** Nexora Studio
- **Event:** Sardoba Dam breach, Syrdarya Region, Uzbekistan, 1 May 2020

### Team

| Member | Role | Responsible for |
|---|---|---|
| Mahmud Nasriddinov | `Team Lead` | `coordination` `planning` `submission` |
| Muhammadali Abdurakhmanov | `Developer` | `SAR change detection` `pipeline` `web map` |
| Nizom Abdurakhimov | `Developer` | `exposure analysis` `roads and cropland` `outputs` |
| Bahodir Toshtemirov | `Assistant Developer` | `validation` `testing` `reproducibility` |
| Khayrullo Nurakhmadov | `Presenter` | `MVP video` `presentation` `Q&A` |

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

Per-point results: [`outputs/validation_results.csv`](outputs/validation_results.csv).

These counts describe the checked sample only. They are not an area-wide accuracy estimate. The pattern (0 false positives, 5 misses) says the map is conservative: it is more likely to under-report flooding than to over-report it.

## Method

All steps are in [`src/flood_pipeline.py`](src/flood_pipeline.py). Every parameter is a named constant at the top of that file.

1. **Speckle filter.** Lee filter, 5x5 window, applied in linear power to pre and post VV and VH.
2. **Directional change.** `difference = post - pre` in dB. A pixel is a candidate only if backscatter **decreased** by at least 3 dB (power at least halved). An undirected absolute difference is not used, so the reservoir drawdown, which *raises* backscatter on drained margins, cannot be counted as flooding.
3. **Water-like after the event.** Post-event VV <= -12.0 dB and VH <= -18.7 dB. These are the Otsu thresholds of the post-event image over land (-12.02 and -18.72 dB). The pipeline recomputes and prints them on each run.
4. **Both polarisations must agree.** VV and VH must each pass steps 2 and 3. Wet irrigated soil often darkens one polarisation only. Patches where only one passes are exported as "uncertain zones" and are not counted in any total (2 of them are in the priority list).
5. **Permanent water.** `03_water/permanent_water_mask.tif == 1` is excluded (default rule of the challenge), grown by 2 pixels (20 m) to keep mixed shoreline pixels out.
6. **Clean-up.** 3x3 morphological opening, flood patches under 0.5 ha (50 pixels) removed, holes under 0.5 ha filled.
7. **Exposure.** Flood mask x `cropland_mask_2020.tif`. Road lines from `osm_roads.gpkg` are clipped to the flood polygons and only the clipped length is counted. Drivable total uses `is_drivable == True`.
8. **CRS.** All areas and lengths are computed in EPSG:32642 on the native 10 m grid. Only the priority-location coordinates and the web map layers are converted to EPSG:4326 / 3857, for display.

### How the parameters were chosen

Only the 10 development points (`dev_examples.gpkg`) were used. The 36 validation points were not used to tune anything.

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
src/flood_pipeline.py   detection, exposure, sample check, priority list -> outputs/
src/build_web.py        builds the web map layers -> docs/
docs/index.html         interactive map (static, no server code)
outputs/                required deliverables
requirements.txt        tested dependency list
```

### Deliverables in `outputs/`

`summary_metrics.csv`, `exposed_roads_by_class.csv`, `validation_results.csv`, `priority_locations.csv`, `priority_locations.geojson`, `new_flood_extent.gpkg`, `exposed_roads.gpkg`, `exposed_cropland.gpkg`, `exposed_cropland.tif` (all analysis layers in EPSG:32642), plus `new_flood_extent.tif`, `flood_by_landcover.csv`, `dev_check.csv`, `sensitivity_drop_threshold.csv`, `run_info.json`.

## How to run

Tested on macOS with Python 3.12. Runs on an ordinary laptop in under a minute.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Data pack (not committed).** Download `uzspace_ch1_sardoba_flood_pack.zip` (about 88 MB) from the Challenge 1 Local Data Pack folder on Google Drive (also on hackathon.uzspace.uz) and unzip it so that this path exists:

```
data/uzspace_ch1_sardoba_flood_pack/01_aoi/pilot_boundary.gpkg
```

Then:

```bash
python src/flood_pipeline.py     # writes outputs/
python src/build_web.py          # writes docs/layers and docs/data.js
python -m http.server 8765 --directory docs
```

Open http://localhost:8765 to view the map.

## The dashboard

A single-screen analysis dashboard (`docs/index.html`, static, no server code):

- **Timeline** in the header: Sentinel-2 reference (19 Apr), Sentinel-1A pre-event (23 Apr, T-8 d), breach (1 May, T0), Sentinel-1A post-event (5 May, T+4 d).
- **Impact panel:** the four required numbers, each with its share of the pilot area, of cropland, or of the road network.
- **Radar evidence:** pre image, post image, swipe between them, change composite (red = backscatter decreased).
- **Layers:** new flooding, exposed cropland, permanent water, uncertain single-polarisation zones, exposed roads, road network, pilot boundary, priority locations, validation and development points.
- **Pixel inspector:** click anywhere on the map to read pre/post VV and VH backscatter, the change, which detection rules the pixel passes, its final class and land cover.
- **Priority:** ranked table; click a row to fly to the location and read the reasoning.
- **Validation:** matrix of the 5 categories over the 36 points and a per-point table.
- **Breakdown:** flooded area by land cover, exposed road length by OSM class, sensitivity of the flooded area to the drop threshold, footprint statistics.
- **Method:** the rule, the exact run parameters, known error sources.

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

`TODO: the team must write this section in its own words.` Draft of the facts: the Python pipeline, the web map and the first draft of this README were written with an AI coding assistant (Claude Code). The team chose the challenge approach, reviewed the code, ran it, checked the results on the map and against the development points, and is responsible for the parameter choices explained above.
