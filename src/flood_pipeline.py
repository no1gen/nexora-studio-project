"""Sardoba dam breach (1 May 2020) - flood extent and exposed assets.

Reproducible Sentinel-1 change-detection pipeline for Uzspace Hackathon Challenge 1.

Run from the repository root:
    python src/flood_pipeline.py

Reads the local data pack (not committed) from data/uzspace_ch1_sardoba_flood_pack/
and writes every required deliverable to outputs/.

All areas and lengths are computed in EPSG:32642 (WGS 84 / UTM 42N), on the
pack's native 10 m grid, strictly inside 01_aoi/pilot_boundary.gpkg.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio import features
from scipy import ndimage as ndi
from skimage.filters import threshold_otsu
from shapely.geometry import Point, shape
from shapely.ops import linemerge, unary_union

# --------------------------------------------------------------------------
# Configuration. Every number that changes the result lives here.
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "data" / "uzspace_ch1_sardoba_flood_pack"
OUT = ROOT / "outputs"

CRS = "EPSG:32642"
PIXEL_M = 10.0
PIXEL_HA = PIXEL_M * PIXEL_M / 10_000.0  # one 10 m pixel = 0.01 ha

# Speckle filter: Lee filter, 5x5 window, applied in linear power.
LEE_WINDOW = 5
LEE_ENL = 4.4  # equivalent number of looks of Sentinel-1 IW GRDH

# Change rule. "Decrease" = post minus pre (dB) below a negative threshold.
# -3 dB means backscatter power at least halved between the two dates.
DROP_DB = -3.0
# Post-event pixels must also look like open water (dark). These two numbers
# are Otsu thresholds of the post-event image over land (see README); they are
# recomputed and printed on every run so the choice can be audited.
POST_VV_MAX_DB = -12.0
POST_VH_MAX_DB = -18.7

# Shoreline guard: permanent water is grown by 2 pixels (20 m) so mixed
# land/water pixels on reservoir and canal banks are not counted as new flood.
PERM_WATER_BUFFER_PX = 2
# Clean-up: drop flood patches smaller than 0.5 ha, fill holes up to 0.5 ha.
MIN_PATCH_PX = 50
MAX_HOLE_PX = 50

# Confidence levels. The headline map (level 3) is the frozen method above. The two lower
# levels and the range reuse settings that already existed before the 36-point check was
# read (the single-channel "unsure" zones and the -2 / -4 dB ends of the sensitivity sweep).
# They change how the result is REPORTED, not the method, and are never added to the totals.
WEAK_DROP_DB = -2.0          # loosest value of the sensitivity sweep
CONSERVATIVE_DROP_DB = -4.0  # strictest value of the sensitivity sweep
TIERS = {3: "confident", 2: "probable", 1: "weak_signal", 0: "none"}

MAJOR_ROADS = ["motorway", "trunk", "primary", "secondary", "tertiary"]
WORLDCOVER_CLASSES = {
    10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 50: "Built-up",
    60: "Bare / sparse vegetation", 80: "Permanent water", 90: "Herbaceous wetland",
}

DATES = {
    "pre": "2020-04-23T01:30Z (Sentinel-1A, rel. orbit 151 descending)",
    "post": "2020-05-05T01:30Z (Sentinel-1A, rel. orbit 151 descending)",
    "breach": "2020-05-01",
}


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def read_raster(rel: str) -> tuple[np.ndarray, rasterio.Affine, dict]:
    with rasterio.open(PACK / rel) as src:
        return src.read(1), src.transform, src.profile


def sar_file(when: str, pol: str) -> str:
    """Radar image of the current pack: when = "pre" or "post", pol = "vv" or "vh" (any date in the name)."""
    found = sorted((PACK / "02_sar").glob(f"*_{when}_*_{pol}_db.tif"))
    assert len(found) == 1, f"expected one {when} {pol} image in {PACK / '02_sar'}, found {len(found)}"
    return f"02_sar/{found[0].name}"


def use_site(pack: Path, out: Path, post_vv_max_db: float, post_vh_max_db: float) -> None:
    """Point the pipeline at another data pack (see src/run_site.py). The rules stay the same;
    only the two "dark after" limits are given, because they are the Otsu split of each scene."""
    global PACK, OUT, POST_VV_MAX_DB, POST_VH_MAX_DB
    PACK, OUT, POST_VV_MAX_DB, POST_VH_MAX_DB = pack, out, post_vv_max_db, post_vh_max_db


def lee_filter_db(db: np.ndarray, nodata: float = -9999.0) -> np.ndarray:
    """Lee speckle filter. Input and output in dB, filtering done in linear power."""
    valid = db != nodata
    lin = np.where(valid, 10.0 ** (db / 10.0), 0.0).astype("float64")
    mean = ndi.uniform_filter(lin, LEE_WINDOW)
    mean_sq = ndi.uniform_filter(lin * lin, LEE_WINDOW)
    var = np.maximum(mean_sq - mean * mean, 0.0)
    noise_var = (mean * mean) / LEE_ENL
    weight = np.clip((var - noise_var) / np.maximum(var, 1e-12), 0.0, 1.0)
    out = mean + weight * (lin - mean)
    out_db = 10.0 * np.log10(np.maximum(out, 1e-6))
    return np.where(valid, out_db, np.nan).astype("float32")


def remove_small(mask: np.ndarray, min_px: int) -> np.ndarray:
    """Remove 8-connected patches smaller than min_px pixels."""
    labels, n = ndi.label(mask, structure=np.ones((3, 3)))
    if n == 0:
        return mask
    sizes = ndi.sum(mask, labels, index=np.arange(1, n + 1))
    keep = np.zeros(n + 1, dtype=bool)
    keep[1:] = sizes >= min_px
    return keep[labels]


def polygonize(mask: np.ndarray, transform) -> gpd.GeoDataFrame:
    geoms = [
        shape(geom)
        for geom, value in features.shapes(mask.astype("uint8"), mask=mask, transform=transform, connectivity=8)
        if value == 1
    ]
    gdf = gpd.GeoDataFrame(geometry=geoms, crs=CRS)
    gdf["area_ha"] = (gdf.area / 10_000.0).round(3)
    return gdf


def rowcol(transform, x: float, y: float) -> tuple[int, int]:
    col, row = ~transform * (x, y)
    return int(row), int(col)


def xy(transform, row: float, col: float) -> tuple[float, float]:
    return transform * (col + 0.5, row + 0.5)


def write_mask_tif(path: Path, mask: np.ndarray, profile: dict) -> None:
    prof = profile.copy()
    prof.update(dtype="uint8", count=1, nodata=255, compress="deflate")
    with rasterio.open(path, "w", **prof) as dst:
        dst.write(mask.astype("uint8"), 1)


# --------------------------------------------------------------------------
# Step 1 - flood detection
# --------------------------------------------------------------------------
@lru_cache(maxsize=2)
def prepare(pack: Path) -> dict:
    """Load the radar images and masks once and speckle-filter them (reused by every option we try)."""
    pre_vv_raw, transform, profile = read_raster(sar_file("pre", "vv"))
    post_vv_raw, _, _ = read_raster(sar_file("post", "vv"))
    pre_vh_raw, _, _ = read_raster(sar_file("pre", "vh"))
    post_vh_raw, _, _ = read_raster(sar_file("post", "vh"))
    perm_water, _, _ = read_raster("03_water/permanent_water_mask.tif")

    # Speckle filter, then change = after minus before (dB). Negative = the signal fell.
    pre_vv, post_vv = lee_filter_db(pre_vv_raw), lee_filter_db(post_vv_raw)
    pre_vh, post_vh = lee_filter_db(pre_vh_raw), lee_filter_db(post_vh_raw)
    d_vv, d_vh = post_vv - pre_vv, post_vh - pre_vh

    aoi = gpd.read_file(pack / "01_aoi" / "pilot_boundary.gpkg").to_crs(CRS)
    in_aoi = features.geometry_mask(aoi.geometry, out_shape=pre_vv.shape, transform=transform, invert=True)

    # Water that was already there before the flood, grown by a small shoreline guard.
    permanent = perm_water == 1
    permanent_buffered = ndi.binary_dilation(permanent, iterations=PERM_WATER_BUFFER_PX)
    usable = in_aoi & ~permanent_buffered & np.isfinite(d_vv) & np.isfinite(d_vh)

    # Otsu thresholds: an automatic split of a picture into a dark and a bright group.
    land = in_aoi & ~permanent & np.isfinite(post_vv) & np.isfinite(post_vh)
    otsu = dict(
        post_vv_db=round(float(threshold_otsu(post_vv[land])), 2), post_vh_db=round(float(threshold_otsu(post_vh[land])), 2),
        change_vv_db=round(float(threshold_otsu(d_vv[usable])), 2), change_vh_db=round(float(threshold_otsu(d_vh[usable])), 2),
    )
    return dict(transform=transform, profile=profile, aoi=aoi, in_aoi=in_aoi,
                pre_vv=pre_vv, post_vv=post_vv, pre_vh=pre_vh, post_vh=post_vh, d_vv=d_vv, d_vh=d_vh,
                permanent=permanent, permanent_buffered=permanent_buffered, usable=usable, otsu=otsu)


def detect_flood(drop_db: float | None = None, post_vv_max: float | None = None, post_vh_max: float | None = None,
                 channels: tuple[str, ...] = ("vv", "vh"), require_dark: bool = True) -> dict:
    """Make the flood mask. The default arguments are the final method; the others exist to compare options."""
    drop_db = DROP_DB if drop_db is None else drop_db
    post_vv_max = POST_VV_MAX_DB if post_vv_max is None else post_vv_max
    post_vh_max = POST_VH_MAX_DB if post_vh_max is None else post_vh_max
    p = prepare(PACK)
    d_vv, d_vh, usable = p["d_vv"], p["d_vh"], p["usable"]

    # Directional rule: backscatter must DROP (and, by default, the post image must be dark).
    # Reservoir drawdown raises backscatter, so it never passes; wet irrigated soil rarely
    # passes both the VV and the VH test.
    vv_rule, vh_rule = d_vv <= drop_db, d_vh <= drop_db
    if require_dark:
        vv_rule &= p["post_vv"] <= post_vv_max
        vh_rule &= p["post_vh"] <= post_vh_max
    candidate = np.ones_like(usable)
    if "vv" in channels:
        candidate &= vv_rule
    if "vh" in channels:
        candidate &= vh_rule

    flood = candidate & usable
    flood = ndi.binary_opening(flood, structure=np.ones((3, 3)))  # remove isolated speckle
    flood = remove_small(flood, MIN_PATCH_PX)                      # remove tiny clusters
    holes = ~flood & usable
    flood = flood | (holes & ~remove_small(holes, MAX_HOLE_PX))    # fill small holes
    flood &= usable

    # Single-polarisation detections: evidence is contradictory, reported as
    # "uncertain zones" for field checks, never counted in the flood totals.
    single_pol = (vv_rule ^ vh_rule) & usable & ~flood
    single_pol = remove_small(ndi.binary_opening(single_pol, structure=np.ones((3, 3))), 200)
    return dict(p, flood=flood, single_pol=single_pol)


def confidence_tiers(res: dict) -> np.ndarray:
    """One raster with a confidence level per pixel.

    3 confident   = the flood map itself: both channels fell by 3 dB and are dark afterwards.
    2 probable    = only one of the two channels passes that test (patches of 2 ha or more).
    1 weak signal = both channels fell by 2 to 3 dB and are dark afterwards.
    0 none.
    Levels 1 and 2 are places worth a second look. They are not counted as flooded.
    """
    weak = detect_flood(drop_db=WEAK_DROP_DB)["flood"]
    tier = np.zeros(res["flood"].shape, dtype="uint8")
    tier[weak] = 1
    tier[res["single_pol"]] = 2
    tier[res["flood"]] = 3
    return tier


def exposure_of(mask: np.ndarray, res: dict, cropland: np.ndarray) -> dict:
    """The four required numbers for any water mask (same definitions as four_numbers)."""
    roads = exposed_roads(polygonize(mask, res["transform"]), res["aoi"])
    return dict(
        flooded_ha=round(float(mask.sum() * PIXEL_HA), 1),
        cropland_ha=round(float((mask & (cropland == 1)).sum() * PIXEL_HA), 1),
        drivable_roads_km=round(float(roads.loc[roads["is_drivable"], "geometry"].length.sum() / 1000.0), 2),
        all_roads_km=round(float(roads.geometry.length.sum() / 1000.0), 2),
    )


def confidence_ranges(res: dict, tier: np.ndarray, cropland: np.ndarray) -> pd.DataFrame:
    """Lower bound, headline and upper bound of the four numbers."""
    scenarios = [
        ("conservative", f"both channels fell by {abs(CONSERVATIVE_DROP_DB):.0f} dB and are dark afterwards", detect_flood(drop_db=CONSERVATIVE_DROP_DB)["flood"]),
        ("headline", f"both channels fell by {abs(DROP_DB):.0f} dB and are dark afterwards (confident level, the reported result)", res["flood"]),
        ("upper", "confident + probable + weak-signal levels together", tier >= 1),
    ]
    return pd.DataFrame([dict(scenario=name, rule=rule, **exposure_of(mask, res, cropland)) for name, rule, mask in scenarios])


# --------------------------------------------------------------------------
# Step 2 - exposure
# --------------------------------------------------------------------------
def exposed_roads(flood_polys: gpd.GeoDataFrame, aoi: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Clip road geometry to the flood footprint; exposed length = clipped length."""
    roads = gpd.read_file(PACK / "04_exposure" / "osm_roads.gpkg").to_crs(CRS)
    roads = gpd.clip(roads, aoi)
    footprint = unary_union(flood_polys.geometry.values)
    clipped = roads.copy()
    clipped["geometry"] = roads.geometry.intersection(footprint)
    clipped = clipped[~(clipped.geometry.is_empty | clipped.geometry.isna())]
    clipped = clipped[clipped.geom_type.isin(["LineString", "MultiLineString", "GeometryCollection"])]
    clipped["exposed_m"] = clipped.geometry.length
    clipped = clipped[clipped["exposed_m"] > 0]
    clipped["exposed_km"] = (clipped["exposed_m"] / 1000.0).round(4)
    cols = ["osm_id", "highway", "name", "ref", "surface", "is_drivable", "length_km", "exposed_km", "geometry"]
    return clipped[cols].reset_index(drop=True)


