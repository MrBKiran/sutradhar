"""One tendered work."""
import datetime as dt
from dataclasses import dataclass

from . import landmarks


@dataclass
class Work:
    tender_id: str
    city: str
    authority: str
    title: str
    url: str
    kind: str
    ward: int | None
    houses: set
    place_names: dict
    bid_close: dt.date | None
    published: dt.date | None
    status: str = ""


def _date(text):
    return dt.date.fromisoformat(text) if text else None


def make_work(*, tender_id, title, city, authority="", url="", bid_close="", published="",
              kind=None, ward=None):
    """Build a Work from a tender title. kind and ward are read from the title if not given."""
    return Work(
        tender_id=tender_id,
        city=city,
        authority=authority,
        title=title,
        url=url,
        kind=kind or landmarks.kind(title),
        ward=ward if ward is not None else landmarks.ward(title),
        houses=landmarks.houses(title),
        place_names=landmarks.place_names(title),
        bid_close=_date(bid_close),
        published=_date(published),
    )
