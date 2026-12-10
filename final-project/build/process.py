"""Build final-project data: AIS density grid, tracks, hourly positions, habitat polygons."""
import json, math, sys, collections
from pyproj import Transformer
from shapely.geometry import shape, box, mapping, Point
from shapely.ops import transform as sh_transform
from shapely.validation import make_valid

AIS, HAB, QUADS, OUT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
# Haro Strait, Boundary Pass and the San Juans: the Southern Residents' core
# summer area, and the shipping lane to Vancouver, in the same narrow water
BBOX = (-123.45, 48.25, -122.70, 48.80)
CELL = 1000.0  # metres, UTM 10N

fwd = Transformer.from_crs("EPSG:4326", "EPSG:32610", always_xy=True)
inv = Transformer.from_crs("EPSG:32610", "EPSG:4326", always_xy=True)

CLASSES = ["Cargo & tanker", "Passenger", "Tug & tow", "Recreational", "Other"]
def vclass(t):
    t = t or 0
    if 70 <= t <= 89: return 0
    if 60 <= t <= 69: return 1
    if t in (31, 32, 52): return 2
    if t in (36, 37): return 3
    return 4

# ---------- critical habitat ----------
hab = json.load(open(HAB))
clip = box(*BBOX)
geoms = []
for f in hab["features"]:
    g = make_valid(shape(f["geometry"]))
    g = g.intersection(clip)
    if not g.is_empty: geoms.append(g)
from shapely.ops import unary_union
habitat = unary_union(geoms)
habitat_s = habitat.simplify(0.0008, preserve_topology=True)
hab_utm = sh_transform(lambda x, y: fwd.transform(x, y), habitat)
hab_area_km2 = hab_utm.area / 1e6
json.dump({"type": "FeatureCollection", "features": [
    {"type": "Feature", "properties": {"name": "SRKW critical habitat (clipped)"},
     "geometry": mapping(habitat_s)}]},
    open(f"{OUT}/habitat.geojson", "w"))
print(f"habitat: {hab_area_km2:,.0f} km2 in box", file=sys.stderr)
hab_prep = habitat

# ---------- whale sighting quadrants ----------
# The Whale Museum / Orca Master sighting counts by quadrant and month, 1999-2022.
# July is carried through as the month the AIS day falls in.
MON = ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"]
quads = json.load(open(QUADS))
qfeats, jul_total, jul_in_box = [], 0, 0
for f in quads["features"]:
    g = make_valid(shape(f["geometry"]))
    jul_total += f["properties"].get("JUL") or 0
    g = g.intersection(clip)
    if g.is_empty: continue
    pr = f["properties"]
    jul = pr.get("JUL") or 0
    jul_in_box += jul
    qfeats.append({"type": "Feature", "properties": {
        "quad": pr.get("Quad"), "area": pr.get("Fish_Area"),
        "jul": jul, "total": pr.get("TOTAL") or 0,
        "months": [pr.get(m) or 0 for m in MON]},
        "geometry": mapping(g.simplify(0.0004, preserve_topology=True))})
qfeats.sort(key=lambda f: -f["properties"]["jul"])
for i, f in enumerate(qfeats):
    f["properties"]["rank"] = i
json.dump({"type": "FeatureCollection", "features": qfeats},
          open(f"{OUT}/sightings.geojson", "w"), separators=(",", ":"))
quad_jul_max = max((f["properties"]["jul"] for f in qfeats), default=0)
# prepared lookup so every grid cell can carry the July sighting count of the
# quadrant it sits in: this is what ties vessel traffic to whale presence
from shapely.prepared import prep as _prep
quad_lookup = [(_prep(shape(f["geometry"])), f["properties"]["jul"]) for f in qfeats]
def quad_jul(lon, lat):
    pt = Point(lon, lat)
    for g, j in quad_lookup:
        if g.contains(pt): return j
    return -1
print(f"sighting quads: {len(qfeats)} in box, July {jul_in_box:,} of {jul_total:,} "
      f"Salish Sea ({100*jul_in_box/jul_total:.1f}%), busiest quad {quad_jul_max:,}",
      file=sys.stderr)