def roads_by_class(roads_exposed: gpd.GeoDataFrame) -> pd.DataFrame:
    table = (
        roads_exposed.groupby(["highway", "is_drivable"], as_index=False)["exposed_km"].sum()
        .sort_values("exposed_km", ascending=False)
    )
    table["exposed_km"] = table["exposed_km"].round(3)
    return table


# --------------------------------------------------------------------------
# Step 3 - 36-point sample check
# --------------------------------------------------------------------------
def validate(flood: np.ndarray, transform, d_vv: np.ndarray, d_vh: np.ndarray, tier: np.ndarray | None = None) -> pd.DataFrame:
    points = gpd.read_file(PACK / "05_validation" / "validation_points.gpkg").to_crs(CRS)
    rows = []
    for _, p in points.iterrows():
        r, c = rowcol(transform, p.geometry.x, p.geometry.y)
        model = "flooded" if flood[r, c] else "non_flooded"
        ref = p["suggested_label"]
        if ref == "uncertain":
            category = "uncertain_cases"
        elif ref == "flooded":
            category = "correctly_detected_flooding" if model == "flooded" else "missed_flooding"
        else:
            category = "false_positives" if model == "flooded" else "correctly_non_flooded"
        rows.append(dict(
            point_id=p["point_id"], suggested_label=ref, model_output=model, category=category,
            confidence_level="n/a" if tier is None else TIERS[int(tier[r, c])],
            stratum=p["stratum"], lat=round(p["lat"], 6), lon=round(p["lon"], 6),
            d_vv_db=round(float(d_vv[r, c]), 2), d_vh_db=round(float(d_vh[r, c]), 2),
            s2_pre_mndwi=p["s2_pre_mndwi"], s2_post_mndwi=p["s2_post_mndwi"],
            note=point_note(category, float(d_vv[r, c]), float(d_vh[r, c])),
        ))
    return pd.DataFrame(rows)


