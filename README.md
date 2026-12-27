# SUTRADHAR

Warns when a road is likely to be dug up again for a sewer or water line, by reading government
tender notices. Built for Hack Uttar Pradesh 2026 (Spatial Web and Smart Civic Infrastructure).

## Run it

Needs Python 3.10 or newer. No packages to install.

```
python -m sutradhar serve      # then open http://localhost:8000
python -m sutradhar build      # rebuild dashboard/data.js and reports/conflicts.md
python -m unittest             # tests
```

Use `serve` rather than opening `index.html` directly: OpenStreetMap does not send map tiles to
pages opened from a file.

## What it found in Kanpur

900 road and line works read from tender titles; 26 road works share evidence with a sewer or
water-line work (`reports/conflicts.md`).

The strongest one, in ward 30, Naveen Nagar:

| | Road | Sewer line |
| --- | --- | --- |
| Where | 117/L/220 to 117/L/225 | 117/L/352 to 117/L/110 |
| Published | 12 October 2026 | 28 October 2026 |
| Bids closed | 21 October 2026 | 3 November 2026 |

The road was tendered first and the sewer line, over the same run of house numbers, 16 days
later. **This is a likely clash on paper, not a confirmed one.** House numbers in Kanpur do not
always run in order along a street, the sewer work is only 60 m long, and tenders do not say when
work happens. It needs a site check.

## How it works

| Stage | Code | State |
| --- | --- | --- |
| Collect notices from the UP information portal | `sutradhar/collect.py` | Tested against a saved answer format, not run live from the build machine |
| Read scanned or Hindi PDFs into works | `prompts/extraction_prompt.txt`, `load.extraction` | Run once on Adaption: 42 Lucknow notices gave 187 works (answers not in this repository) |
| Read ward, house numbers and places from titles | `sutradhar/landmarks.py` | Built |
| Place on the map, locality level | `sutradhar/geocode.py` | Built; OpenStreetMap knows few Kanpur localities |
| Match road works with line works | `sutradhar/match.py` | Built |
| Dashboard with evidence and verdicts | `dashboard/` | Built |

## Matching rules

A road work and a line work in the same city and ward are matched on, strongest first:

1. **same address**: both name the same house number
2. **overlapping house numbers**: their house-number ranges in one block cross
3. **same named place**: both name the same place, unless that name is used all over the ward

If one notice does not state a ward, only the same address counts. Works more than 18 months
apart are ignored.

Order comes from publish dates where both are known, otherwise closing dates. **High**: road first
on the same address or numbers. **Medium**: any other order on the same address or numbers, or
road first at the same named place. **Low**: the rest.

## Limits

- Title text only. It does not know the shape or length of a street.
- Tender dates are not work dates.
- Map points are approximate, and most matches have none.
- No accuracy figure yet: the matches have not been checked on the ground.

## Data

- `data/kanpur_jalkal_listing.csv` (580 tenders) and `data/kanpur_kmc_listing.csv` (800, the most
  recent the listing showed) were taken on 28 December 2026 from
  [tenderkart.in](https://tenderkart.in), a third-party site, not the official portal. Each row
  links to its source. They are historical, not live.
- `data/kanpur_details.csv`: publish date and status for four tenders, read from their own pages.
- `data/lucknow_tender_urls.txt`: 42 notices on [upidadv.up.gov.in](https://upidadv.up.gov.in/home/tenders).
- Tender titles often name residents' houses as landmarks. They are printed in public notices.
  SUTRADHAR never looks them up on a map.

## Third-party software and services

- [Leaflet](https://leafletjs.com) 1.9.4, BSD-2-Clause, in `dashboard/vendor/`
- Map data and tiles © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors;
  place lookup by [Nominatim](https://nominatim.org)
- [Adaption](https://adaptionlabs.ai) for reading PDFs
