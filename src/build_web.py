"""Build the static web map in docs/ from the pipeline results.

Run after the pipeline, from the repository root:
    python src/build_web.py

Display layers are warped to Web Mercator (EPSG:3857) ONLY for drawing on the
map. No number shown in the dashboard is computed here: all metrics are read
from outputs/, which the pipeline computed in EPSG:32642.
"""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image
from pyproj import Transformer
from rasterio import Affine
from rasterio.warp import Resampling, calculate_default_transform, reproject

import flood_pipeline as fp

DOCS = fp.ROOT / "docs"
LAYERS = DOCS / "layers"


def warp(arr: np.ndarray, src_transform, resampling, dst_nodata, scale: int = 1, with_grid: bool = False):
    """Warp a 2D array from the UTM grid to EPSG:3857. Returns array and lat/lon bounds.

    scale > 1 makes the output pixels that many times coarser (used for the pixel inspector).
    """
    h, w = arr.shape
    left, top = src_transform * (0, 0)
    right, bottom = src_transform * (w, h)
    dst_transform, dw, dh = calculate_default_transform(fp.CRS, "EPSG:3857", w, h, left, bottom, right, top)
    if scale > 1:
        dst_transform = dst_transform * Affine.scale(scale)
        dw, dh = int(np.ceil(dw / scale)), int(np.ceil(dh / scale))
    dst = np.full((dh, dw), dst_nodata, dtype=arr.dtype)
    reproject(arr, dst, src_transform=src_transform, src_crs=fp.CRS, dst_transform=dst_transform,
              dst_crs="EPSG:3857", resampling=resampling, src_nodata=dst_nodata, dst_nodata=dst_nodata)
    x0, y1 = dst_transform * (0, 0)
    x1, y0 = dst_transform * (dw, dh)
    to_wgs = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
    west, south = to_wgs.transform(x0, y0)
    east, north = to_wgs.transform(x1, y1)
    if with_grid:
        return dst, dict(x0=x0, y1=y1, res=dst_transform.a, w=dw, h=dh)
    return dst, [[south, west], [north, east]]


