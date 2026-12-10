# Whales and Boats — noise pollution as a potential disruptor to Southern Resident killer whales

Moses Trundle Strachan — GEOG 458 final project

An interactive dashboard showing where moving vessel traffic overlaps the water Southern
Resident killer whales actually use: Haro Strait, Boundary Pass and the San Juan Islands. Built
from one full day of AIS reporting and two decades of sighting records.

Open `index.html` through a local web server — the page fetches its data files, so opening it
straight off the filesystem will not work:

```bash
cd final-project && python3 -m http.server 8744
```

Then go to <http://127.0.0.1:8744/>.

## The question

Southern Resident killer whales numbered 76 at the July 2026 census. Washington now requires
vessels to stay 1,000 yards (914 m) away at all times. But that rule is a radius drawn around a
moving animal: it governs an encounter once it happens and says nothing about where boats and
whales are likely to meet in the first place.

This map asks the prior question. It puts the water the whales actually use and the traffic on
one screen, and lets you ask who is in that water, when, and how fast they are going.

## Study area and date

123.45° to 122.70° W, 48.25° to 48.80° N — Haro Strait, Boundary Pass, the San Juan Islands and
the eastern approach to the Strait of Juan de Fuca, for four days of 2023, one per season.
All clock times on the page
are Pacific daylight time; MarineCadastre timestamps are UTC and are converted in
`build/filter_ais.py`, which is why two UTC day files are needed to make one local day.

The area is not arbitrary, and the justification is reproducible from the sighting data shipped
with this project. Counting July sighting days per quadrant, 1999–2022:

| Area | Quadrants | July sightings | Share of Salish Sea July total |
|---|---|---|---|
| This study area | 126 | 7,758 | 81.7% |
| Haro Strait and west San Juan Island alone | 29 | 5,492 | 57.8% |
| Puget Sound (123.5–122.2° W, 47.1–48.2° N) | 94 | 68 | 0.7% |

(July sighting days, 1999–2022.)

Twenty-nine quadrants in Haro Strait hold more than half of every July sighting in the Salish
Sea. Puget Sound, over a larger area, holds under one percent. The seasonal match is as sharp:
the Haro Strait quadrants run 161 sightings in January and 5,492 in July, a 34-fold swing, and
the AIS day is the 4th of July — the peak whale month and the busiest boating day of the year in
the same water.

This matches the literature. Haro Strait is recognised as the Southern Residents' Core Summer
Area, a foraging ground for all three pods from June through October, driven by Fraser River
Chinook returning through the strait. It is also the shipping lane to Vancouver and Roberts
Bank, so deep-draft commercial traffic is funnelled through the same narrow channel.

A 2023 AIS day is paired with sightings through 2022 because MarineCadastre's bulk server does
not publish a 2025 day file. Nothing in the comparison depends on the years matching: the
sighting layer is a two-decade seasonal climatology, not a same-day record.

## Data

**Vessel positions.** MarineCadastre daily AIS,
<https://coast.noaa.gov/htdata/CMSP/AISDataHandler/2023/>. Four Pacific days, each a mid-month
Wednesday so weekday and holiday effects do not vary between them: **18 January, 19 April,
19 July and 18 October 2023**. 2023 rather than 2024 because MarineCadastre publishes no 2024
files before June — January to May are listed in its directory index but return 404. MarineCadastre splits its files on **UTC** midnight, so a Pacific calendar
day spans two of them: `build/filter_ais.py` reads both, converts each timestamp to
America/Los_Angeles, and keeps only reports inside the local day wanted. Hour 0 on the page is therefore
local midnight, not 17:00 the previous day.
Each pair of UTC day files holds about 19 million rows; 527,900 reports fall inside the box
across the four days, 204,201 of them on the July day from 876 vessels. The summer figures fall
inside the study box within the Pacific calendar day. Each report carries MMSI, timestamp, longitude, latitude, speed over ground, course,
heading, vessel type code, length and navigational status.

**Whale sightings.** The Whale Museum Orca Master sighting record, published by NOAA Fisheries
as `TWM_SRKW_sightings_1990_2022` (InPort item 72522). 126 of its 445 survey quadrants fall
inside the study box.

