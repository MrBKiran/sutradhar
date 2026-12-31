"""Pair road works with sewer and water-line works that may dig them up."""
from collections import Counter
from dataclasses import dataclass

LINE_KINDS = {"sewer", "water"}
LEVELS = ["same address", "overlapping house numbers", "same named place"]
PRIORITIES = ["high", "medium", "low"]
MAX_GAP_DAYS = 548  # about 18 months
AREA_NAME_COUNT = 6  # a place named by this many works in one ward is the area, not a lane


@dataclass
class Hit:
    pipe: object
    level: str
    order: str
    gap_days: int | None
    shared: list


@dataclass
class Conflict:
    road: object
    hits: list
    priority: str
    order: str


def _area_names(works):
    counts = Counter((w.ward, key) for w in works if w.ward is not None for key in w.place_names)
    return {pair for pair, count in counts.items() if count >= AREA_NAME_COUNT}


def house_ranges(houses):
    """{block: [lowest, highest]} house number named, for example {"117/L": [110, 352]}."""
    spans = {}
    for block, number in houses:
        low, high = spans.get(block, (number, number))
        spans[block] = [min(low, number), max(high, number)]
    return spans


def _evidence(road, pipe, area_names):
    """Return (level, shared details) or None when the two works have nothing in common."""
    if road.city != pipe.city:
        return None
    if road.ward is not None and pipe.ward is not None and road.ward != pipe.ward:
        return None
    wards_known = road.ward is not None and pipe.ward is not None
    same = road.houses & pipe.houses
    if same:
        return "same address", [f"{block}/{number:02d}" for block, number in sorted(same)]
    if not wards_known:
        return None
    road_spans, pipe_spans = house_ranges(road.houses), house_ranges(pipe.houses)
    crossing = []
    for block in sorted(road_spans.keys() & pipe_spans.keys()):
        (low_a, high_a), (low_b, high_b) = road_spans[block], pipe_spans[block]
        if low_a <= high_b and low_b <= high_a:
            low, high = max(low_a, low_b), min(high_a, high_b)
            crossing.append(f"{block}/{low:02d}" if low == high else f"{block}/{low:02d} to {high:02d}")
    if crossing:
        return "overlapping house numbers", crossing
    names = [road.place_names[key] for key in sorted(road.place_names.keys() & pipe.place_names.keys())
             if (road.ward, key) not in area_names]
    if names:
        return "same named place", names
    return None


def _order(road, pipe):
    if road.published and pipe.published:
        road_date, pipe_date = road.published, pipe.published
    else:
        road_date, pipe_date = road.bid_close, pipe.bid_close
    if not (road_date and pipe_date):
        return "unknown", None
    gap = (pipe_date - road_date).days
    if gap > 0:
        return "road first", gap
    return ("line first" if gap < 0 else "same day"), gap


def _priority(level, order):
    strong = level != "same named place"
    if order == "road first":
        return "high" if strong else "medium"
    return "medium" if strong else "low"


def _rank(hit):
    return (PRIORITIES.index(_priority(hit.level, hit.order)), LEVELS.index(hit.level),
            abs(hit.gap_days) if hit.gap_days is not None else MAX_GAP_DAYS)


def find_conflicts(works):
    """One Conflict per road work that shares evidence with at least one line work."""
    area_names = _area_names(works)
    roads = [w for w in works if w.kind == "road"]
    pipes = [w for w in works if w.kind in LINE_KINDS]
    conflicts = []
    for road in roads:
        hits = []
        for pipe in pipes:
            evidence = _evidence(road, pipe, area_names)
            if not evidence:
                continue
            order, gap = _order(road, pipe)
            if gap is not None and abs(gap) > MAX_GAP_DAYS:
                continue
            hits.append(Hit(pipe, evidence[0], order, gap, evidence[1]))
        if hits:
            hits.sort(key=_rank)
            best = hits[0]
            conflicts.append(Conflict(road, hits, _priority(best.level, best.order), best.order))
    return sorted(conflicts, key=lambda c: _rank(c.hits[0]))