def point_note(category: str, d_vv: float, d_vh: float) -> str:
    """One short sentence saying why the map gave this answer at this point."""
    vv_drop, vh_drop = d_vv <= DROP_DB, d_vh <= DROP_DB
    change = f"VV {d_vv:+.1f} dB, VH {d_vh:+.1f} dB"
    if category == "correctly_detected_flooding":
        return f"signal fell in both channels ({change})"
    if category == "missed_flooding":
        if not vv_drop and not vh_drop:
            return f"no {abs(DROP_DB):.0f} dB drop in either channel ({change}); water may have drained by 5 May or sit under vegetation"
        if vv_drop != vh_drop:
            return f"only {'VV' if vv_drop else 'VH'} fell by {abs(DROP_DB):.0f} dB ({change}); rejected by the two-channel rule"
        return f"signal fell in both channels ({change}) but the pixel is not dark enough afterwards or the patch is under 0.5 ha"
    if category == "false_positives":
        return f"signal fell in both channels ({change}) although the reference says dry; possible wet irrigated soil"
    if category == "correctly_non_flooded":
        return f"no water-like drop ({change})" if not (vv_drop and vh_drop) else f"drop in both channels ({change}) but removed by the dark-after or patch-size test"
    return f"reference label is uncertain; map output shown for information ({change})"