This layer is **Southern Residents only**, not all killer whales. NOAA's documented lineage
takes every Whale Museum sighting for 1999–2022, removes those marked transient, Northern
resident or "not orcas", and keeps only records whose best guess at pod or identity contains J,
K, L, SR, SRKW or SWKW. Bigg's (transient) killer whales are therefore excluded — which matters,
because Bigg's are now frequently seen in these waters and are covered by a 200-yard rule rather
than the 1,000-yard Southern Resident buffer. One caveat: the lineage also keeps records logged
only as "orca" or "orcas" with no ecotype given, so a small share may not be Residents.

The values are **unique sighting days**, not sighting events: records sharing a day, quadrant and
marine area are collapsed to one, then counted per quadrant per month across all 24 years. A
quadrant can span more than one marine area, which is why two quadrants carry July values above
the 744 days July holds over 1999–2022. This is the only sighting source that is openly downloadable without credentials; Acartia,
which carries timestamped recent sightings, requires an API key.

**Critical habitat.** NOAA Fisheries, `WhaleKiller_SouthernResidentDPS_20210802` (InPort item
66097), public domain. Designated 29 November 2006, revised 2 August 2021 (86 FR 41668). NOAA
publishes this layer as a general basemap of the designation, not as the official legal
description, and the page says so. Downloaded as GeoJSON from the agency feature service and
clipped to the study box: 1,712 km² of designated habitat falls inside the extent. Note that
the designation stops at the international boundary, which runs down the middle of Haro Strait,
so roughly half the channel the whales use is Canadian water and carries no US designation.

The habitat polygon is clipped to the study box.

## Processing

`build/process.py` (Python, shapely + pyproj) does all of the aggregation ahead of time, so the
page does no analysis at run time and needs no server beyond a static file host.

1. Clip the habitat multipolygon to the study box and measure its area in UTM zone 10N. Clip the
   sighting quadrants to the same box, carrying their monthly counts.
2. Walk every vessel track. Project each report from EPSG:4326 to **EPSG:32610 (UTM zone 10N)**
   so that cells are a true 1,000 m on a side, and bin it into a 1 km grid.
3. For each cell, accumulate: total reports, reports per vessel class, a 24-hour series per
   class, the same two counts restricted to reports above 1 knot, mean speed over ground, and
   whether the cell centre falls inside designated habitat.
4. Simplify each vessel's path to 250 m in projected space and keep the tracks longer than 2 km.
5. Take each vessel's position nearest the middle of every hour, within 25 minutes, for the
   hourly snapshot layer.
6. Write everything back out in EPSG:4326.

Outputs in `data/`:

| file | geometry | what it is |
|---|---|---|
| `grid.geojson` | polygon | 2,321 one-kilometre cells, 1,386 of them inside habitat |
| `habitat.geojson` | polygon | designated critical habitat, clipped |
| `sightings.geojson` | polygon | 126 survey quadrants, unique SRKW sighting days per month |
| `tracks.geojson` | line | 486 simplified vessel tracks |
| `positions.geojson` | point | 4,455 hourly vessel positions |
| `summary.json` | — | totals, hourly series, speed histogram, per-class sighting overlap |

The speed histogram is built from moving reports only, in two-knot bins from 1 knot up, so it
describes exactly the traffic the map draws. It is marked at 7 knots, the speed limit Washington
applies to vessels inside the 1,000-yard buffer: 56.4% of the day's moving reports are at or
above that speed.

Rerun with:

```bash
bash build/fetch_seasons.sh      # downloads, filters and cleans up, one season at a time
bash build/build_seasons.sh     # processes each season into data/<season>/
python3 -I build/process.py dl/ais_haro.json dl/srkw_ch.geojson dl/twm_quads.geojson data
```

## Vessel classes

AIS vessel type codes, grouped into five: **cargo & tanker** (70–89), **passenger** (60–69, which
is where the state ferries sit), **tug & tow** (31, 32, 52), **recreational** (36 sailing,
37 pleasure craft), and **other & unknown** (everything else, including fishing, military and
reports with no type code).

