"""Filter MarineCadastre daily AIS CSVs to a bounding box and one *local* day.

MarineCadastre timestamps are UTC and its files are split on UTC midnight, so a
Pacific calendar day spans two of them. Pass both, and the local date wanted:
reports are converted to America/Los_Angeles and anything outside that local day
is dropped, so hour 0 on the page really is local midnight.

    python3 -I filter_ais.py <out.json> <YYYY-MM-DD> <lon_min> <lat_min> <lon_max> <lat_max> <csv...>
"""
import csv, json, sys
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

out, day_s = sys.argv[1], sys.argv[2]
X0, Y0, X1, Y1 = (float(a) for a in sys.argv[3:7])
sources = sys.argv[7:]

LOCAL = ZoneInfo("America/Los_Angeles")
UTC = ZoneInfo("UTC")
target = date.fromisoformat(day_s)
start = datetime.combine(target, datetime.min.time(), tzinfo=LOCAL)
end = start + timedelta(days=1)                 # handles a DST day correctly too

FIELDS = ("name", "type", "imo", "call_sign", "length", "width",
          "draft", "cargo", "transceiver_class")
trips, rows, kept = {}, 0, 0

def num(v, cast, default=0):
    try:
        return cast(v)
    except (TypeError, ValueError):
        return default

for src in sources:
    with open(src, newline="") as fh:
        for r in csv.DictReader(fh):
            rows += 1
            lat, lon = num(r["LAT"], float, 999), num(r["LON"], float, 999)
            if not (X0 <= lon <= X1 and Y0 <= lat <= Y1):
                continue
            t = datetime.fromisoformat(r["BaseDateTime"]).replace(tzinfo=UTC)
            if not (start <= t < end):
                continue
            kept += 1
            mmsi = r["MMSI"]
            v = trips.get(mmsi)
            if v is None:
                v = trips[mmsi] = {
                    "mmsi": mmsi, "name": (r["VesselName"] or "").strip(),
                    "type": num(r["VesselType"], int), "imo": r["IMO"] or "",
                    "call_sign": r["CallSign"] or "", "length": num(r["Length"], int),
                    "width": num(r["Width"], int), "draft": num(r["Draft"], float, 0.0),
                    "cargo": num(r["Cargo"], int),
                    "transceiver_class": r["TransceiverClass"] or "",
                    "path": [], "timestamps": [], "sog": [], "cog": [],
                    "heading": [], "status": [],
                }
            v["path"].append([round(lon, 5), round(lat, 5)])
            v["timestamps"].append((t - start).total_seconds())   # seconds from local midnight
            v["sog"].append(num(r["SOG"], float, 0.0))
            v["cog"].append(num(r["COG"], float, 0.0))
            v["heading"].append(num(r["Heading"], float, 0.0))
            v["status"].append(num(r["Status"], int))

for v in trips.values():                      # AIS rows are not strictly ordered
    order = sorted(range(len(v["timestamps"])), key=lambda i: v["timestamps"][i])
    for k in ("path", "timestamps", "sog", "cog", "heading", "status"):
        v[k] = [v[k][i] for i in order]

vessels = sorted(trips.values(), key=lambda v: -len(v["timestamps"]))
json.dump(vessels, open(out, "w"))
print("scanned %d rows, kept %d reports from %d vessels for local %s"
      % (rows, kept, len(vessels), day_s))