def validation_report(val: pd.DataFrame) -> dict:
    """Summarise the 36-point sample check. Read-only: nothing here feeds back into the method."""
    count = val["category"].value_counts().to_dict()
    tp, fp = count.get("correctly_detected_flooding", 0), count.get("false_positives", 0)
    fn, tn = count.get("missed_flooding", 0), count.get("correctly_non_flooded", 0)
    uncertain = val[val["category"] == "uncertain_cases"]
    labelled = tp + fp + fn + tn
    assert labelled + len(uncertain) == len(val) == 36, "the 5 categories must add up to 36"

    precision = tp / (tp + fp) if tp + fp else None   # of the points we called water, how many really were
    recall = tp / (tp + fn) if tp + fn else None      # of the real water points, how many we found
    f1 = 2 * precision * recall / (precision + recall) if precision and recall else None
    return dict(
        points_total=len(val),
        categories=dict(correctly_detected_flooding=tp, false_positives=fp, missed_flooding=fn,
                        correctly_non_flooded=tn, uncertain_cases=len(uncertain)),
        confusion_matrix_labelled_points=dict(
            reference_flooded=dict(map_flooded=tp, map_non_flooded=fn),
            reference_non_flooded=dict(map_flooded=fp, map_non_flooded=tn)),
        uncertain_reference_points=dict(map_flooded=int((uncertain.model_output == "flooded").sum()),
                                        map_non_flooded=int((uncertain.model_output == "non_flooded").sum())),
        sample_scores_on_labelled_points=dict(
            labelled_points=labelled, accuracy=round((tp + tn) / labelled, 3),
            precision=None if precision is None else round(precision, 3),
            recall=None if recall is None else round(recall, 3), f1=None if f1 is None else round(f1, 3)),
        how_to_read="Scores describe these checked points only. They are NOT an area-wide accuracy estimate.",
        reference="Copernicus Sentinel-2 L2A, 2020-04-19 vs 2020-05-04 (organisers' labels, column suggested_label)",
        independence="Detection uses Sentinel-1 only; no Sentinel-2 image is used, so the reference is independent.",
        timing_gap="Reference image 4 May, radar image 5 May: water may have spread or receded in between.",
        tuning="Parameters were chosen on the 10 development points and were not changed after this check.",
        examples={cat: val.loc[val["category"] == cat, ["point_id", "note"]].head(3).to_dict("records")
                  for cat in ("correctly_detected_flooding", "missed_flooding", "false_positives", "correctly_non_flooded", "uncertain_cases")},
    )


# --------------------------------------------------------------------------
# Step 4 - priority inspection locations
# --------------------------------------------------------------------------
def pole_of_patch(patch_mask: np.ndarray) -> tuple[int, int]:
    """Pixel deepest inside a patch (always lies on the patch, unlike a centroid)."""
    dist = ndi.distance_transform_edt(patch_mask)
    return np.unravel_index(int(np.argmax(dist)), dist.shape)


def top_patches(mask: np.ndarray, n: int) -> list[tuple[int, int, int]]:
    """Largest n connected patches as (row, col, pixel_count)."""
    labels, count = ndi.label(mask, structure=np.ones((3, 3)))
    if count == 0:
        return []
    sizes = ndi.sum(mask, labels, index=np.arange(1, count + 1))
    slices = ndi.find_objects(labels)
    out = []
    for idx in np.argsort(sizes)[::-1][:n]:
        sl = slices[idx]
        r, c = pole_of_patch(labels[sl] == idx + 1)
        out.append((sl[0].start + r, sl[1].start + c, int(sizes[idx])))
    return out