# ---------- AIS ----------
trips = json.load(open(AIS))
cells = {}
hourly_total = [0] * 24
hourly_class = [[0] * 24 for _ in CLASSES]
n_obs = n_in = 0
vessels_seen = set()
moving_by_class = [0] * len(CLASSES)
reports_by_class = [0] * len(CLASSES)
in_hab_by_class = [0] * len(CLASSES)
moving_in_hab_by_class = [0] * len(CLASSES)
moving_in_hab = 0
track_feats, point_feats = [], []
speed_hist = [[0] * 12 for _ in CLASSES]  # moving reports only: 1-3,3-5,...,23+ kn

for v in trips:
    ci = vclass(v.get("type"))
    path, ts, sogs = v["path"], v["timestamps"], v.get("sog") or []
    pts_utm = []
    keep = []
    for i, (lon, lat) in enumerate(path):
        if not (BBOX[0] <= lon <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]): continue
        t = ts[i]; hr = min(23, int(t // 3600))
        sog = sogs[i] if i < len(sogs) else 0.0
        x, y = fwd.transform(lon, lat)
        gx, gy = int(math.floor(x / CELL)), int(math.floor(y / CELL))
        c = cells.get((gx, gy))
        if c is None:
            cx, cy = (gx + 0.5) * CELL, (gy + 0.5) * CELL
            clon, clat = inv.transform(cx, cy)
            inh = hab_prep.contains(Point(clon, clat))
            sj = quad_jul(clon, clat)
            c = cells[(gx, gy)] = {"t": 0, "c": [0] * len(CLASSES), "h": [0] * 24,
                                   "m": 0, "mc": [0] * len(CLASSES),
                                   "hc": [[0] * 24 for _ in CLASSES],
                                   "hcm": [[0] * 24 for _ in CLASSES],
                                   "mm": set(), "mmm": set(),
                                   "sj": sj, "ih": 1 if inh else 0, "sog": 0.0, "nm": 0,
                                   "lon": round(clon, 5), "lat": round(clat, 5)}
        c["t"] += 1; c["c"][ci] += 1; c["h"][hr] += 1; c["hc"][ci][hr] += 1
        c["mm"].add(v["mmsi"])
        if sog and sog > 1.0:
            c["m"] += 1; c["mc"][ci] += 1; c["hcm"][ci][hr] += 1
            c["mmm"].add(v["mmsi"])
        if sog and sog > 0.5: c["sog"] += sog; c["nm"] += 1
        hourly_total[hr] += 1; hourly_class[ci][hr] += 1
        n_obs += 1; reports_by_class[ci] += 1
        if c["ih"]: n_in += 1; in_hab_by_class[ci] += 1
        if sog and sog > 1.0:
            moving_by_class[ci] += 1
            if c["ih"]: moving_in_hab_by_class[ci] += 1; moving_in_hab += 1
        if sog and sog > 1.0:
            speed_hist[ci][min(11, int((sog - 1.0) // 2))] += 1
        vessels_seen.add(v["mmsi"])
        pts_utm.append((x, y)); keep.append((lon, lat, t, sog))
    if len(keep) < 2: continue
    # track line, simplified in metres
    from shapely.geometry import LineString
    ln = LineString(pts_utm)
    if ln.length < 2000: continue
    simp = ln.simplify(250.0)
    coords = [[round(c[0], 5), round(c[1], 5)] for c in
              (inv.transform(x, y) for x, y in simp.coords)]
    if len(coords) >= 2:
        track_feats.append({"type": "Feature",
            "properties": {"cls": ci, "name": (v.get("name") or "").strip()[:30],
                           "len": v.get("length") or 0,
                           "km": round(simp.length / 1000, 1)},
            "geometry": {"type": "LineString", "coordinates": coords}})
    # hourly snapshot: nearest report to the top of each hour, within 25 min
    for hr in range(24):
        target = hr * 3600 + 1800
        best = min(keep, key=lambda k: abs(k[2] - target))
        if abs(best[2] - target) <= 1500:
            point_feats.append({"type": "Feature",
                "properties": {"hour": hr, "cls": ci, "sog": round(best[3] or 0, 1),
                               "name": (v.get("name") or "").strip()[:30]},
                "geometry": {"type": "Point",
                             "coordinates": [round(best[0], 5), round(best[1], 5)]}})

# grid geojson
feats = []
for (gx, gy), c in cells.items():
    x0, y0 = gx * CELL, gy * CELL
    ring = [inv.transform(x0, y0), inv.transform(x0 + CELL, y0),
            inv.transform(x0 + CELL, y0 + CELL), inv.transform(x0, y0 + CELL)]
    ring = [[round(a, 5), round(b, 5)] for a, b in ring]
    ring.append(ring[0])
    dom = c["c"].index(max(c["c"]))
    domm = c["mc"].index(max(c["mc"])) if c["m"] else dom
    feats.append({"type": "Feature", "id": len(feats),
        "properties": {"t": c["t"], "c": c["c"], "m": c["m"], "mc": c["mc"],
                       "nv": len(c["mm"]), "nvm": len(c["mmm"]), "sj": c["sj"],
                       "hc": c["hc"], "hcm": c["hcm"], "ih": c["ih"],
                       "dom": dom, "domm": domm,
                       "ms": round(c["sog"] / c["nm"], 1) if c["nm"] else 0,
                       "lon": c["lon"], "lat": c["lat"]},
        "geometry": {"type": "Polygon", "coordinates": [ring]}})
feats.sort(key=lambda f: -f["properties"]["t"])
for i, f in enumerate(feats): f["id"] = i
json.dump({"type": "FeatureCollection", "features": feats}, open(f"{OUT}/grid.geojson", "w"),
          separators=(",", ":"))
json.dump({"type": "FeatureCollection", "features": track_feats}, open(f"{OUT}/tracks.geojson", "w"))
json.dump({"type": "FeatureCollection", "features": point_feats}, open(f"{OUT}/positions.geojson", "w"))

cells_in = sum(1 for c in cells.values() if c["ih"])
busy = sorted(cells.values(), key=lambda c: -c["t"])[:50]
busy_in = sum(1 for c in busy if c["ih"])
json.dump({
    "classes": CLASSES, "cell_m": CELL, "bbox": BBOX,
    "observations": n_obs, "vessels": len(vessels_seen),
    "obs_in_habitat": n_in, "cells": len(cells), "cells_in_habitat": cells_in,
    "habitat_km2_in_box": round(hab_area_km2, 1),
    "moving_total": sum(moving_by_class),
    "hourly_total": hourly_total, "hourly_class": hourly_class,
    "reports_by_class": reports_by_class, "in_hab_by_class": in_hab_by_class,
    "moving_by_class": moving_by_class, "speed_hist": speed_hist,
    "moving_in_hab_by_class": moving_in_hab_by_class, "moving_in_hab": moving_in_hab,
    "tracks": len(track_feats), "positions": len(point_feats),
    "moving_seen_by_class": [sum(c["mc"][i] for c in cells.values() if c["sj"] > 0)
                             for i in range(len(CLASSES))],
    "busiest_m": max((c["m"] for c in cells.values()), default=0),
    "busiest_nvm": max(((c["m"], len(c["mmm"])) for c in cells.values()), default=(0, 0))[1],
    "moving_in_seen": sum(c["m"] for c in cells.values() if c["sj"] > 0),
    "moving_in_core": sum(c["m"] for c in cells.values() if c["sj"] >= 100),
    "quad_jul_in_box": jul_in_box, "quad_jul_salish": jul_total,
    "quad_jul_max": quad_jul_max, "quads_in_box": len(qfeats),
    "top50_in_habitat": busy_in,
}, open(f"{OUT}/summary.json", "w"), indent=1)
print(f"obs {n_obs:,} in-habitat {n_in:,} ({100*n_in/n_obs:.1f}%) cells {len(cells):,} "
      f"({cells_in:,} in habitat) tracks {len(track_feats)} points {len(point_feats)}", file=sys.stderr)
