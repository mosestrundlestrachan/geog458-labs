#!/bin/bash
# One representative mid-month Wednesday per season, 2024. Each Pacific day needs
# the next UTC file too, so both are fetched, filtered, then deleted to save disk.
set -e
cd "$(dirname "$0")/.."
BASE=https://coast.noaa.gov/htdata/CMSP/AISDataHandler/2023
PY=/Users/moses/Desktop/GEOG458/geog458-labs/.venv/bin/python
BOX="-123.45 48.25 -122.70 48.80"

# 2024 is only published from June on, so the series uses 2023: mid-month
# Wednesdays, one per season, same weekday and no public holiday among them.
for pair in "2023-01-18 2023-01-19 winter" "2023-04-19 2023-04-20 spring" \
            "2023-07-19 2023-07-20 summer" "2023-10-18 2023-10-19 autumn"; do
  set -- $pair; DAY=$1; NEXT=$2; NAME=$3
  echo "--- $NAME ($DAY) ---"
  for d in $DAY $NEXT; do
    f=AIS_${d//-/_}
    [ -f dl/ais_extract/$f.csv ] || {
      curl -sf -m 2400 -o dl/$f.zip "$BASE/$f.zip" || { echo "FAILED $f"; exit 1; }
      unzip -o -q dl/$f.zip -d dl/ais_extract
      rm -f dl/$f.zip
    }
  done
  $PY -I build/filter_ais.py dl/ais_${NAME}.json $DAY $BOX \
    dl/ais_extract/AIS_${DAY//-/_}.csv dl/ais_extract/AIS_${NEXT//-/_}.csv
  rm -f dl/ais_extract/AIS_${DAY//-/_}.csv
  [ "$NAME" = autumn ] && rm -f dl/ais_extract/AIS_${NEXT//-/_}.csv
done
echo "all seasons filtered"
ls -lh dl/ais_*.json