def priority_locations(res: dict, roads_exposed: gpd.GeoDataFrame, cropland: np.ndarray, worldcover: np.ndarray) -> gpd.GeoDataFrame:
    t, flood = res["transform"], res["flood"]
    note = "S1A pre 2020-04-23 / post 2020-05-05 (4 days after breach); potentially exposed, not confirmed damage"
    cands = []

    # (a) Major road corridors with the longest flooded stretch.
    major = roads_exposed[roads_exposed["highway"].isin(MAJOR_ROADS)].copy()
    major["road_key"] = major["ref"].fillna(major["name"]).fillna(major["osm_id"].astype(str))
    for (key, hwy), grp in major.groupby(["road_key", "highway"]):
        km = grp["exposed_km"].sum()
        if km < 0.2:
            continue
        joined = unary_union(grp.geometry.values)
        merged = joined if joined.geom_type == "LineString" else linemerge(joined)   # a road made of one piece needs no merging
        longest = max(getattr(merged, "geoms", [merged]), key=lambda g: g.length)
        pt = longest.interpolate(0.5, normalized=True)
        weight = {"motorway": 1.0, "trunk": 1.0, "primary": 0.95, "secondary": 0.8, "tertiary": 0.7}[hwy]
        cands.append(dict(
            geometry=pt, asset_type="road", group="road", magnitude=km, weight=weight,
            priority_reason=f"{hwy} road {key}: {km:.2f} km inside mapped flood footprint; check passability and crossings",
            confidence="high" if km >= 1.0 else "medium", notes=note + "; OSM geometry postdates event (indicative)",
        ))

    # (b) Largest contiguous flooded cropland blocks.
    for r, c, px in top_patches(flood & (cropland == 1), 4):
        cands.append(dict(
            geometry=Point(*xy(t, r, c)), asset_type="cropland", group="cropland", magnitude=px * PIXEL_HA, weight=0.75,
            priority_reason=f"Contiguous flooded cropland block of {px * PIXEL_HA:,.0f} ha (ESA WorldCover 2020 class 40)",
            confidence="high", notes=note,
        ))

    # (c) Settlements at the flood margin: built-up pixels inside or within 100 m of flood.
    built = worldcover == 50
    near_flood = ndi.binary_dilation(flood, iterations=10)
    settlements, n_set = ndi.label(ndi.binary_closing(built, iterations=3), structure=np.ones((3, 3)))
    if n_set:
        idx = np.arange(1, n_set + 1)
        touched = ndi.sum(built & near_flood, settlements, index=idx)
        inside = ndi.sum(built & flood, settlements, index=idx)
        slices = ndi.find_objects(settlements)
        for i in np.argsort(touched)[::-1][:4]:
            if touched[i] * PIXEL_HA < 1.0:
                continue
            sl = slices[i]
            r, c = pole_of_patch((settlements[sl] == i + 1) & (built & near_flood)[sl])
            cands.append(dict(
                geometry=Point(*xy(t, sl[0].start + r, sl[1].start + c)), asset_type="settlement_edge", group="settlement",
                magnitude=touched[i] * PIXEL_HA, weight=0.9,
                priority_reason=(f"Settlement edge: {touched[i] * PIXEL_HA:.1f} ha built-up within 100 m of flood, "
                                 f"{inside[i] * PIXEL_HA:.1f} ha inside footprint (WorldCover class 50)"),
                confidence="medium", notes=note + "; SAR under-detects water between buildings (double bounce)",
            ))

    # (d) Uncertain zones: only one polarisation shows a water-like drop.
    for r, c, px in top_patches(res["single_pol"], 2):
        cands.append(dict(
            geometry=Point(*xy(t, r, c)), asset_type="mixed", group="uncertain", magnitude=px * PIXEL_HA, weight=0.5,
            priority_reason=f"Uncertain zone of {px * PIXEL_HA:,.0f} ha: only one polarisation (VV or VH) passes the flood rule; possible wet irrigated soil or flooded vegetation",
            confidence="uncertain", notes=note + "; excluded from flood totals, needs ground or optical check",
        ))

    gdf = gpd.GeoDataFrame(cands, crs=CRS)
    # Score = type weight x size relative to the largest candidate of the same type.
    gdf["score"] = gdf["weight"] * (0.5 + 0.5 * gdf["magnitude"] / gdf.groupby("group")["magnitude"].transform("max"))
    gdf = gdf.sort_values("score", ascending=False).reset_index(drop=True)
    gdf["priority_rank"] = np.arange(1, len(gdf) + 1)
    gdf["location_id"] = [f"FL-{i:03d}" for i in gdf["priority_rank"]]
    wgs = gdf.to_crs("EPSG:4326")
    gdf["lat"], gdf["lon"] = wgs.geometry.y.round(6), wgs.geometry.x.round(6)
    cols = ["location_id", "lat", "lon", "asset_type", "priority_rank", "priority_reason", "confidence", "notes", "geometry"]
    return gdf[cols]


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def landcover_breakdown(flood: np.ndarray, worldcover: np.ndarray, in_aoi: np.ndarray) -> pd.DataFrame:
    """Flooded area per ESA WorldCover 2020 class, and its share of that class inside the AOI."""
    rows = []
    for code, name in WORLDCOVER_CLASSES.items():
        cls = (worldcover == code) & in_aoi
        total_ha = cls.sum() * PIXEL_HA
        flooded_ha = (flood & cls).sum() * PIXEL_HA
        if total_ha == 0:
            continue
        rows.append(dict(worldcover_class=code, name=name, flooded_ha=round(float(flooded_ha), 1),
                         class_total_ha=round(float(total_ha), 1), share_of_class_pct=round(100 * flooded_ha / total_ha, 2)))
    return pd.DataFrame(rows).sort_values("flooded_ha", ascending=False)


def dev_check(flood: np.ndarray, transform) -> pd.DataFrame:
    """Model output at the 10 development points (the only points used for tuning)."""
    dev = gpd.read_file(PACK / "05_validation" / "dev_examples.gpkg").to_crs(CRS)
    rows = []
    for _, p in dev.iterrows():
        r, c = rowcol(transform, p.geometry.x, p.geometry.y)
        rows.append(dict(point_id=p["point_id"], label=p["label"], model_output="flooded" if flood[r, c] else "non_flooded"))
    return pd.DataFrame(rows)


