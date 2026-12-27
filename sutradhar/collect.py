"""Collect tender notices from the UP information portal (upidadv.up.gov.in)."""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://upidadv.up.gov.in"
DISTRICTS = {"lucknow": 47, "kanpur": 43, "kanpur dehat": 41}
AGENT = "sutradhar-hackathon/0.1"


def _post(url, fields):
    request = urllib.request.Request(
        url, data=urllib.parse.urlencode(fields).encode(),
        headers={"User-Agent": AGENT, "X-Requested-With": "XMLHttpRequest"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")


def tender_list(district, from_date, to_date, department="", post=_post):
    """Dates are dd/mm/yyyy, as the portal expects. Links that leave the portal are skipped."""
    answer = json.loads(post(f"{BASE}/Home/TenderList", {
        "draw": "1", "start": "0", "length": "1000", "fromDate": from_date, "ToDate": to_date,
        "Dept": department, "dist": str(district)}))
    rows = []
    for item in answer.get("data") or answer.get("aaData") or []:
        link = urllib.parse.urljoin(BASE, item.get("vch_cont_file") or "")
        if not link.startswith(BASE + "/") or not link.lower().endswith(".pdf"):
            continue
        rows.append({"office": " ".join((item.get("vch_sender_desig") or "").split()),
                     "date": item.get("dat_ro_date") or "",
                     "subject": item.get("vch_publ_subject") or "",
                     "pdf_url": link})
    return rows


def download(rows, folder, pause=1.0):
    """Save each notice PDF, one at a time, skipping files already there."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for row in rows:
        target = folder / Path(urllib.parse.urlparse(row["pdf_url"]).path).name
        if target.exists():
            continue
        request = urllib.request.Request(urllib.parse.quote(row["pdf_url"], safe=":/%"),
                                         headers={"User-Agent": AGENT})
        with urllib.request.urlopen(request, timeout=60) as response:
            target.write_bytes(response.read())
        time.sleep(pause)
