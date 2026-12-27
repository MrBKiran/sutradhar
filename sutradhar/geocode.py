"""Place works on the map at locality level, using OpenStreetMap's Nominatim with a cache.

Only locality names are ever sent. Tender titles often name residents' houses; those are
never looked up or pinned.
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

SEARCH = "https://nominatim.openstreetmap.org/search"
LOCALITY_SUFFIXES = {"nagar", "purva", "vihar", "colony", "basti", "ganj", "state", "puram",
                     "hata", "bagiya"}
KANPUR_BOX = (26.2, 26.7, 80.1, 80.6)  # south, north, west, east


# Well-known areas that titles name without a "Nagar" or "Ganj" ending, by spelling.
AREAS = {"kakadev": "Kakadeo", "kakadeo": "Kakadeo", "colonel ganj": "Colonelganj",
         "generalganj": "Generalganj", "gwaltoli": "Gwaltoli", "sisamau": "Sisamau"}
PLACE_LIKE = {"place", "highway", "railway", "boundary", "landuse"}


def locality_queries(conflict):
    """Search strings for the localities the two works name, most specific first."""
    road, pipe = conflict.road, conflict.hits[0].pipe
    shared = sorted(road.place_names.keys() & pipe.place_names.keys())
    queries = []
    for key in shared + sorted(road.place_names) + sorted(pipe.place_names):
        if key.split()[-1] in LOCALITY_SUFFIXES:
            queries.append(f"{road.place_names.get(key) or pipe.place_names[key]}, {road.city}")
    text = f"{road.title} {pipe.title}".lower()
    queries += [f"{area}, {road.city}" for spelling, area in AREAS.items() if spelling in text]
    return list(dict.fromkeys(queries))


def pick(results, name):
    """The first result that is a place, road or station carrying the whole locality name."""
    wanted = set(name.lower().split())
    for item in results:
        found = item.get("name") or ""
        if item.get("category") in PLACE_LIKE and wanted <= set(found.lower().split()):
            return {"lat": float(item["lat"]), "lon": float(item["lon"]), "matched": found,
                    "display_name": item.get("display_name", found)}
    return None


def nominatim(query):
    url = SEARCH + "?" + urllib.parse.urlencode(
        {"q": query, "format": "jsonv2", "limit": 5, "viewbox": "80.1,26.7,80.45,26.2",
         "bounded": 1})
    request = urllib.request.Request(url, headers={"User-Agent": "sutradhar-hackathon/0.1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return pick(json.load(response), query.rsplit(",", 1)[0])


class Geocoder:
    def __init__(self, cache_path, fetch=None, pause=1.1):
        self.path = Path(cache_path)
        self.fetch = fetch
        self.pause = pause  # Nominatim allows one request a second
        self.cache = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def lookup(self, query):
        if query not in self.cache:
            if self.fetch is None:
                return None
            self.cache[query] = self.fetch(query)
            self.path.write_text(json.dumps(self.cache, indent=1, ensure_ascii=False),
                                 encoding="utf-8")
            time.sleep(self.pause)
        point = self.cache[query]
        if not point:
            return None
        south, north, west, east = KANPUR_BOX
        inside = south <= point["lat"] <= north and west <= point["lon"] <= east
        return point if inside else None
