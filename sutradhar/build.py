"""Build the dashboard data and the written report from the tender files."""
import csv
import datetime as dt
import json
from pathlib import Path

from . import geocode, load, match

LISTINGS = ["kanpur_jalkal_listing.csv", "kanpur_kmc_listing.csv"]
NOTE = ("Tender listings from tenderkart.in, a third-party site, not the official portal. "
        "Historical, not live. A match means two notices name the same place; nothing here is "
        "checked on the ground.")


def apply_details(works, path):
    """Add publish dates and status that were checked on a tender's own page."""
    with open(path, encoding="utf-8") as handle:
        details = {row["tender_id"]: row for row in csv.DictReader(handle)}
    for work in works:
        row = details.get(work.tender_id)
        if row:
            work.published = dt.date.fromisoformat(row["published"]) if row["published"] else None
            work.status = row["status"]
    return works


def read_works(data_folder):
    folder = Path(data_folder)
    works = []
    for name in LISTINGS:
        works += load.listing(folder / name, city="Kanpur")
    return apply_details(works, folder / "kanpur_details.csv")


def count_listed(data_folder):
    """Rows in the listing files, before anything is filtered out."""
    total = 0
    for name in LISTINGS:
        with open(Path(data_folder) / name, encoding="utf-8") as handle:
            total += sum(1 for _ in csv.DictReader(handle))
    return total


def _notice(work):
    return {"title": work.title, "kind": work.kind, "authority": work.authority,
            "url": work.url if work.url.startswith("https://") else "",
            "published": str(work.published or ""), "bid_close": str(work.bid_close or ""),
            "status": work.status, "houses": match.house_ranges(work.houses)}


def _ward(conflict):
    return next((w for w in [conflict.road.ward] + [h.pipe.ward for h in conflict.hits] if w), None)


def _point(conflict, places, ward_map):
    """The place the road notice names, or else the line notice: from the city's ward map first,
    then from OpenStreetMap."""
    for title in (conflict.road.title, conflict.hits[0].pipe.title) if ward_map else ():
        point = ward_map.lookup(_ward(conflict), title)
        if point:
            return point
    for query in geocode.locality_queries(conflict):
        point = places.lookup(query)
        if point:
            return point
    return None


def _wards(works, conflicts):
    """Road and line works per ward, busiest for coordination first."""
    wards = {}
    for work in works:
        if work.ward is None:
            continue
        row = wards.setdefault(work.ward, {"ward": work.ward, "locality": "", "roads": 0,
                                           "lines": 0, "conflicts": 0, "strong": 0})
        row["roads"] += work.kind == "road"
        row["lines"] += work.kind in match.LINE_KINDS
    for conflict in conflicts:
        row = wards.get(conflict["ward"])
        if row:
            row["conflicts"] += 1
            row["strong"] += conflict["priority"] != "low"
            row["locality"] = row["locality"] or conflict["locality"]
    return sorted(wards.values(), key=lambda w: (-w["strong"], -w["conflicts"],
                                                 -min(w["roads"], w["lines"]), w["ward"]))


def data(works, places, listed=None, ward_map=None):
    conflicts = []
    for conflict in match.find_conflicts(works):
        best = conflict.hits[0]
        lines = [dict(_notice(hit.pipe), level=hit.level, order=hit.order, gap_days=hit.gap_days,
                      shared=hit.shared) for hit in conflict.hits]
        queries = geocode.locality_queries(conflict)
        conflicts.append({
            "locality": queries[0].rsplit(",", 1)[0] if queries else "",
            "id": conflict.road.tender_id, "priority": conflict.priority,
            "order": conflict.order, "level": best.level, "shared": best.shared,
            "ward": _ward(conflict),
            "places": sorted({*conflict.road.place_names.values(), *best.pipe.place_names.values()}),
            "point": _point(conflict, places, ward_map), "road": _notice(conflict.road), "lines": lines})
    counts = {"listed": len(works) if listed is None else listed,
              "works": len(works), "roads": sum(w.kind == "road" for w in works),
              "lines": sum(w.kind in match.LINE_KINDS for w in works),
              "conflicts": len(conflicts), "placed": sum(1 for c in conflicts if c["point"])}
    return {"city": "Kanpur", "note": NOTE, "counts": counts, "conflicts": conflicts,
            "wards": _wards(works, conflicts)}


def write_js(payload, path):
    """A script, not a .json file, so the page also opens without a server."""
    Path(path).write_text("window.SUTRADHAR = " + json.dumps(payload, ensure_ascii=False, indent=1)
                          + ";\n", encoding="utf-8")


def write_report(payload, path):
    counts = payload["counts"]
    lines = ["# SUTRADHAR conflict report: Kanpur", "", payload["note"], "",
             f"{counts['roads']} road works and {counts['lines']} sewer or water-line works read; "
             f"{counts['conflicts']} road works share evidence with a line work.", ""]
    for c in payload["conflicts"]:
        if c["priority"] == "low":
            continue
        line = c["lines"][0]
        lines += [f"## {c['priority'].title()}: ward {c['ward'] or 'not stated'}, {c['level']} "
                  f"({', '.join(c['shared'])})",
                  f"- Road, bids close {c['road']['bid_close'] or 'unknown'}: {c['road']['title']} "
                  f"[source]({c['road']['url']})",
                  f"- {line['kind'].title()} line, bids close {line['bid_close'] or 'unknown'}: "
                  f"{line['title']} [source]({line['url']})",
                  f"- Order on paper: {c['order']}.", ""]
    low = sum(1 for c in payload["conflicts"] if c["priority"] == "low")
    lines.append(f"{low} weaker matches (same named place only) are listed in the dashboard.")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
