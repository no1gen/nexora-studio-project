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
from rasterio.warp import Resampling, calculate_default_transform, reproject

import flood_pipeline as fp

DOCS = fp.ROOT / "docs"
LAYERS = DOCS / "layers"


def warp(arr: np.ndarray, src_transform, resampling, dst_nodata):
    """Warp a 2D array from the UTM grid to EPSG:3857. Returns array and lat/lon bounds."""
    h, w = arr.shape
    left, top = src_transform * (0, 0)
    right, bottom = src_transform * (w, h)
    dst_transform, dw, dh = calculate_default_transform(fp.CRS, "EPSG:3857", w, h, left, bottom, right, top)
    dst = np.full((dh, dw), dst_nodata, dtype=arr.dtype)
    reproject(arr, dst, src_transform=src_transform, src_crs=fp.CRS, dst_transform=dst_transform,
              dst_crs="EPSG:3857", resampling=resampling, src_nodata=dst_nodata, dst_nodata=dst_nodata)
    x0, y1 = dst_transform * (0, 0)
    x1, y0 = dst_transform * (dw, dh)
    to_wgs = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
    west, south = to_wgs.transform(x0, y0)
    east, north = to_wgs.transform(x1, y1)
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


def main() -> None:
    LAYERS.mkdir(parents=True, exist_ok=True)
    res = fp.detect_flood()
    t = res["transform"]
    cropland, _, _ = fp.read_raster("04_exposure/cropland_mask_2020.tif")

    bounds = save_sar("sar_pre_vv", [stretch(res["pre_vv"], -25, -3)], t)
    save_sar("sar_post_vv", [stretch(res["post_vv"], -25, -3)], t)
    # Change composite: red = pre, green/blue = post. New water (bright -> dark) shows red.
    save_sar("sar_change", [stretch(res["pre_vv"], -25, -3), stretch(res["post_vv"], -25, -3), stretch(res["post_vv"], -25, -3)], t)
    save_mask("flood", res["flood"], t, (0, 174, 239, 255))
    save_mask("cropland_exposed", res["flood"] & (cropland == 1), t, (255, 159, 28, 255))
    save_mask("permanent_water", res["permanent"], t, (20, 40, 110, 255))
    save_mask("uncertain", res["single_pol"], t, (250, 220, 60, 255))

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
        dev=[dict(point_id=r.point_id, label=r.label, lat=r.lat, lon=r.lon) for r in dev.itertuples()],
        aoi=geojson(res["aoi"]),
        exposed_roads=geojson(roads[["highway", "name", "ref", "is_drivable", "exposed_km", "geometry"]], 2.0),
        all_roads=geojson(all_roads[all_roads["highway"].isin(fp.MAJOR_ROADS)][["highway", "name", "ref", "geometry"]], 5.0),
    )
    (DOCS / "data.js").write_text("window.FLOOD_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
    sizes = {p.name: f"{p.stat().st_size / 1e6:.2f} MB" for p in sorted(LAYERS.iterdir())}
    print("layers:", sizes, "\ndata.js:", f"{(DOCS / 'data.js').stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
