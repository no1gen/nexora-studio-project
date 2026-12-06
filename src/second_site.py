"""Build a data pack for a SECOND flood, from open data only, in the same layout as the Sardoba pack.

    python src/second_site.py            # downloads about 150 MB, writes data/site2_sindh_2022_pack/

Purpose: show that the method is not fitted to one place. The same code and the same rules are
then run on this pack (see run_all.py --site sindh).

Event: monsoon floods in Sindh, Pakistan, August 2022. Area: 30 km x 30 km west of the Indus,
between Mehar and Khairpur Nathan Shah, in the same UTM zone as Sardoba (EPSG:32642).

Sources (all open, no account needed)
- Sentinel-1A IW GRD, descending relative orbit 78, 6 Aug 2022 (before the main rains) and
  30 Aug 2022 (after), from the Microsoft Planetary Computer.
- ESA WorldCover 2021 v200 (cropland = class 40, permanent water = class 80), from the ESA bucket.
- OpenStreetMap roads, from the Overpass API.

Honest differences from the Sardoba pack
- Sardoba images are gamma0, terrain-corrected by the organisers. Here we calibrate GRD to sigma0
  ourselves and geocode with the image tie points. The land is flat, so the difference is small,
  but the dB values of the two sites are not exactly comparable. The "dark" limits are therefore
  recomputed for this scene with the same Otsu rule.
- Thermal noise is not removed.
- There are NO reference points here. Nothing on this site is validated; it is a transfer test.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.control import GroundControlPoint
from rasterio.transform import GCPTransformer, from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import LineString, box

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "data" / "site2_sindh_2022_pack"
CRS = "EPSG:32642"
# 30 km x 30 km, 10 m pixels. Lower-left corner chosen so the area sits between Mehar and K. N. Shah.
X0, Y0, SIZE_M, PIXEL = 366000.0, 2990000.0, 30000.0, 10.0
SCENES = {"pre": "2022-08-06", "post": "2022-08-30"}
ORBIT = 78
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-1-grd"
WORLDCOVER = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N27E066_Map.tif"
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
NOT_DRIVABLE = {"service", "track", "path", "footway", "construction", "cycleway", "bridleway", "steps", "pedestrian", "proposed", "platform"}
AGENT = {"User-Agent": "flood-mapping-research-script/1.0"}


def fetch(url: str, data: bytes | None = None, timeout: int = 180, kind: str = "application/json") -> bytes:
    headers = dict(AGENT, **({"Content-Type": kind} if data else {}))
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=timeout) as r:
        return r.read()


def grid():
    n = int(SIZE_M / PIXEL)
    return from_origin(X0, Y0 + SIZE_M, PIXEL, PIXEL), n, n


def find_scene(day: str, lonlat: tuple[float, float]) -> dict:
    query = dict(collections=["sentinel-1-grd"], intersects=dict(type="Point", coordinates=list(lonlat)),
                 datetime=f"{day}T00:00:00Z/{day}T23:59:59Z", limit=10)
    items = json.loads(fetch(STAC, json.dumps(query).encode()))["features"]
    items = [i for i in items if i["properties"].get("sat:relative_orbit") == ORBIT]
    assert items, f"no Sentinel-1 scene on {day} for orbit {ORBIT}"
    return items[0]


def sigma0_db(item: dict, pol: str, token: str) -> np.ndarray:
    """Read the part of one GRD image that covers the area, calibrate it to sigma0 and put it on the 10 m grid."""
    transform, width, height = grid()
    west, south, east, north = transform_bounds(CRS, "EPSG:4326", X0, Y0, X0 + SIZE_M, Y0 + SIZE_M)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="60", GDAL_HTTP_CONNECTTIMEOUT="20", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2", CPL_VSIL_CURL_CHUNK_SIZE="2097152", GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES"):
        with rasterio.open(item["assets"][pol]["href"] + "?" + token) as src:
            gcps, gcp_crs = src.gcps
            # the window of image rows/columns that covers the area, found from the tie points nearby
            close = [g for g in gcps if west - 0.15 <= g.x <= east + 0.15 and south - 0.15 <= g.y <= north + 0.15]
            assert len(close) >= 6, "the scene does not cover the area"
            with GCPTransformer(gcps) as locate:      # image row/column of the four corners of the area
                rr, cc = locate.rowcol([west, east, west, east], [south, south, north, north])
            r0 = max(0, int(min(rr)) - 150); r1 = min(src.height, int(max(rr)) + 150)
            c0 = max(0, int(min(cc)) - 150); c1 = min(src.width, int(max(cc)) + 150)
            dn = src.read(1, window=Window(c0, r0, c1 - c0, r1 - r0)).astype("float32")

    # calibration table: sigma0 = DN^2 / A^2, with A given on a sparse grid of lines and pixels
    xml = ET.fromstring(fetch(item["assets"][f"schema-calibration-{pol}"]["href"] + "?" + token))
    vectors = xml.findall(".//calibrationVector")
    lines = np.array([int(v.find("line").text) for v in vectors], dtype="float64")
    pixels = np.array(vectors[0].find("pixel").text.split(), dtype="float64")
    table = np.array([np.array(v.find("sigmaNought").text.split(), dtype="float64") for v in vectors])
    keep = np.concatenate([[True], np.diff(lines) > 0])   # line numbers must increase
    lut = RegularGridInterpolator((lines[keep], pixels), table[keep], bounds_error=False, fill_value=None)
    rows, cols = np.arange(r0, r1, dtype="float64"), np.arange(c0, c1, dtype="float64")
    a = np.empty_like(dn)
    for i in range(0, len(rows), 512):                      # in strips, to keep memory low
        rr, cc = np.meshgrid(rows[i:i + 512], cols, indexing="ij")
        a[i:i + 512] = lut(np.stack([rr.ravel(), cc.ravel()], axis=1)).reshape(rr.shape)
    sigma0 = np.where(dn > 0, dn * dn / (a * a), np.nan).astype("float32")

    # geocode with the tie points (row/column numbers shifted to the window)
    local = [GroundControlPoint(row=g.row - r0, col=g.col - c0, x=g.x, y=g.y, z=g.z) for g in close]
    out = np.full((height, width), np.nan, dtype="float32")
    reproject(sigma0, out, gcps=local, src_crs=gcp_crs, dst_transform=transform, dst_crs=CRS,
              resampling=Resampling.bilinear, src_nodata=np.nan, dst_nodata=np.nan)
    return np.where(np.isfinite(out) & (out > 0), 10.0 * np.log10(np.maximum(out, 1e-6)), -9999.0).astype("float32")


def write(path: Path, array: np.ndarray, nodata, tags: dict) -> None:
    transform, width, height = grid()
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=height, width=width, count=1, dtype=array.dtype, crs=CRS,
                       transform=transform, nodata=nodata, compress="deflate", tiled=True) as dst:
        dst.write(array, 1)
        dst.update_tags(**tags)


def radar() -> dict:
    """Read the four images (two dates, two channels) at the same time: the link is slow, not the computer."""
    token = json.loads(fetch(TOKEN))["token"]
    centre = transform_bounds(CRS, "EPSG:4326", X0, Y0, X0 + SIZE_M, Y0 + SIZE_M)
    lonlat = ((centre[0] + centre[2]) / 2, (centre[1] + centre[3]) / 2)
    info, jobs = {}, []
    for when, day in SCENES.items():
        item = find_scene(day, lonlat)
        info[when] = dict(id=item["id"], datetime=item["properties"]["datetime"], orbit=ORBIT, direction=item["properties"]["sat:orbit_state"])
        for pol in ("vv", "vh"):
            path = PACK / "02_sar" / f"s1a_{when}_{day.replace('-', '')}_{pol}_db.tif"
            if not path.exists():
                jobs.append((path, item, pol))

    def one(job) -> str:
        path, item, pol = job
        write(path, sigma0_db(item, pol, token), -9999.0, dict(units="sigma0 dB", scene=item["id"], source="Sentinel-1 IW GRD, Microsoft Planetary Computer"))
        return path.name

    with ThreadPoolExecutor(max_workers=4) as pool:
        for name in pool.map(one, jobs):
            print("  done", name, flush=True)
    return info


def landcover() -> None:
    transform, width, height = grid()
    out = np.zeros((height, width), dtype="uint8")
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(WORLDCOVER) as src:
            reproject(rasterio.band(src, 1), out, dst_transform=transform, dst_crs=CRS, resampling=Resampling.nearest)
    tags = dict(source="ESA WorldCover 2021 v200", licence="CC BY 4.0")
    write(PACK / "04_exposure" / "worldcover_2020_10m.tif", out, 0, dict(tags, note="file name kept from the Sardoba pack layout; the map year is 2021"))
    write(PACK / "04_exposure" / "cropland_mask_2020.tif", (out == 40).astype("uint8"), 255, dict(tags, rule="class 40"))
    write(PACK / "03_water" / "permanent_water_mask.tif", (out == 80).astype("uint8"), 255, dict(tags, rule="class 80 (permanent water bodies), mapped the year before the flood"))


def roads() -> None:
    west, south, east, north = transform_bounds(CRS, "EPSG:4326", X0, Y0, X0 + SIZE_M, Y0 + SIZE_M)
    query = f'[out:json][timeout:120];way["highway"]({south},{west},{north},{east});out geom;'
    ways = None
    for server in OVERPASS:                      # public mirrors of the same OpenStreetMap service
        try:
            ways = json.loads(fetch(server, ("data=" + urllib.request.quote(query)).encode(), timeout=240, kind="application/x-www-form-urlencoded"))["elements"]
            break
        except (OSError, ValueError) as error:
            print("  ", server, "failed:", error)
    assert ways is not None, "no Overpass server answered"
    rows = []
    for w in ways:
        if len(w.get("geometry", [])) < 2:
            continue
        t = w.get("tags", {})
        rows.append(dict(osm_id=w["id"], highway=t["highway"], name=t.get("name"), ref=t.get("ref"), surface=t.get("surface"),
                         is_drivable=t["highway"] not in NOT_DRIVABLE, geometry=LineString([(p["lon"], p["lat"]) for p in w["geometry"]])))
    gdf = gpd.clip(gpd.GeoDataFrame(rows, crs="EPSG:4326").to_crs(CRS), box(X0, Y0, X0 + SIZE_M, Y0 + SIZE_M))
    gdf = gdf[gdf.geom_type.isin(["LineString", "MultiLineString"])].copy()
    gdf["length_m"] = gdf.geometry.length.round(1)
    gdf["length_km"] = (gdf["length_m"] / 1000.0).round(4)
    gdf.to_file(PACK / "04_exposure" / "osm_roads.gpkg", layer="osm_roads", driver="GPKG")


def main() -> None:
    PACK.mkdir(parents=True, exist_ok=True)
    (PACK / "01_aoi").mkdir(exist_ok=True)
    gpd.GeoDataFrame(dict(name=["Sindh 2022 test area"]), geometry=[box(X0, Y0, X0 + SIZE_M, Y0 + SIZE_M)], crs=CRS).to_file(
        PACK / "01_aoi" / "pilot_boundary.gpkg", layer="pilot_boundary", driver="GPKG")
    print("radar images"); scenes = radar()
    print("land cover"); landcover()
    print("roads"); roads()
    (PACK / "site.json").write_text(json.dumps(dict(
        key="sindh", name="Sindh, Pakistan", event="Monsoon floods, August 2022", scenes=scenes,
        radar="Sentinel-1A IW GRD calibrated to sigma0 (not terrain-corrected gamma0)", land_cover="ESA WorldCover 2021 v200",
        roads="OpenStreetMap via Overpass API (current map)", reference_points=None), indent=2))
    print("pack written to", PACK)


if __name__ == "__main__":
    sys.exit(main())
