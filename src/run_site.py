"""Run the same flood method on the second site (Sindh, Pakistan, August 2022).

    python src/second_site.py     # once: builds the data pack from open data
    python src/run_site.py        # flood map, the four numbers, places to check, web layers

Nothing in the method is changed for this site. The drop rule (-3 dB in both channels), the
filter, the patch sizes and the confidence levels are the Sardoba values. The two "dark after"
limits are recomputed with the same Otsu rule, because they describe one scene.
There are no reference points for this site, so nothing here is validated.
"""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

import access_routes
import build_web
import flood_pipeline as fp

PACK = fp.ROOT / "data" / "site2_sindh_2022_pack"
OUT = fp.ROOT / "outputs" / "site2_sindh"
WEB = fp.ROOT / "docs" / "sites" / "sindh"


def main() -> None:
    assert (PACK / "site.json").exists(), "run python src/second_site.py first"
    site = json.loads((PACK / "site.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    fp.use_site(PACK, OUT, fp.POST_VV_MAX_DB, fp.POST_VH_MAX_DB)
    otsu = fp.prepare(PACK)["otsu"]                         # label-free split of this scene
    fp.use_site(PACK, OUT, round(otsu["post_vv_db"], 1), round(otsu["post_vh_db"], 1))

    res = fp.detect_flood()
    t, flood = res["transform"], res["flood"]
    cropland, _, _ = fp.read_raster("04_exposure/cropland_mask_2020.tif")
    worldcover, _, _ = fp.read_raster("04_exposure/worldcover_2020_10m.tif")

    flood_polys = fp.polygonize(flood, t)
    flood_polys.to_file(OUT / "new_flood_extent.gpkg", layer="new_flood_extent", driver="GPKG")
    crop_exposed = flood & (cropland == 1)
    fp.polygonize(crop_exposed, t).to_file(OUT / "exposed_cropland.gpkg", layer="exposed_cropland", driver="GPKG")
    fp.write_mask_tif(OUT / "new_flood_extent.tif", flood, res["profile"])
    roads = fp.exposed_roads(flood_polys, res["aoi"])
    roads.to_file(OUT / "exposed_roads.gpkg", layer="exposed_roads", driver="GPKG")
    by_class = fp.roads_by_class(roads)
    by_class.to_csv(OUT / "exposed_roads_by_class.csv", index=False)
    numbers, checks = fp.four_numbers(flood, cropland, flood_polys, roads)

    tier = fp.confidence_tiers(res)
    profile = dict(res["profile"], dtype="uint8", count=1, nodata=255, compress="deflate")
    with rasterio.open(OUT / "flood_confidence.tif", "w", **profile) as dst:
        dst.write(np.where(res["in_aoi"], tier, 255).astype("uint8"), 1)
    ranges = fp.confidence_ranges(res, tier, cropland)
    ranges.to_csv(OUT / "confidence_ranges.csv", index=False)

    fp.landcover_breakdown(flood, worldcover, res["in_aoi"]).to_csv(OUT / "flood_by_landcover.csv", index=False)
    prio = fp.priority_locations(res, roads, cropland, worldcover)
    prio = prio.head(15).copy()   # the ranking is the same rule; a field sheet longer than 15 places is not useful
    note = f"S1A pre {site['scenes']['pre']['datetime'][:10]} / post {site['scenes']['post']['datetime'][:10]}; potentially exposed, not confirmed damage; not validated"
    prio["notes"] = note
    prio["priority_reason"] = prio["priority_reason"].str.replace("WorldCover 2020", "WorldCover 2021")   # this pack uses the 2021 map
    prio.drop(columns="geometry").to_csv(OUT / "priority_locations.csv", index=False)
    prio.to_crs("EPSG:4326").to_file(OUT / "priority_locations.geojson", driver="GeoJSON")

    indicative = "indicative: current OSM geometry, not from the event date"
    summary = pd.DataFrame([(k, v["value"], v["unit"], v.get("note", "") or v["definition"]) for k, v in numbers.items()],
                           columns=["metric", "value", "unit", "notes"])
    summary.loc[summary["metric"].str.contains("roads"), "notes"] = indicative
    summary.to_csv(OUT / "summary_metrics.csv", index=False)

    sens = pd.DataFrame([dict(drop_db=d, flooded_ha=round(float(fp.detect_flood(drop_db=d)["flood"].sum() * fp.PIXEL_HA), 1), chosen=d == fp.DROP_DB)
                         for d in (-2.0, -2.5, -3.0, -3.5, -4.0)])
    sens.to_csv(OUT / "sensitivity_drop_threshold.csv", index=False)

    all_roads = gpd.clip(gpd.read_file(PACK / "04_exposure" / "osm_roads.gpkg").to_crs(fp.CRS), res["aoi"])
    road_totals = all_roads.assign(km=all_roads.geometry.length / 1000.0).groupby(["highway", "is_drivable"], as_index=False)["km"].sum()
    dates = dict(pre=site["scenes"]["pre"]["datetime"], post=site["scenes"]["post"]["datetime"])
    run_info = dict(
        site=site["key"], dates=dates, crs=fp.CRS, pixel_m=fp.PIXEL_M, aoi_ha=round(float(res["in_aoi"].sum() * fp.PIXEL_HA), 1),
        parameters=dict(lee_window=fp.LEE_WINDOW, lee_enl=fp.LEE_ENL, drop_db=fp.DROP_DB, post_vv_max_db=fp.POST_VV_MAX_DB,
                        post_vh_max_db=fp.POST_VH_MAX_DB, perm_water_buffer_px=fp.PERM_WATER_BUFFER_PX,
                        min_patch_px=fp.MIN_PATCH_PX, max_hole_px=fp.MAX_HOLE_PX),
        flood_patches=int(len(flood_polys)), priority_locations=int(len(prio)),
        uncertain_single_pol_ha=round(float(res["single_pol"].sum() * fp.PIXEL_HA), 1),
        confidence_levels_ha={fp.TIERS[k]: round(float(((tier == k) & res["in_aoi"]).sum() * fp.PIXEL_HA), 1) for k in (3, 2, 1)},
        confidence_ranges=ranges.to_dict("records"), otsu_thresholds_db=otsu, cross_checks=checks, validated=False,
        totals_in_aoi=dict(
            cropland_ha=round(float(((cropland == 1) & res["in_aoi"]).sum() * fp.PIXEL_HA), 1),
            permanent_water_ha=round(float((res["permanent"] & res["in_aoi"]).sum() * fp.PIXEL_HA), 1),
            roads_all_km=round(float(road_totals["km"].sum()), 2),
            roads_drivable_km=round(float(road_totals.loc[road_totals["is_drivable"], "km"].sum()), 2),
            largest_flood_patch_ha=round(float(flood_polys["area_ha"].max()), 1)),
    )
    (OUT / "run_info.json").write_text(json.dumps(run_info, indent=2))

    print(summary[["metric", "value", "unit"]].to_string(index=False))
    print("dark limits from Otsu (dB):", otsu, "\nconfidence levels (ha):", run_info["confidence_levels_ha"])
    print(ranges.drop(columns="rule").to_string(index=False))
    print(by_class.head(8).to_string(index=False))
    print(f"{len(prio)} places to check, {len(flood_polys)} flood patches -> {OUT}")

    build_web.main(WEB, site=dict(site, dates=dates))
    access_routes.main(WEB)


if __name__ == "__main__":
    main()