def stretch(db: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return np.clip((db - lo) / (hi - lo) * 255.0, 0, 255)


def save_sar(name: str, channels: list[np.ndarray], transform) -> list:
    """Save a grayscale (1 channel) or RGB (3 channels) backscatter picture as WebP with alpha."""
    warped, bounds = [], None
    for ch in channels:
        w, bounds = warp(np.where(np.isfinite(ch), ch, -1.0).astype("float32"), transform, Resampling.bilinear, -1.0)
        warped.append(w)
    alpha = np.where(warped[0] < 0, 0, 255).astype("uint8")
    rgb = [np.clip(w, 0, 255).astype("uint8") for w in (warped * 3 if len(warped) == 1 else warped)]
    Image.fromarray(np.dstack(rgb + [alpha]), "RGBA").save(LAYERS / f"{name}.webp", quality=82, method=4)
    return bounds


def save_mask(name: str, mask: np.ndarray, transform, rgba: tuple[int, int, int, int]) -> list:
    warped, bounds = warp(mask.astype("uint8"), transform, Resampling.nearest, 0)
    img = np.zeros(warped.shape + (4,), dtype="uint8")
    img[warped == 1] = rgba
    Image.fromarray(img, "RGBA").save(LAYERS / f"{name}.png", optimize=True)
    return bounds


DB_MIN, DB_RANGE = -35.0, 40.0  # inspector bytes cover -35..+5 dB in 0.157 dB steps


def save_inspector(res: dict, cropland: np.ndarray, worldcover: np.ndarray) -> dict:
    """Pack filtered backscatter and class flags into one RGB PNG for the click-to-inspect tool.

    Top half:    R = pre VV, G = post VV, B = flags (1 flood, 2 permanent water, 4 cropland, 8 uncertain, 16 in AOI)
    Bottom half: R = pre VH, G = post VH, B = ESA WorldCover class
    Sampled at about 20 m. Values are the Lee-filtered dB used by the pipeline.
    """
    t = res["transform"]

    def band(db):
        w, grid = warp(np.where(np.isfinite(db), db, -9999.0).astype("float32"), t, Resampling.bilinear, -9999.0, scale=2, with_grid=True)
        q = np.clip(np.round((w - DB_MIN) / DB_RANGE * 255.0), 0, 255)
        return np.where(w <= -9000, 0, q).astype("uint8"), grid

    def cat(a):
        return warp(a.astype("uint8"), t, Resampling.nearest, 0, scale=2, with_grid=True)[0]

    flags = (res["flood"] * 1 + res["permanent"] * 2 + (cropland == 1) * 4 + res["single_pol"] * 8 + res["in_aoi"] * 16).astype("uint8")
    pre_vv, grid = band(res["pre_vv"])
    top = np.dstack([pre_vv, band(res["post_vv"])[0], cat(flags)])
    bottom = np.dstack([band(res["pre_vh"])[0], band(res["post_vh"])[0], cat(worldcover)])
    Image.fromarray(np.vstack([top, bottom]), "RGB").save(LAYERS / "inspector.png", optimize=True)
    return dict(grid, db_min=DB_MIN, db_range=DB_RANGE)


def export_geojson() -> dict:
    """Write the result layers as GeoJSON in EPSG:4326 (latitude/longitude) for web maps and GIS.

    These files are for DISPLAY and sharing. Every area and length is measured earlier,
    in EPSG:32642; nothing is measured from these files.
    """
    out_dir, web_dir = fp.OUT / "geojson", DOCS / "geojson"
    out_dir.mkdir(exist_ok=True)
    web_dir.mkdir(parents=True, exist_ok=True)
    roads = gpd.read_file(fp.OUT / "exposed_roads.gpkg")
    layers = {
        "flood": gpd.read_file(fp.OUT / "new_flood_extent.gpkg"),
        "flooded_cropland": gpd.read_file(fp.OUT / "exposed_cropland.gpkg"),
        "exposed_roads_drivable": roads[roads["is_drivable"]],
        "exposed_roads_other": roads[~roads["is_drivable"]],
        "pilot_boundary": gpd.read_file(fp.PACK / "01_aoi" / "pilot_boundary.gpkg"),
    }
    sizes = {}
    for name, gdf in layers.items():
        assert gdf.crs.to_string() == fp.CRS, f"{name} must start in {fp.CRS}"
        path = out_dir / f"{name}.geojson"
        gdf.to_crs("EPSG:4326").to_file(path, driver="GeoJSON", COORDINATE_PRECISION=6)
        (web_dir / path.name).write_bytes(path.read_bytes())  # copy next to the web page
        sizes[path.name] = dict(features=len(gdf), mb=round(path.stat().st_size / 1e6, 2))
    return sizes


def save_landing_images(res: dict) -> None:
    """Pictures for the landing page: the north-east part of the area, where most of the flooding is.

    Cut straight from the 10 m analysis grid (no reprojection), 20 km x 12.5 km, saved at 1600 x 1000.
    """
    out = DOCS / "landing"
    out.mkdir(parents=True, exist_ok=True)
    rows, cols = slice(0, 1250), slice(res["flood"].shape[1] - 2000, res["flood"].shape[1])
    size = (1600, 1000)
    for name, db in (("before", res["pre_vv"]), ("after", res["post_vv"])):
        grey = np.nan_to_num(stretch(db[rows, cols], -25, -3)).astype("uint8")
        Image.fromarray(grey, "L").resize(size, Image.LANCZOS).save(out / f"radar_{name}.webp", quality=80, method=4)
    water = np.zeros((1250, 2000, 4), dtype="uint8")
    water[res["flood"][rows, cols]] = (30, 144, 255, 255)
    Image.fromarray(water, "RGBA").resize(size, Image.LANCZOS).save(out / "flood.png", optimize=True)


def main() -> None:
    LAYERS.mkdir(parents=True, exist_ok=True)
    geojson_files = export_geojson()
    res = fp.detect_flood()
    t = res["transform"]
    cropland, _, _ = fp.read_raster("04_exposure/cropland_mask_2020.tif")
    worldcover, _, _ = fp.read_raster("04_exposure/worldcover_2020_10m.tif")
    inspector = save_inspector(res, cropland, worldcover)
    save_landing_images(res)

    bounds = save_sar("sar_pre_vv", [stretch(res["pre_vv"], -25, -3)], t)
    save_sar("sar_post_vv", [stretch(res["post_vv"], -25, -3)], t)
    # Change composite: red = pre, green/blue = post. New water (bright -> dark) shows red.
    save_sar("sar_change", [stretch(res["pre_vv"], -25, -3), stretch(res["post_vv"], -25, -3), stretch(res["post_vv"], -25, -3)], t)
    save_mask("flood", res["flood"], t, (30, 144, 255, 255))
    save_mask("cropland_exposed", res["flood"] & (cropland == 1), t, (190, 240, 0, 255))
    save_mask("permanent_water", res["permanent"], t, (38, 84, 196, 255))
    save_mask("uncertain", res["single_pol"], t, (255, 212, 0, 255))

    def geojson(gdf: gpd.GeoDataFrame, simplify: float | None = None) -> dict:
        g = gdf.copy()
        if simplify:
            g["geometry"] = g.geometry.simplify(simplify)
        return json.loads(g.to_crs("EPSG:4326").to_json(drop_id=True))

    roads = gpd.read_file(fp.OUT / "exposed_roads.gpkg")
    all_roads = gpd.read_file(fp.PACK / "04_exposure" / "osm_roads.gpkg")
    val = pd.read_csv(fp.OUT / "validation_results.csv")
    dev = gpd.read_file(fp.PACK / "05_validation" / "dev_examples.gpkg")

    data = dict(
        bounds=bounds,
        run=json.loads((fp.OUT / "run_info.json").read_text()),
        summary=pd.read_csv(fp.OUT / "summary_metrics.csv").to_dict("records"),
        roads_by_class=pd.read_csv(fp.OUT / "exposed_roads_by_class.csv").to_dict("records"),
        validation=val.to_dict("records"),
        priority=pd.read_csv(fp.OUT / "priority_locations.csv").to_dict("records"),
        landcover=pd.read_csv(fp.OUT / "flood_by_landcover.csv").to_dict("records"),
        sensitivity=pd.read_csv(fp.OUT / "sensitivity_drop_threshold.csv").to_dict("records"),
        inspector=inspector,
        validation_report=json.loads((fp.OUT / "validation.json").read_text()),
        geojson_files=geojson_files,
        worldcover_classes=fp.WORLDCOVER_CLASSES,
        dev=[dict(point_id=r.point_id, label=r.label, lat=r.lat, lon=r.lon) for r in dev.itertuples()],
        aoi=geojson(res["aoi"]),
        exposed_roads=geojson(roads[["highway", "name", "ref", "is_drivable", "exposed_km", "geometry"]], 2.0),
        all_roads=geojson(all_roads[all_roads["highway"].isin(fp.MAJOR_ROADS)][["highway", "name", "ref", "geometry"]], 5.0),
    )
    (DOCS / "data.js").write_text("window.FLOOD_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
    sizes = {p.name: f"{p.stat().st_size / 1e6:.2f} MB" for p in sorted(LAYERS.iterdir())}
    print("geojson:", geojson_files)
    print("layers:", sizes, "\ndata.js:", f"{(DOCS / 'data.js').stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
