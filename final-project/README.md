# Whales and Boats

The main goal of this project is to inform viewers of the negative impact noise pollution has on
Southern Resident killer whales. Noise pollution from vessel traffic is extremely disruptive,
masking the echolocation clicks the whales use to communicate and hunt Chinook salmon. The faster
a vessel is moving the farther this noise pollution spreads. This is in part why Washington has
rules for marine vessels when around Southern Resident Killer Whales: boats must maintain a 1,000
yard buffer and 7 knot maximum speed. This dashboard shows one day of vessel movement in each
season against two decades of sighting records in Haro Strait, Boundary Pass and the San Juan
Islands, the water where a large portion of Southern Resident sightings occur. While this map
shows where boats and the whales overlap; it does not measure noise itself, since AIS records
vessel presence, type of vessel, and speed.

Target audience
I built this dashboard for people who are unaware of the impact noise pollution from boats has on Southern Resident Killer Whales. The goal is mostly to bring awareness to this issue, but it could also be particularly targeted towards boat operators in the Puget Sound. If boat owners are aware of the 7 knot rule then there is a chance they follow it and lower noise pollution from recreational marine vessels. Moreover, if people are aware of the 1000 yard rule, they would perhaps be more likely to report instances of people disobeying the rule.

Design sketch
My first sketch was a simple dashboard layout with a sidebar and map to the right. I would say I mostly kept that structure to the end. The map is definitely the main subject, but I wanted the whole dashboard to be visually appealing and also orca themed. The sidebar gives the user control of the data layers and I also included a small description explaining what the map provides the user. I also included certain charts that sit below the controls to provide a bit more information.

The one deliberate design decision I made was to limit the amount of visual color in the dashboard. Keeping it black and white was obviously good for a dashboard showing orcas, but it also had a technical advantage as well. The basemap is near-white, the sidebar and chart axes come from a four-value grey scale, and every saturated pixel is showing the user something. When the user sees color on the map or sidebar it is a piece of information. 

Data
Vessel positions come from MarineCadastre's national AIS archive: four Pacific calendar days of 2023, one per season — 18 January, 19 April, 19 July and 18 October. All four are mid-month Wednesdays, so weekday and holiday effects do not vary between them. Each Pacific day has to be assembled from two of the source's UTC files because the archive splits at UTC midnight. That is 527,900 position reports from 2,068 vessel-days in all, of which 125,456 were making way.

Whale sightings come from The Whale Museum's Orca Master record as published by NOAA Fisheries (TWM_SRKW_sightings_1990_2022): 29,562 unique Southern Resident sighting days by survey quadrant and month, 1999–2022, with transient, Northern Resident and non-orca records already removed. Critical habitat is NOAA's WhaleKiller_SouthernResidentDPS_20210802 polygon, designated 2006 and revised 2021.

Between them the sources give three geometry types: polygons for the habitat, the survey quadrants and the density grid, and points and lines for vessel positions and tracks.

Workflow
Three scripts run in order. fetch_seasons.sh downloads the eight daily national files, unzips each, hands it to filter_ais.py, filter_ais.py cuts each file to the study bounding box and converts UTC timestamps to Pacific time with zoneinfo, so a "day" on the map is a local day. process.py does the real work: it reprojects to UTM zone 10N (EPSG:32610), bins positions into 1 km cells so that cell areas are equal in metres rather than degrees, rebuilds per-vessel tracks, clips the habitat polygon, and writes GeoJSON plus a summary.json of every count the page displays. Output is delivered in EPSG:4326 and drawn in a Lambert conformal conic projection centred on the study area.

The front end is a single index.html using Mapbox GL JS for the map and D3 for four charts. The whole pipeline reduces 3.5 GB of raw AIS to 11 MB of served data.

Reflection
The useful thing I learned is that the interesting result was not the one I set out to show. I expected traffic to peak when the whales are present. It does not. July carries 46.1% of the four days' moving reports but 78.5% of the four sampled months' sighting days; January carries 12.4% of the traffic and 2.7% of the sightings. Traffic is heavy all year and the whales are concentrated into a few months, which is a sharper argument than the one I planned, and it only appeared because I sampled four seasons instead of one summer day.

The second lesson was about restraint. I built a set of small multiple maps, one per vessel class, and then deleted them, because the class filter on the main map already answered the same question and the small maps were too small to read. I also decided not to build a sightings-by-hour chart, the obvious companion to the boats-by-hour chart. The sighting source has no time of day, and even with timestamps that chart would measure when people are out looking, not when whales are present — it would peak at midday for the same reason boat traffic does, and the two curves would appear to share a rhythm that does not exist.

What went wrong
The download failed silently on the first run. I had written curl -s, which hid the fact that the server was answering with a 404 HTML page, and the script wrote that page into a .zip and handed it to unzip, which failed with a message about the wrong file entirely. The real cause took a while to find: MarineCadastre publishes no 2024 AIS before June, so January through May 2024 appear in the directory index but return 404. I probed the 2024 months, confirmed January–May were missing, moved the series to 2023, and added -f so the script fails loudly on the download rather than three steps later.

Two smaller problems. Mapbox serialises nested array properties, so my first attempt at the month filter — reading the selected month out of an array with an at expression — silently produced nothing; I now push a single flat property per month and reload the source. And Mapbox's light-v11 style draws water at almost exactly the same grey as its land, which on a map of an archipelago makes the coastline vanish, so the water is repainted at runtime.

Two things I could not fix at all. AIS carriage is required of commercial vessels but not of most small recreational boats, so the class most likely to be close to a whale is the class this data undercounts — nothing in my pipeline can recover those boats. And the sighting layer is a two-decade monthly climatology on quadrants several kilometres across, not a record of where whales were on the days I sampled. That means the map can show traffic against habitual whale water, but it cannot measure encounters and it cannot measure compliance with the 1,000-yard rule. Both limits are stated on the page, because a map that implies more precision than its data has is worse than one that admits the gap.
