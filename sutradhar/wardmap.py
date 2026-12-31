"""Place works using the place names printed on the city's own ward map.

The map is a drawing without coordinates. data/ward_map.json lists road crossings that can be seen
both on it and on OpenStreetMap; a least-squares fit through them turns a position on the sheet into
latitude and longitude. The same file lists where the map prints each place name we need.
A point therefore marks a printed name, never a street or a house.
"""
import json
import re
from pathlib import Path


def _solve(rows, values):
    """Solve a small set of linear equations by elimination."""
    table = [list(row) + [value] for row, value in zip(rows, values)]
    size = len(table)
    for i in range(size):
        best = max(range(i, size), key=lambda r: abs(table[r][i]))
        table[i], table[best] = table[best], table[i]
        for r in range(size):
            if r != i:
                factor = table[r][i] / table[i][i]
                table[r] = [a - factor * b for a, b in zip(table[r], table[i])]
    return [table[i][size] / table[i][i] for i in range(size)]


def fit(control_points):
    """Return a function from a position on the sheet to (lat, lon)."""
    def terms(x, y):
        return 1.0, x / 1000, y / 1000

    rows = [terms(p["x"], p["y"]) for p in control_points]
    normal = [[sum(r[a] * r[b] for r in rows) for b in range(3)] for a in range(3)]
    lat, lon = (_solve(normal, [sum(r[a] * p[axis] for r, p in zip(rows, control_points))
                                for a in range(3)]) for axis in ("lat", "lon"))

    def place(x, y):
        return (sum(k * t for k, t in zip(lat, terms(x, y))),
                sum(k * t for k, t in zip(lon, terms(x, y))))
    return place


def _plain(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


class WardMap:
    def __init__(self, path):
        sheet = json.loads(Path(path).read_text(encoding="utf-8"))
        self.places = sheet["places"]
        self.to_lat_lon = fit(sheet["control_points"])

    def lookup(self, ward, title):
        """The point for the first listed place in this ward that the title names."""
        words = f" {_plain(title)} "
        for row in self.places:
            if row["ward"] == ward and f" {row['named']} " in words:
                lat, lon = self.to_lat_lon(row["x"], row["y"])
                # Four decimals is about 10 metres, already finer than a printed name.
                return {"lat": round(lat, 4), "lon": round(lon, 4), "matched": row["label"],
                        "precision": row["precision"]}
        return None
