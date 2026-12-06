"""Can a field team still drive to each priority location, and how much longer is the way round?

Run after the pipeline, from the repository root:
    python src/access_routes.py

What it does
1. Builds a road graph from the OSM roads of the data pack: the drivable classes
   (is_drivable == True) plus field tracks and service roads, which a field vehicle can use
   slowly. Tracks and service roads count double in the search (assumed half the speed);
   every distance reported is the real length in kilometres.
2. Cuts every road at the edge of the mapped new water, so each piece is either dry or in the water.
3. From a start point (by default the largest town of the pilot area) finds, for every priority
   location, the shortest normal route and the shortest route that uses dry road pieces only.

Read the result as a planning hint. The road map is current OpenStreetMap, not May 2020; a road
inside the mapped water is potentially exposed, not confirmed closed; roads outside the pilot
area are not in the data, so a real detour may exist that this graph cannot see.
"""
from __future__ import annotations

import heapq
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy import ndimage as ndi
from shapely.geometry import LineString, Point
from shapely.ops import substring, unary_union

import flood_pipeline as fp

MAX_EDGE_M = 250.0   # long road pieces are cut, so a place is never far from a graph node
ROUGH = ["track", "service"]   # usable by a field vehicle, slowly; paths and footways are left out
ROUGH_COST = 2.0               # assumption: half the speed of a drivable road
SNAP_LIMIT_M = 1500.0  # a place further than this from any drivable road has no road access in the data
TO_WGS = Transformer.from_crs(fp.CRS, "EPSG:4326", always_xy=True)


def pieces(geom) -> list[LineString]:
    """Flatten any line geometry into simple lines no longer than MAX_EDGE_M."""
    out = []
    for line in getattr(geom, "geoms", [geom]):
        if line.geom_type != "LineString" or line.length == 0:
            continue
        n = int(np.ceil(line.length / MAX_EDGE_M))
        out += [substring(line, i * line.length / n, (i + 1) * line.length / n) for i in range(n)]
    return out


def build_graph() -> dict:
    roads = gpd.read_file(fp.PACK / "04_exposure" / "osm_roads.gpkg").to_crs(fp.CRS)
    usable = roads[roads["is_drivable"] | roads["highway"].isin(ROUGH)]
    network = unary_union(usable.geometry.values)                       # joins roads and tracks where they meet
    water = unary_union(gpd.read_file(fp.OUT / "new_flood_extent.gpkg").geometry.values)
    drivable_zone = unary_union(roads.loc[roads["is_drivable"], "geometry"].values).buffer(0.2)
    nodes, index, edges = [], {}, []

    def node(xy) -> int:
        key = (round(xy[0], 1), round(xy[1], 1))
        if key not in index:
            index[key] = len(nodes)
            nodes.append(key)
        return index[key]

    for wet, part in ((1, network.intersection(water)), (0, network.difference(water))):
        for line in pieces(part):
            a, b = node(line.coords[0]), node(line.coords[-1])
            if a != b:
                is_rough = int(not drivable_zone.contains(line.interpolate(0.5, normalized=True)))
                edges.append((a, b, float(line.length), wet, line, is_rough))
    return dict(nodes=np.array(nodes), edges=edges)


def shortest(graph: dict, start: int, dry_only: bool) -> tuple[dict, dict]:
    """Dijkstra: travel cost from start to every node, and the edge used to arrive there."""
    near = {}
    for i, (a, b, length, wet, _, is_rough) in enumerate(graph["edges"]):
        if dry_only and wet:
            continue
        cost = length * (ROUGH_COST if is_rough else 1.0)
        near.setdefault(a, []).append((b, cost, i))
        near.setdefault(b, []).append((a, cost, i))
    dist, came, queue = {start: 0.0}, {}, [(0.0, start)]
    while queue:
        d, u = heapq.heappop(queue)
        if d > dist.get(u, np.inf):
            continue
        for v, length, i in near.get(u, []):
            if d + length < dist.get(v, np.inf):
                dist[v], came[v] = d + length, (u, i)
                heapq.heappush(queue, (d + length, v))
    return dist, came


def largest_town(res: dict) -> tuple[float, float, float]:
    """Centre (x, y) and built-up hectares of the largest settlement (ESA WorldCover class 50)."""
    worldcover, _, _ = fp.read_raster("04_exposure/worldcover_2020_10m.tif")
    built = worldcover == 50
    towns, count = ndi.label(ndi.binary_closing(built, iterations=4) & res["in_aoi"])
    sizes = ndi.sum(built, towns, np.arange(1, count + 1))
    row, col = ndi.center_of_mass(towns == int(np.argmax(sizes)) + 1)
    return (*fp.xy(res["transform"], row, col), float(sizes.max() * fp.PIXEL_HA))


def route(graph: dict, came: dict, start: int, end: int) -> dict:
    """Real length of a found route: total km, km on tracks/service roads, km inside mapped water."""
    total = rough = wet = 0.0
    node = end
    while node != start:
        node, i = came[node]
        e = graph["edges"][i]
        total += e[2]; rough += e[2] * e[5]; wet += e[2] * e[3]
    return dict(km=total / 1000.0, track_km=rough / 1000.0, wet_km=wet / 1000.0)


