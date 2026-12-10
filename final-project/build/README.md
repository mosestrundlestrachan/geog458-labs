`process.py` turns the raw AIS day and the NOAA habitat polygon into the five files in `../data`.

It needs `shapely` and `pyproj`:

    pip install shapely pyproj
    python3 process.py ../../geog458-labs/lab5/ais_trips.json ../dl/srkw_ch.geojson ../data

`../dl/srkw_ch.geojson` is the habitat designation as downloaded from the NOAA Fisheries feature
service, unmodified. The AIS day is the file prepared for lab 5 from MarineCadastre AccessAIS.