## Reading the map

The grid is drawn one of two ways. **Density** smooths the cell counts into a continuous
surface, weighted on log10 because reporting is heavily skewed — a median cell holds 13 reports
and the busiest holds 29,417, so a linear weight would flatten every corridor against the
marinas. The cells are still there underneath at zero opacity, so hovering and clicking return
that square kilometre's own numbers. **Grid cells** draws them as classed squares instead:
exact, but a mosaic at this scale. Busiest class always draws cells, since a density surface
cannot carry a nominal scheme.

Within either, the grid shows one of two things. **Traffic intensity** is a sequential ramp on a count — a
five-class scheme on an interval measure, darker meaning more reporting in that square
kilometre. **Busiest class** is a categorical scheme on a nominal value — which class reports
most in a cell, with no claim about how much. The habitat boundary is drawn as a dashed hairline
in the same ink as the interface, never as a fill, so that it reads as a boundary and not as a
quantity. Basemap water is retinted, because light-v11 paints it at one percent saturation,
and every data layer sits beneath the basemap's labels; cell opacity rises with the count, so
the shape of the channel reads through the quiet water. The five class colours are drawn from a colour-blind-safe set and are the only
saturated colour on the page apart from the ramp.

The two quantities on the map are split by colour temperature, not only hue: whale sighting
quadrants run warm, sand to ochre, and boat traffic runs cool, pale to deep blue. Where they
overlap the eye reads two layers rather than one blended one, which matters because the whole
argument of the map is in that overlap. Sightings sit underneath at lower opacity, since they
are the coarse background condition; traffic sits on top, since it is the measured quantity.
Chart and section labels name their subject — "Boat traffic by hour", "Whales — July sighting
days" — so no number on the page is ambiguous about which animal or vessel it counts.

Restricting to vessels making way matters more than it looks. 79.2% of the day's reports come
from vessels under 1 knot — boats at anchor, at a dock or on a buoy, transmitting all day.
Counting those, the map is mostly a map of moorage. On moving reports only it becomes a map of
traffic in the sense a whale would experience it.

## What the day shows

- **89.7%** of the July day's 57,844 moving-vessel reports fall in quadrants where Southern Residents
  have been seen in July, and **16.6%** fall in core quadrants of 100 July sighting days or more.
- **Cargo and tankers are the most confined of all: 98.7%** of their moving reports are in
  sighted water, against 88.3% for recreational vessels. Deep-draft traffic cannot leave the
  channel, and the channel is the foraging ground.
- Critical habitat is the weaker frame here, and the map says so. Only 59.9% of moving reports
  fall inside the designation, and a minority of cargo and tanker reports — not because the
  ships avoid whale water, but because the designation stops at the international boundary
  halfway across Haro Strait while the shipping lane does not.
- Recreational vessels file the bulk of the 204,201 July reports and 32,724 of the moving ones.
  Cargo and tankers file far fewer, 3,114 of them moving — a small share of the record from
  the vessels that make the most noise.
- In local time the day reads properly: quietest at 06:00 with 6,132 reports, building from 09:00
  to a peak of 10,185 at 11:00, then tapering with a late bump at 23:00 that looks like
  Independence Day evening traffic.
- The busiest cells sit in Haro Strait and the Boundary Pass approach, in quadrants that are also
  among the most-sighted water in the Salish Sea.

## Why only moving vessels

The map counts only reports where speed over ground is above 1 knot: 57,844 of the July day's
204,201. A boat tied up at a dock makes no wake, no engine noise and no strike risk, so counting
it maps marinas rather than the traffic a whale actually meets. The difference is not marginal. An
earlier Puget Sound build of this project found a single cell holding 29,417 reports from 132
vessels, almost all of them named recreational boats of 10 to 20 m sitting in their slips at
Elliott Bay Marina on the Fourth of July; only 1.8 percent of that cell's reports were above 1
knot, and 62 of its 132 vessels never moved at all. Counting those reports maps parking, not
exposure.

## What a report is