def dev_score(flood: np.ndarray, transform) -> tuple[str, str]:
    """Score a flood mask on the development points: (flooded found, non-flooded kept dry)."""
    dev = dev_check(flood, transform)
    wet, dry = dev[dev["label"] == "flooded"], dev[dev["label"] == "non_flooded"]
    return (f"{(wet.model_output == 'flooded').sum()}/{len(wet)}", f"{(dry.model_output == 'non_flooded').sum()}/{len(dry)}")


def dev_options() -> pd.DataFrame:
    """Try several ways of thresholding and score each one on the 10 development points ONLY.

    The 36 validation points are never read here.
    """
    otsu = prepare(PACK)["otsu"]
    options = [
        (f"Otsu on VV change only ({otsu['change_vv_db']} dB)", dict(drop_db=otsu["change_vv_db"], channels=("vv",), require_dark=False)),
        (f"Otsu on VH change only ({otsu['change_vh_db']} dB)", dict(drop_db=otsu["change_vh_db"], channels=("vh",), require_dark=False)),
        ("Manual -3 dB, VV only", dict(drop_db=-3.0, channels=("vv",), require_dark=False)),
        ("Manual -3 dB, VH only", dict(drop_db=-3.0, channels=("vh",), require_dark=False)),
        ("Manual -3 dB, VV and VH", dict(drop_db=-3.0, require_dark=False)),
        ("Manual -3 dB, VV and VH, dark after (USED)", dict(drop_db=-3.0)),
    ]
    rows = []
    for name, kwargs in options:
        res = detect_flood(**kwargs)
        found, kept_dry = dev_score(res["flood"], res["transform"])
        rows.append(dict(option=name, dev_flooded_found=found, dev_non_flooded_correct=kept_dry,
                         flooded_ha=round(float(res["flood"].sum() * PIXEL_HA), 1)))
    return pd.DataFrame(rows)


def sensitivity() -> pd.DataFrame:
    """How the flooded area and the DEV-point agreement react to the drop threshold."""
    rows = []
    for drop in (-2.0, -2.5, -3.0, -3.5, -4.0):
        res = detect_flood(drop_db=drop)
        dev = dev_check(res["flood"], res["transform"])
        labelled = dev[dev["label"] != "uncertain"]
        rows.append(dict(
            drop_db=drop, flooded_ha=round(float(res["flood"].sum() * PIXEL_HA), 1),
            dev_flooded_detected=f"{((labelled.label == 'flooded') & (labelled.model_output == 'flooded')).sum()}/{(labelled.label == 'flooded').sum()}",
            dev_non_flooded_correct=f"{((labelled.label == 'non_flooded') & (labelled.model_output == 'non_flooded')).sum()}/{(labelled.label == 'non_flooded').sum()}",
            chosen=drop == DROP_DB,
        ))
    return pd.DataFrame(rows)


def four_numbers(flood: np.ndarray, cropland: np.ndarray, flood_polys: gpd.GeoDataFrame, roads_exposed: gpd.GeoDataFrame) -> tuple[dict, dict]:
    """The four numbers the brief asks for, each with its definition, plus cross-checks.

    Everything here is measured in EPSG:32642 (metres), inside the pilot boundary only.
    """
    # Measuring in degrees would be wrong, so refuse to continue in any other CRS.
    for layer in (flood_polys, roads_exposed):
        assert layer.crs.to_string() == CRS and layer.crs.axis_info[0].unit_name == "metre", "layers must be in EPSG:32642"

    # 1. LIKELY NEWLY FLOODED AREA (ha)
    #    Brief: new flooding is a backscatter DECREASE (post minus pre below a negative
    #    threshold), with permanent_water_mask == 1 excluded, so reservoir drawdown is
    #    never reported as flooded land.
    #    How: count flood pixels; one 10 m x 10 m pixel = 100 m2 = 0.01 ha.
    flood_ha = float(flood.sum() * PIXEL_HA)

    # 2. POTENTIALLY EXPOSED CROPLAND (ha)
    #    Brief: cropland = ESA WorldCover 2020 class 40, given as cropland_mask_2020.tif == 1.
    #    How: count pixels that are both flooded and cropland.
    crop_ha = float((flood & (cropland == 1)).sum() * PIXEL_HA)

    # 3. POTENTIALLY EXPOSED DRIVABLE ROADS (km)
    #    Brief: use is_drivable == True in osm_roads.gpkg. Exposed road length = length of
    #    road geometry clipped to the new-flood extent, NOT the full length of any segment
    #    that touches it.
    #    How: roads_exposed already holds only the clipped pieces; add up their lengths.
    drivable_km = float(roads_exposed.loc[roads_exposed["is_drivable"], "geometry"].length.sum() / 1000.0)

    # 4. POTENTIALLY EXPOSED ALL MAPPED ROADS (km), with a breakdown by OSM highway class
    #    Brief: service, track, path, footway and construction are reported here and in
    #    the per-class breakdown, but are excluded from the drivable total.
    all_km = float(roads_exposed.geometry.length.sum() / 1000.0)
    by_class_km = roads_exposed.assign(km=roads_exposed.geometry.length / 1000.0).groupby("highway")["km"].sum()

    # Cross-checks: the same quantity measured a second way must agree.
    checks = dict(
        flood_area_pixels_vs_polygons_ha=[round(flood_ha, 2), round(float(flood_polys.area.sum() / 10_000.0), 2)],
        cropland_not_larger_than_flood=crop_ha <= flood_ha,
        drivable_not_longer_than_all_roads=drivable_km <= all_km,
        class_breakdown_sums_to_all_roads=bool(abs(by_class_km.sum() - all_km) < 1e-6),
        no_road_piece_longer_than_its_road=bool((roads_exposed.geometry.length / 1000.0 <= roads_exposed["length_km"] + 0.001).all()),
    )
    assert abs(checks["flood_area_pixels_vs_polygons_ha"][0] - checks["flood_area_pixels_vs_polygons_ha"][1]) < 0.01
    assert all(v for k, v in checks.items() if isinstance(v, bool)), f"a cross-check failed: {checks}"

    indicative = "indicative: current OSM geometry postdates May 2020"
    numbers = dict(
        likely_newly_flooded_area=dict(value=round(flood_ha, 1), unit="ha", definition="pixels with a radar backscatter decrease (rule in parameters), permanent water excluded"),
        potentially_exposed_cropland=dict(value=round(crop_ha, 1), unit="ha", definition="new-flood pixels where cropland_mask_2020.tif == 1 (ESA WorldCover 2020 class 40)"),
        potentially_exposed_drivable_roads=dict(value=round(drivable_km, 2), unit="km", definition="is_drivable == True road lines clipped to the flood extent", note=indicative),
        potentially_exposed_all_roads=dict(value=round(all_km, 2), unit="km", definition="all OSM highway classes clipped to the flood extent", note=indicative),
    )
    return numbers, checks


