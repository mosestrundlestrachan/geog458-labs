#!/bin/bash
# One processed data set per season. Shared layers (habitat, sightings) are
# written into each season folder so the page can load a season self-contained.
set -e
cd "$(dirname "$0")/.."
PY=/Users/moses/Desktop/GEOG458/geog458-labs/.venv/bin/python
for s in winter spring summer autumn; do
  mkdir -p data/$s
  echo "--- $s ---"
  $PY -I build/process.py dl/ais_$s.json dl/srkw_ch.geojson dl/twm_quads.geojson data/$s
done
du -sh data