def main(web_dir: Path | None = None) -> None:
    web_dir = web_dir or fp.ROOT / "docs"
    res = fp.detect_flood()
    graph = build_graph()
    nodes, edges = graph["nodes"], graph["edges"]
    has_dry = np.zeros(len(nodes), dtype=bool)
    for e in edges:
        if not e[3]:
            has_dry[[e[0], e[1]]] = True

    def nearest(x: float, y: float, allowed) -> tuple[int, float]:
        d = np.where(allowed, np.hypot(nodes[:, 0] - x, nodes[:, 1] - y), np.inf)
        return int(np.argmin(d)), float(d.min())

    # the main connected road network (small pieces cut off by the edge of the area are left out)
    group = np.arange(len(nodes))
    def root(i: int) -> int:
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i
    for e in edges:
        group[root(e[0])] = root(e[1])
    roots = np.array([root(i) for i in range(len(nodes))])
    main_net = roots == np.bincount(roots).argmax()

    tx, ty, town_ha = largest_town(res)
    start, _ = nearest(tx, ty, has_dry & main_net)   # the road point nearest to the town centre
    any_cost, any_came = shortest(graph, start, dry_only=False)
    dry_cost, dry_came = shortest(graph, start, dry_only=True)
    reach_any = np.array([i in any_cost for i in range(len(nodes))])
    reach_dry = np.array([i in dry_cost for i in range(len(nodes))])

    places = pd.read_csv(fp.OUT / "priority_locations.csv")
    to_utm = Transformer.from_crs("EPSG:4326", fp.CRS, always_xy=True)
    rows = []
    for p in places.itertuples():
        x, y = to_utm.transform(p.lon, p.lat)
        target, off_road = nearest(x, y, reach_any)      # nearest point of the connected road network
        row = dict(location_id=p.location_id, priority_rank=p.priority_rank, asset_type=p.asset_type, access="no_road_within_1500_m",
                   normal_route_km=None, normal_route_km_in_water=None, dry_route_km=None, dry_route_km_on_tracks=None,
                   extra_km=None, from_road_end_to_place_m=round(off_road))
        if off_road <= SNAP_LIMIT_M:
            normal = route(graph, any_came, start, target)
            row.update(normal_route_km=round(normal["km"], 2), normal_route_km_in_water=round(normal["wet_km"], 2))
            if target in dry_cost:
                dry = route(graph, dry_came, start, target)
                row.update(access="dry_route_same" if dry["km"] - normal["km"] < 0.05 else "dry_route_longer", dry_route_km=round(dry["km"], 2),
                           dry_route_km_on_tracks=round(dry["track_km"], 2), extra_km=round(dry["km"] - normal["km"], 2))
            else:
                # the road at the place is in the water: drive to the dry road point nearest to the place
                stop, gap = nearest(x, y, reach_dry)
                dry = route(graph, dry_came, start, stop)
                row.update(access="dry_route_stops_short", dry_route_km=round(dry["km"], 2), dry_route_km_on_tracks=round(dry["track_km"], 2),
                           from_road_end_to_place_m=round(gap))
        rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(fp.OUT / "priority_access.csv", index=False)

    # compact graph for the web map (the browser repeats the same search from any start point)
    lon, lat = TO_WGS.transform(nodes[:, 0], nodes[:, 1])
    web_edges = []
    for a, b, length, wet, line, is_rough in edges:
        mid = [round(v, 5) for xy_ in list(line.simplify(3.0).coords)[1:-1] for v in TO_WGS.transform(*xy_)[::-1]]
        web_edges.append([a, b, round(length), wet, is_rough, mid])
    s_lon, s_lat = TO_WGS.transform(*nodes[start])
    web = dict(nodes=[[round(float(la), 5), round(float(lo), 5)] for la, lo in zip(lat, lon)], edges=web_edges,
               start=dict(lat=round(s_lat, 5), lon=round(s_lon, 5), label="Largest town in the pilot area", built_up_ha=round(town_ha)),
               snap_limit_m=SNAP_LIMIT_M, rough_cost=ROUGH_COST, table=json.loads(table.to_json(orient="records")))
    (web_dir / "routes.js").write_text("window.ROUTES = " + json.dumps(web, separators=(",", ":")) + ";\n")

    km = lambda keep: sum(e[2] for e in edges if keep(e)) / 1000.0
    print(f"road graph: {len(nodes)} nodes, {len(edges)} edges; drivable {km(lambda e: not e[5]):.1f} km ({km(lambda e: not e[5] and e[3]):.2f} km in the water), "
          f"tracks and service roads {km(lambda e: e[5]):.1f} km ({km(lambda e: e[5] and e[3]):.2f} km in the water)")
    print(f"start: largest town ({town_ha:.0f} ha built-up) at {s_lat:.5f}, {s_lon:.5f}")
    print(table.to_string(index=False))
    print(f"docs/routes.js: {(web_dir / 'routes.js').stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
