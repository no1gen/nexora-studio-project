"""Step 2 - load every layer of the data pack, check it, clip it to the pilot boundary,
and save quick-look pictures of the radar images before and after the flood.

Run on its own:
    python src/load_data.py --pack data/uzspace_ch1_sardoba_flood_pack
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")  # draw pictures to files, no window needed
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio import features
from rasterio.warp import Resampling, reproject

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACK = ROOT / "data" / "uzspace_ch1_sardoba_flood_pack"
TARGET_CRS = "EPSG:32642"  # the brief: all measurements in WGS 84 / UTM zone 42N (metres)

# name -> (path inside the pack, what it is, is it a category map?)
# Category maps (masks, classes) must never be blended when resampled, so they use "nearest".
RASTERS = {
    "pre_vv": ("02_sar/s1a_pre_20200423_vv_db.tif", "radar before, 23 Apr 2020, VV, dB", False),
    "pre_vh": ("02_sar/s1a_pre_20200423_vh_db.tif", "radar before, 23 Apr 2020, VH, dB", False),
    "post_vv": ("02_sar/s1a_post_20200505_vv_db.tif", "radar after, 5 May 2020, VV, dB", False),
    "post_vh": ("02_sar/s1a_post_20200505_vh_db.tif", "radar after, 5 May 2020, VH, dB", False),
    "jrc_occurrence": ("03_water/jrc_gsw_occurrence_2020.tif", "how often a pixel is water, 0-100 %", True),
    "permanent_water": ("03_water/permanent_water_mask.tif", "1 = water that was there before the flood", True),
    "worldcover": ("04_exposure/worldcover_2020_10m.tif", "land cover 2020 (40 = cropland, 50 = built-up)", True),
    "cropland": ("04_exposure/cropland_mask_2020.tif", "1 = cropland", True),
}
VECTORS = {
    "boundary": ("01_aoi/pilot_boundary.gpkg", "pilot boundary (study area)"),
    "roads": ("04_exposure/osm_roads.gpkg", "OpenStreetMap roads"),
    "dev_points": ("05_validation/dev_examples.gpkg", "10 development points (allowed for tuning)"),
    "validation_points": ("05_validation/validation_points.gpkg", "36 validation points (final report only)"),
}


def check_pack(pack: Path) -> None:
    """Stop early with a clear message if the data pack is missing or incomplete."""
    if not pack.is_dir():
        sys.exit(
            f"ERROR: data pack folder not found: {pack}\n"
            "Download uzspace_ch1_sardoba_flood_pack.zip from the Challenge 1 Google Drive folder,\n"
            "unzip it into data/, or pass its location with --pack."
        )
    missing = [rel for rel, *_ in list(RASTERS.values()) + list(VECTORS.values()) if not (pack / rel).is_file()]
    if missing:
        sys.exit("ERROR: these files are missing from the data pack:\n  " + "\n  ".join(missing))


def load_raster(pack: Path, name: str, grid: dict | None) -> tuple[np.ndarray, dict]:
    """Read one raster, print its facts, and put it on the common EPSG:32642 grid if it is not already there."""
    rel, what, is_category = RASTERS[name]
    with rasterio.open(pack / rel) as src:
        data, profile = src.read(1), src.profile
        b = src.bounds
        print(f"  {name:16s} {what}")
        print(f"    CRS {src.crs} | pixel {src.res[0]:.0f} x {src.res[1]:.0f} m | {src.width} x {src.height} = {src.width * src.height:,} pixels"
              f" | bands {src.count} | type {src.dtypes[0]} | NoData {src.nodata}")
        print(f"    extent x {b.left:.0f}..{b.right:.0f}, y {b.bottom:.0f}..{b.top:.0f}")

        same_grid = grid is None or (src.crs == grid["crs"] and src.transform == grid["transform"] and data.shape == grid["shape"])
        if str(src.crs) != TARGET_CRS and grid is None:
            sys.exit(f"ERROR: the first radar image must already be in {TARGET_CRS}, found {src.crs}.")
        if not same_grid:
            # Different CRS or pixel grid: move the data onto the grid of the first radar image.
            print(f"    -> reprojecting onto the common {TARGET_CRS} grid")
            out = np.full(grid["shape"], src.nodata, dtype=data.dtype)
            reproject(data, out, src_transform=src.transform, src_crs=src.crs, src_nodata=src.nodata,
                      dst_transform=grid["transform"], dst_crs=grid["crs"], dst_nodata=src.nodata,
                      resampling=Resampling.nearest if is_category else Resampling.bilinear)
            data = out
            profile.update(crs=grid["crs"], transform=grid["transform"], width=grid["shape"][1], height=grid["shape"][0])
    return data, profile


def load_vector(pack: Path, name: str) -> gpd.GeoDataFrame:
    """Read one vector layer, print its facts, and reproject it to EPSG:32642 if needed."""
    rel, what = VECTORS[name]
    gdf = gpd.read_file(pack / rel)
    if gdf.crs is None:
        sys.exit(f"ERROR: {rel} has no coordinate system.")
    note = ""
    if gdf.crs.to_string() != TARGET_CRS:
        note = f" (reprojected from {gdf.crs.to_string()})"
        gdf = gdf.to_crs(TARGET_CRS)
    x0, y0, x1, y1 = gdf.total_bounds
    print(f"  {name:16s} {what}")
    print(f"    CRS {gdf.crs.to_string()}{note} | {len(gdf):,} features | {', '.join(sorted(gdf.geom_type.unique()))}")
    print(f"    extent x {x0:.0f}..{x1:.0f}, y {y0:.0f}..{y1:.0f}")
    return gdf


def save_quicklook(db: np.ndarray, inside: np.ndarray, grid: dict, boundary: gpd.GeoDataFrame, title: str, path: Path) -> None:
    """Save a grey picture of a radar image: dark = smooth (water), bright = rough (land)."""
    picture = np.where(inside & (db > -9000), db, np.nan)
    t, (h, w) = grid["transform"], grid["shape"]
    extent = [t.c, t.c + w * t.a, t.f + h * t.e, t.f]  # left, right, bottom, top in metres
    fig, ax = plt.subplots(figsize=(8, 8))
    im = ax.imshow(picture, cmap="gray", vmin=-25, vmax=-3, extent=extent)
    boundary.boundary.plot(ax=ax, color="#ff5a1f", linewidth=1.5)
    ax.set_title(title)
    ax.set_xlabel("Easting (m), EPSG:32642")
    ax.set_ylabel("Northing (m)")
    fig.colorbar(im, ax=ax, shrink=0.7, label="backscatter (dB)")
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")


def load_layers(pack: Path = DEFAULT_PACK) -> dict:
    """Load everything, clip to the pilot boundary, and return it in one dictionary."""
    check_pack(pack)

    print("\nRASTER LAYERS")
    grid, rasters = None, {}
    for name in RASTERS:
        data, profile = load_raster(pack, name, grid)
        if grid is None:  # the first radar image defines the common pixel grid
            grid = dict(crs=profile["crs"], transform=profile["transform"], shape=data.shape)
        rasters[name] = (data, profile["nodata"])

    print("\nVECTOR LAYERS")
    vectors = {name: load_vector(pack, name) for name in VECTORS}

    # Clip to the pilot boundary: a pixel is inside if its centre is inside the polygon.
    inside = features.geometry_mask(vectors["boundary"].geometry, out_shape=grid["shape"], transform=grid["transform"], invert=True)
    for name, (data, nodata) in rasters.items():
        rasters[name] = np.where(inside, data, nodata)
    boundary_shape = vectors["boundary"].union_all()
    for name in ("roads", "dev_points", "validation_points"):
        before = len(vectors[name])
        vectors[name] = gpd.clip(vectors[name], boundary_shape)
        print(f"  clip {name}: {before:,} -> {len(vectors[name]):,} features inside the boundary")

    pixel_ha = abs(grid["transform"].a * grid["transform"].e) / 10_000
    print("\nPILOT BOUNDARY")
    print(f"  pixels inside: {int(inside.sum()):,} of {inside.size:,} | area {inside.sum() * pixel_ha:,.1f} ha"
          f" (polygon area {vectors['boundary'].area.sum() / 10_000:,.1f} ha)")
    return dict(grid=grid, inside=inside, pixel_ha=pixel_ha, **rasters, **vectors)


def run(pack: Path = DEFAULT_PACK, out_dir: Path = ROOT / "outputs") -> dict:
    """Step 2 from start to end: load, check, clip, save the two quick-look pictures."""
    layers = load_layers(pack)
    out_dir.mkdir(exist_ok=True)
    print("\nQUICK-LOOK PICTURES")
    save_quicklook(layers["pre_vv"], layers["inside"], layers["grid"], layers["boundary"],
                   "Sentinel-1A VV before the breach - 23 Apr 2020", out_dir / "quicklook_before_20200423.png")
    save_quicklook(layers["post_vv"], layers["inside"], layers["grid"], layers["boundary"],
                   "Sentinel-1A VV after the breach - 5 May 2020", out_dir / "quicklook_after_20200505.png")
    return layers


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 2: load and check the data pack.")
    parser.add_argument("--pack", type=Path, default=DEFAULT_PACK, help="folder of the unzipped data pack")
    run(parser.parse_args().pack.resolve())
