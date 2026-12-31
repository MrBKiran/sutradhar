# SUTRADHAR

**Find the roads that are about to be dug up twice.** SUTRADHAR reads government tender notices and
flags where a road and a sewer or water line are being tendered for the same stretch, so the two can
be put in the right order.

[![Tests](https://github.com/MrBKiran/sutradhar/actions/workflows/tests.yml/badge.svg)](https://github.com/MrBKiran/sutradhar/actions/workflows/tests.yml)

**Live site:** [mrbkiran.github.io/sutradhar](https://mrbkiran.github.io/sutradhar/)
(or go straight to the [dashboard](https://mrbkiran.github.io/sutradhar/dashboard.html))

Built for Hack Uttar Pradesh 2026, Spatial Web and Smart Civic Infrastructure.

![Home page: the strongest case drawn as a cross-section of the street](docs/home.jpg)

## The problem

A city body tenders a new road. A water utility tenders a sewer line under the same houses. Each
notice is published on its own and nobody lines them up. If the road is laid first, it is cut open
for the pipe: the money is spent twice and residents live with a broken road again.

The information to prevent this is public, but hard to use. Locations are ward numbers, house
numbers and landmarks rather than coordinates, titles mix English with Hindi written in Latin
letters, and hundreds of small works are tendered across a city.

## What it does

- **Reads** ward, house numbers, named places and work type out of each tender title.
- **Matches** road works with sewer and water-line works, and says what evidence they share.
- **Ranks** each match High, Medium or Low from the evidence and which was tendered first.
- **Shows** both notices side by side, with links to their sources and a suggested next step.
- **Records** an officer's verdict and exports the matches as CSV.

| Dashboard view | Use it to |
| --- | --- |
| Map | See roughly where matches fall, by block, neighbourhood or ward |
| Timeline | See which work was tendered first, and by how much |
| Wards | Find the wards where two departments most need to talk |

![Dashboard: matched works, map and the evidence for one match](dashboard/img/evidence.jpg)
![Timeline view](dashboard/img/timeline.jpg)
![Wards view](dashboard/img/wards.jpg)

## What it found in Kanpur

From 1,380 tender listings, SUTRADHAR picked out 900 road and line works. 26 road works share
evidence with a line work, and 7 of those are High or Medium priority (`reports/conflicts.md`).

The strongest one, in ward 30, Naveen Nagar:

| | Road | Sewer line |
| --- | --- | --- |
| Where | 117/L/220 to 117/L/225 | 117/L/352 to 117/L/110 |
| Published | 12 October 2026 | 28 October 2026 |
| Bids closed | 21 October 2026 | 3 November 2026 |

The road was tendered first and the sewer line, over the same run of house numbers, 16 days later.
**This is a likely clash on paper, not a confirmed one.** House numbers in Kanpur do not always run
in order along a street, the sewer work is only 60 m long, and tenders do not say when work happens.
It needs a site check.

## Architecture

```mermaid
flowchart LR
  A["Tender listings<br/>(CSV, tenderkart.in)"] --> L["load.py<br/>read rows, drop re-tenders"]
  B["UP information portal<br/>(notice PDFs)"] -. "collect.py<br/>not run live" .-> P["PDF extraction<br/>prompts/extraction_prompt.txt"]
  P -. "one-off run,<br/>not in the build" .-> L
  L --> R["landmarks.py<br/>ward, house numbers,<br/>places, work type"]
  R --> M["match.py<br/>evidence, order, priority"]
  M --> G["wardmap.py<br/>place names on the city's ward map"]
  G --> O["build.py"]
  O --> J["dashboard/data.js"]
  O --> Q["reports/conflicts.md"]
  J --> W["Static site on GitHub Pages<br/>home page and dashboard"]
  W --> V["Verdicts in the browser<br/>CSV export"]
```

The pipeline is plain Python with no third-party packages. The site is static HTML, CSS and
JavaScript with no build step, so it can be hosted anywhere.

| Stage | Code | State |
| --- | --- | --- |
| Collect notices from the UP information portal | `sutradhar/collect.py` | Tested against a saved answer format, not run live |
| Read scanned or Hindi PDFs into works | `prompts/extraction_prompt.txt`, `load.extraction` | Run once on Adaption: 42 Lucknow notices gave 187 works (answers not in this repository) |
| Read ward, house numbers and places from titles | `sutradhar/landmarks.py` | Built |
| Place on the map by block, neighbourhood or ward | `sutradhar/wardmap.py`, `data/ward_map.json` | Built; 25 of the 26 matches placed |
| Look up other localities on OpenStreetMap | `sutradhar/geocode.py` | Built as a fallback; OpenStreetMap knows few Kanpur localities |
| Match road works with line works | `sutradhar/match.py` | Built |
| Home page and dashboard | `dashboard/` | Built |

## Run it

Needs Python 3.10 or newer. No packages to install.

```
git clone https://github.com/MrBKiran/sutradhar
cd sutradhar
python -m sutradhar serve      # then open http://localhost:8000
python -m sutradhar build      # rebuild dashboard/data.js and reports/conflicts.md
python -m sutradhar geocode    # build, looking up new locality names online
python -m unittest             # tests
```

Use `serve` rather than opening the HTML files directly: OpenStreetMap does not send map tiles to
pages opened from a file.

Pushing to `main` publishes `dashboard/` to GitHub Pages. Tests run on every push and pull request.

```
sutradhar/    the pipeline (collect, load, landmarks, match, wardmap, geocode, build)
dashboard/    home page (index.html), dashboard (dashboard.html) and their assets
data/         tender listings, checked details, ward-map places and the geocoding cache
prompts/      the PDF extraction prompt
reports/      the written conflict report
tests/        unit tests
```

## Matching rules

A road work and a line work in the same city and ward are matched on, strongest first:

1. **same address**: both name the same house number
2. **overlapping house numbers**: their house-number ranges in one block cross
3. **same named place**: both name the same place, unless that name is used all over the ward

If one notice does not state a ward, only the same address counts. Works more than 18 months apart
are ignored. Order comes from publish dates where both are known, otherwise closing dates.

| Evidence | Road tendered first | Any other order |
| --- | --- | --- |
| Same address or overlapping numbers | High | Medium |
| Same named place | Medium | Low |

## How matches are placed on the map

Tender notices give no coordinates, and OpenStreetMap knows few Kanpur localities. The city's own
[2017 ward map](https://kmc.up.nic.in/images/Kanpur_City_Map_2017.pdf) prints most of them, so
SUTRADHAR uses that. The map is a drawing without coordinates, so `sutradhar/wardmap.py` lines it up
with OpenStreetMap through 11 road crossings and corners that can be seen on both. Leaving each one
out in turn, the fit finds it again to within 70 m (root mean square 43 m).

That is the error of the fit, not of a point. A point marks where the map prints a name, so it is
only as exact as the name:

| Shown as | Matches | What the point marks |
| --- | --- | --- |
| Block | 5 | A named block, such as Shyam Nagar Block E |
| Neighbourhood | 16 | A locality, such as Harbans Mohal |
| Ward | 4 | A whole ward, where the map names nothing smaller that fits |

15 of the localities also have a position on Wikimapia, in the India Post directory or on Mappls,
and the points agree with it to within 600 m. Positions were read off the map by hand and are listed
in `data/ward_map.json`.

Shatabdi Nagar (ward 50) stays off the map, because the ward map names only its gate.

## Data sources

- `data/kanpur_jalkal_listing.csv` (580 tenders) and `data/kanpur_kmc_listing.csv` (800, the most
  recent the listing showed) were taken on 28 December 2026 from
  [tenderkart.in](https://tenderkart.in), a third-party site, not the official portal. Each row
  links to its source. They are historical, not live.
- `data/kanpur_details.csv`: publish date and status for four tenders, read from their own pages.
- `data/lucknow_tender_urls.txt`: 42 notices on
  [upidadv.up.gov.in](https://upidadv.up.gov.in/home/tenders).
- Tender titles often name residents' houses as landmarks. They are printed in public notices.
  SUTRADHAR never looks them up on a map.

## Limits

- Title text only. It does not know the shape or length of a street.
- Tender dates are not work dates.
- Map points are approximate. They mark a block, neighbourhood or ward, never a street or a house.
- No accuracy figure yet: the matches have not been checked on the ground.

## Roadmap

**Data pipeline**
- Collect from the official UP portal on a schedule, replacing the dated third-party snapshot.
- Make PDF extraction a repeatable step of the build instead of a one-off run.

**Matching accuracy**
- Match on street-segment geometry, not only house-number overlap.
- Feed "Real clash" and "Not a clash" verdicts back to measure precision. Today they stay in one
  browser and its CSV exports.
- Check flagged cases on site and publish accuracy figures.

**Infrastructure**
- A backend and database once data updates continuously, instead of a rebuilt `data.js`.
- Ward and street shapes as map data, to place works along a street instead of at a printed name.
- Monitoring, so a broken collection run is noticed.

**Product**
- Notify the responsible department when a High match appears.
- More cities. The matching rules are not tied to Kanpur; the work is collecting each city's data.
- Sign-in and roles if departments record decisions in it. Today it is public and read-only.

## Third-party software and services

- [Leaflet](https://leafletjs.com) 1.9.4, BSD-2-Clause, in `dashboard/vendor/`
- [Barlow](https://github.com/jpt/barlow) typeface, SIL Open Font License, in `dashboard/vendor/fonts/`
- Map data and tiles © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors;
  place lookup by [Nominatim](https://nominatim.org)
- Place names from the [Kanpur Nagar Nigam ward map, 2017](https://kmc.up.nic.in/images/Kanpur_City_Map_2017.pdf)
- [Adaption](https://adaptionlabs.ai) for reading PDFs