def main() -> None:
    OUT.mkdir(exist_ok=True)
    res = detect_flood()
    t, flood = res["transform"], res["flood"]
    cropland, _, _ = read_raster("04_exposure/cropland_mask_2020.tif")
    worldcover, _, _ = read_raster("04_exposure/worldcover_2020_10m.tif")

    flood_ha = flood.sum() * PIXEL_HA
    crop_exposed = flood & (cropland == 1)
    crop_ha = crop_exposed.sum() * PIXEL_HA

    flood_polys = polygonize(flood, t)
    flood_polys.to_file(OUT / "new_flood_extent.gpkg", layer="new_flood_extent", driver="GPKG")
    polygonize(crop_exposed, t).to_file(OUT / "exposed_cropland.gpkg", layer="exposed_cropland", driver="GPKG")
    write_mask_tif(OUT / "exposed_cropland.tif", crop_exposed, res["profile"])
    write_mask_tif(OUT / "new_flood_extent.tif", flood, res["profile"])

    roads = exposed_roads(flood_polys, res["aoi"])
    roads.to_file(OUT / "exposed_roads.gpkg", layer="exposed_roads", driver="GPKG")
    by_class = roads_by_class(roads)
    by_class.to_csv(OUT / "exposed_roads_by_class.csv", index=False)
    numbers, checks = four_numbers(flood, cropland, flood_polys, roads)
    drivable_km = numbers["potentially_exposed_drivable_roads"]["value"]
    all_km = numbers["potentially_exposed_all_roads"]["value"]

    # Confidence levels and the range of the four numbers (reporting only; the flood map is unchanged).
    tier = confidence_tiers(res)
    profile = dict(res["profile"], dtype="uint8", count=1, nodata=255, compress="deflate")
    with rasterio.open(OUT / "flood_confidence.tif", "w", **profile) as dst:
        dst.write(np.where(res["in_aoi"], tier, 255).astype("uint8"), 1)
        dst.update_tags(levels="3 confident (counted), 2 probable, 1 weak signal, 0 none, 255 outside the pilot area")
    ranges = confidence_ranges(res, tier, cropland)
    ranges.to_csv(OUT / "confidence_ranges.csv", index=False)
    tier_ha = {TIERS[k]: round(float(((tier == k) & res["in_aoi"]).sum() * PIXEL_HA), 1) for k in (3, 2, 1)}

    val = validate(flood, t, res["d_vv"], res["d_vh"], tier)
    val.to_csv(OUT / "validation_results.csv", index=False)
    counts = val["category"].value_counts().to_dict()
    assert len(val) == 36 and sum(counts.values()) == 36
    report = validation_report(val)
    # Where the lower confidence levels fall on the 36 points. Reported both ways: how many
    # missed flooded points they would explain, and how many dry points they would wrongly mark.
    level_at = lambda cat: val.loc[val["category"] == cat, "confidence_level"].value_counts().to_dict()
    report["confidence_levels_at_points"] = dict(
        missed_flooding=level_at("missed_flooding"), correctly_non_flooded=level_at("correctly_non_flooded"),
        uncertain_cases=level_at("uncertain_cases"),
        how_to_read="Only the confident level is the map answer. This table is information, not a second score; nothing was adjusted to it.")

    landcover = landcover_breakdown(flood, worldcover, res["in_aoi"])
    landcover.to_csv(OUT / "flood_by_landcover.csv", index=False)
    all_roads = gpd.clip(gpd.read_file(PACK / "04_exposure" / "osm_roads.gpkg").to_crs(CRS), res["aoi"])
    road_totals = (all_roads.assign(km=all_roads.geometry.length / 1000.0).groupby(["highway", "is_drivable"], as_index=False)["km"].sum())

    prio = priority_locations(res, roads, cropland, worldcover)
    prio.drop(columns="geometry").to_csv(OUT / "priority_locations.csv", index=False)
    prio.to_crs("EPSG:4326").to_file(OUT / "priority_locations.geojson", driver="GeoJSON")

    indicative = "indicative: current OSM geometry postdates May 2020"
    summary = pd.DataFrame([
        ("likely_newly_flooded_area", round(flood_ha, 1), "ha", "permanent_water_mask == 1 (+20 m shoreline guard) excluded; directional backscatter decrease so reservoir drawdown is not counted; S1A 2020-04-23 vs 2020-05-05"),
        ("potentially_exposed_cropland", round(crop_ha, 1), "ha", "flood mask x cropland_mask_2020.tif (ESA WorldCover 2020 class 40, matches event year)"),
        ("potentially_exposed_drivable_roads", round(drivable_km, 2), "km", f"osm_roads.gpkg is_drivable == True, clipped to flood extent ({indicative})"),
        ("potentially_exposed_all_roads", round(all_km, 2), "km", f"all OSM highway classes, clipped to flood extent ({indicative})"),
        ("diag_correctly_detected_flooding", counts.get("correctly_detected_flooding", 0), "count", "Reference=flooded / Map=flooded (36 validation points, not used for tuning)"),
        ("diag_false_positives", counts.get("false_positives", 0), "count", "Reference=non_flooded / Map=flooded"),
        ("diag_missed_flooding", counts.get("missed_flooding", 0), "count", "Reference=flooded / Map=non_flooded"),
        ("diag_correctly_non_flooded", counts.get("correctly_non_flooded", 0), "count", "Reference=non_flooded / Map=non_flooded"),
        ("diag_uncertain_cases", counts.get("uncertain_cases", 0), "count", "Reference label = uncertain (any map output)"),
    ], columns=["metric", "value", "unit", "notes"])
    summary.to_csv(OUT / "summary_metrics.csv", index=False)

    run_info = dict(
        dates=DATES, crs=CRS, pixel_m=PIXEL_M,
        aoi_ha=round(float(res["in_aoi"].sum() * PIXEL_HA), 1),
        parameters=dict(lee_window=LEE_WINDOW, lee_enl=LEE_ENL, drop_db=DROP_DB, post_vv_max_db=POST_VV_MAX_DB,
                        post_vh_max_db=POST_VH_MAX_DB, perm_water_buffer_px=PERM_WATER_BUFFER_PX,
                        min_patch_px=MIN_PATCH_PX, max_hole_px=MAX_HOLE_PX),
        flood_patches=int(len(flood_polys)), priority_locations=int(len(prio)),
        uncertain_single_pol_ha=round(float(res["single_pol"].sum() * PIXEL_HA), 1),
        confidence_levels_ha=tier_ha, confidence_ranges=ranges.to_dict("records"),
        otsu_thresholds_db=res["otsu"],
        totals_in_aoi=dict(
            cropland_ha=round(float(((cropland == 1) & res["in_aoi"]).sum() * PIXEL_HA), 1),
            permanent_water_ha=round(float((res["permanent"] & res["in_aoi"]).sum() * PIXEL_HA), 1),
            roads_all_km=round(float(road_totals["km"].sum()), 2),
            roads_drivable_km=round(float(road_totals.loc[road_totals["is_drivable"], "km"].sum()), 2),
            roads_km_by_class={r.highway: round(float(r.km), 2) for r in road_totals.itertuples()},
            largest_flood_patch_ha=round(float(flood_polys["area_ha"].max()), 1),
        ),
    )
    (OUT / "run_info.json").write_text(json.dumps(run_info, indent=2))

    # results.json: the four numbers, how each was defined, and every parameter that produced them.
    results = dict(
        event="Sardoba dam breach, 1 May 2020", area="inside 01_aoi/pilot_boundary.gpkg only", crs=CRS, pixel_m=PIXEL_M,
        radar_images=dict(before=DATES["pre"], after=DATES["post"]),
        results=numbers,
        exposed_roads_by_class=by_class.to_dict("records"),
        wording="assets inside the footprint are potentially exposed; this is not confirmed damage or road closure",
        parameters=run_info["parameters"], cross_checks=checks,
    )
    (OUT / "results.json").write_text(json.dumps(results, indent=2))
    report["parameters_used"] = run_info["parameters"]
    (OUT / "validation.json").write_text(json.dumps(report, indent=2))

    dev = dev_check(flood, t)
    dev.to_csv(OUT / "dev_check.csv", index=False)
    sens = sensitivity()
    sens.to_csv(OUT / "sensitivity_drop_threshold.csv", index=False)
    options = dev_options()
    options.to_csv(OUT / "dev_option_scores.csv", index=False)

    print(summary[["metric", "value", "unit"]].to_string(index=False))
    print("\nCross-checks of the four numbers:", checks)
    print("\nSample check on the 36 validation points:", json.dumps({k: report[k] for k in ("categories", "confusion_matrix_labelled_points", "uncertain_reference_points", "sample_scores_on_labelled_points")}, indent=1))
    print("\nConfidence levels (ha):", tier_ha, "\n", ranges.drop(columns="rule").to_string(index=False))
    print("Confidence level at the 36 points:", report["confidence_levels_at_points"])
    print("\nOtsu thresholds (dB):", res["otsu"])
    print("\nDevelopment points:\n", dev.to_string(index=False))
    print("\nThreshold options scored on the 10 development points only:\n", options.to_string(index=False))
    print("\nSensitivity to the drop threshold (not tuned on validation points):\n", sens.to_string(index=False))
    print("\nExposed roads by OSM class:\n", by_class.to_string(index=False))
    print(f"\n{len(prio)} priority locations, {len(flood_polys)} flood patches -> {OUT}")


if __name__ == "__main__":
    main()
