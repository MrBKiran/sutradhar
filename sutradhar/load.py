"""Turn tender listings and extraction answers into Work records."""
import csv
import json
import re

from . import landmarks
from .model import make_work


def listing(path, city):
    """Read a listing CSV (tender_id, authority, title_as_listed, bid_close, source_url)."""
    newest = {}
    with open(path, encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            work = make_work(tender_id=row["tender_id"], title=row["title_as_listed"], city=city,
                             authority=row["authority"], url=row["source_url"],
                             bid_close=row["bid_close"])
            if not work.kind:
                continue
            key = " ".join(work.title.lower().split())  # re-tenders repeat the title
            old = newest.get(key)
            if old is None or str(work.bid_close or "") > str(old.bid_close or ""):
                newest[key] = work
    return list(newest.values())


def _kind(types, title):
    for wanted, kind in (("sewer", "sewer"), ("water_pipeline", "water"), ("road", "road")):
        if wanted in types:
            return kind
    return None


def _number(text):
    return int(text) if str(text).strip().isdigit() else None


def extraction(answers):
    """answers: (notice id, model answer) pairs, answers shaped by prompts/extraction_prompt.txt."""
    works = []
    for notice_id, answer in answers:
        text = re.sub(r"^\s*```(?:json)?|```\s*$", "", answer.strip())
        try:
            notice = json.loads(text)
        except json.JSONDecodeError as error:
            raise ValueError(f"notice {notice_id}: the answer is not JSON ({error})") from error
        for index, item in enumerate(notice.get("works") or [], start=1):
            title = " ".join(str(item.get(field) or "") for field in
                             ("name_english", "from_landmark", "to_landmark", "locality"))
            kind = _kind(item.get("work_types") or [], title)
            if not kind:
                continue
            work = make_work(tender_id=f"{notice_id}-{index}", title=" ".join(title.split()),
                             city=notice.get("district") or "", kind=kind,
                             authority=notice.get("department") or "",
                             ward=_number(item.get("ward") or "") or landmarks.ward(title),
                             published=notice.get("notice_date") or "",
                             bid_close=notice.get("bid_deadline") or "")
            works.append(work)
    return works