A report is one AIS position message, not one vessel, and the rate is not constant. The median
gap between a vessel's messages in this file is 180 seconds — the standard rate for a boat at
anchor or moored — falling to about 70 seconds under way. A vessel tied up all day therefore
files around 480 messages from a single square kilometre, while a ship crossing that same
kilometre at 15 knots files two or three. Report counts therefore
measure vessel-time in a cell, not vessel numbers.

So a large cell count is a crowd, not an individual. The busiest cell here holds 381 moving
reports from 55 distinct vessels. Every cell reports its own distinct-vessel count in the popup
and the sidebar, alongside the July sighting count of the quadrant it sits in.

## Whale seasonality, and why boats have none

The sighting layer carries a count for every month, so the whale layer can be repainted to any
month: click a bar in the monthly chart and the quadrants, legend and popups follow. Across the
study area 79.7% of sighting days fall between June and September, peaking in July with 7,758
against January's 265 — a thirty-fold seasonal swing that is real ecology, driven by Fraser
River Chinook returning through the strait.

The boat layer samples the same four seasons, one day each, so the comparison runs both ways.
Moving reports go 15,495 in January, 27,270 in April, 57,844 in July and 24,847 in October — a
3.7-fold swing against the whales' thirty-fold one. Put as shares, July carries **78.5%** of the
four months' sighting days but only **46.1%** of the four days' traffic, and January **2.7%**
against **12.4%**. Traffic is present all year; the whales are concentrated.

One sampled day per season describes that day well and a season only roughly.

There is deliberately no sightings-by-hour chart. The source has no time of day — records were
deduplicated to one per day before publication — and even with timestamps the chart would
measure observer effort rather than whale presence, peaking at midday for the same reason the
boat traffic does.

## Limits

**This does not measure compliance with the 1,000-yard rule, and cannot.** The rule is a
distance from an animal at a moment. Testing it needs whale positions and vessel positions at
the same minute. The sighting layer is a two-decade monthly climatology on survey quadrants,
several kilometres across, so the overlap it shows is between traffic and *habitual* whale
water, not between a boat and a whale. The 1,000-yard buffer on the map is drawn to true scale
as a size reference, not as a measured violation. Acartia carries timestamped recent sightings
and would support a real proximity analysis, but it requires an API key.

Sightings are effort-biased. Quadrants near Lime Kiln, the San Juan shoreline and the ferry
routes are watched far more closely than mid-channel water, so some of the sighting gradient is
a map of observers rather than of whales.

A 2023 study found Southern Resident occupancy of the core summer area has fallen by more than
75% over seventeen years as Fraser Chinook returns declined, pushing the whales to forage
elsewhere. The 1999–2022 average therefore overstates present-day use of Haro Strait.

AIS carriage is required of commercial vessels but not of most small recreational boats, so the
class most likely to be close to a whale is the class this data undercounts. One summer day is
not a season. The habitat layer is
NOAA's public basemap of the designation, not its legal text, and it stops at the international
boundary while the whales and the shipping lane do not.

## Built with

Mapbox GL JS v3.9.0 and D3 v7.9.0. Beyond what the labs covered, the page uses a **heatmap
layer** fed by cell centroids with a log-weighted `heatmap-weight`, drawn over an invisible but
still hit-testable fill so interaction survives the switch; a **Lambert
conformal conic projection** with standard parallels at 48.33° and 48.72° N, set at construction
and switchable to a globe at run time with `setProjection`; **`setFeatureState`** for hover and
pinned-cell styling without refiltering the source; an SDF icon generated into a canvas at load
and placed along the tracks with `symbol-placement: 'line'` to show direction of travel; an
animated `line-dasharray` that runs only while a single class is shown; and a true-scale
1,000-yard ring generated on demand so the legal buffer has a size on the map. A metric and an
imperial `ScaleControl` run together, and the legend reports the approximate scale denominator at
the map centre, recomputed on every zoom and pan.

Events wired up: hover over a cell (feature state and a pointer popup), click to pin a cell
(drives both charts, and the monthly chart switches to that cell's own survey quadrant), click
on empty water to clear, click a column in the hour chart to jump the map to that hour, click a
bar in the monthly chart to repaint the whale layer to that month, click a class to show or hide
it, and zoom or pan to update the scale note.
