"use strict";
(function () {
  const data = window.SUTRADHAR;
  const { el, day, KIND, sharedBlocks } = window.UI;
  const STORE = "sutradhar-verdicts";
  const byId = (id) => document.getElementById(id);
  const readVerdicts = () => {
    try { return JSON.parse(localStorage.getItem(STORE)) || {}; } catch { return {}; }
  };
  let verdicts = readVerdicts();
  let selected = null;
  let view = "map";
  let priority = "top";
  let ward = null;

  const FILTERS = {
    top: { label: "High and medium", test: (c) => c.priority !== "low" },
    high: { label: "High", test: (c) => c.priority === "high" },
    all: { label: "All", test: () => true },
  };
  const wardName = (c) => "Ward " + (c.ward || "not stated") + (c.locality ? ", " + c.locality : "");
  const words = (c) => [wardName(c), c.shared.join(" "), c.places.join(" "), c.road.title,
    ...c.lines.map((l) => l.title)].join(" ").replace(/\s+slash\s+/gi, "/").toLowerCase();

  const visible = () => {
    const query = byId("search").value.trim().toLowerCase();
    return data.conflicts.filter((c) => FILTERS[priority].test(c)
      && (ward === null || c.ward === ward)
      && (!query || words(c).includes(query)));
  };

  // How exact a map point is: what it marks, and the size of the shaded circle in metres.
  const PRECISION = {
    block: { marks: "the block, not the street or a house", radius: 300 },
    locality: { marks: "the neighbourhood, not the street or a house", radius: 500 },
    ward: { marks: "the whole ward, not the street or a house", radius: 1000 },
  };
  const precision = (point) => PRECISION[point.precision] || PRECISION.locality;

  /* Evidence panel */

  function highlight(title, shared, level) {
    const terms = shared.map((s) => {
      if (level === "overlapping house numbers") return s.split(" ")[0].replace(/\/\d+$/, "");
      return s;
    });
    if (!terms.length) return [title];
    const pattern = terms.map((t) => {
      const safe = t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/\//g, "(?:/| slash )");
      return level === "same named place" ? safe : safe + "(?:(?:/| slash )\\d+)?";
    }).join("|");
    return title.split(new RegExp("(" + pattern + ")", "i"))
      .map((part, i) => (i % 2 ? el("mark", null, part) : part));
  }

  const when = (notice) => [
    notice.published ? "Published " + notice.published : null,
    notice.bid_close ? "bids close " + notice.bid_close : "closing date not listed",
    notice.status === "aoc" ? "contract awarded" : null,
  ].filter(Boolean).join(", ");

  const gapText = (days) => days === null ? "order unknown" : days === 0 ? "same day as the road"
    : Math.abs(days) + (Math.abs(days) === 1 ? " day " : " days ") + (days > 0 ? "after" : "before") + " the road";

  // Same rule as match.py: publish dates when both notices have one, otherwise closing dates.
  const dateFor = (notice, road, line) =>
    (road.published && line.published ? notice.published : notice.bid_close) || notice.published || notice.bid_close;

  function noticeCard(notice, hit, road, line, gap) {
    const date = dateFor(notice, road, line);
    return el("li", { class: "notice " + notice.kind },
      el("p", { class: "date num" }, date ? day(date) : "Date not listed",
        date ? el("span", null, date === notice.published ? " published" : " bids close") : null),
      el("p", { class: "kind" }, KIND[notice.kind] + (gap ? ", " + gap : "") + (notice.authority ? ", " + notice.authority : "")),
      el("p", { class: "title" }, ...highlight(notice.title, hit.shared, hit.level)),
      el("span", { class: "small" }, when(notice)),
      notice.url ? el("a", { href: notice.url, target: "_blank", rel: "noopener noreferrer" }, "Source notice") : null);
  }

  const ORDER_TEXT = {
    "road first": "On paper the road comes first, so the line work could dig it up.",
    "line first": "On paper the line comes first. That is fine only if it finishes before the road is surfaced.",
    "same day": "Both closed on the same day. Someone has to sequence them.",
    "unknown": "A date is missing, so the order is unknown.",
  };

  function nextStep(conflict) {
    const line = conflict.lines[0];
    const what = KIND[line.kind].toLowerCase();
    const who = line.authority || "the utility";
    if (conflict.order === "road first") {
      return conflict.road.status === "aoc"
        ? "The road contract is already awarded. Ask " + who + " when the " + what + " will be laid, and surface the road after it."
        : "Ask " + who + " for the date of the " + what + ", and hold the road surface until it is in.";
    }
    if (conflict.order === "unknown") return "Get the missing date from the source notice, then check which work goes first.";
    return "Confirm with " + who + " that the " + what + " is finished before the road is surfaced.";
  }

  // Which house numbers each notice names, drawn on one scale per block.
  function houseChart(conflict) {
    const line = conflict.lines[0];
    if (line.level === "same named place") return null;
    return sharedBlocks(conflict.road, line).map(({ block, road, line: pipe }) => {
      const low = Math.min(road[0], pipe[0]), high = Math.max(road[1], pipe[1]);
      const size = Math.max(high - low, 1);
      const range = (r) => (r[0] === r[1] ? String(r[0]) : r[0] + " to " + r[1]);
      const row = (label, r, kind) => {
        const bar = el("i", { class: kind });
        bar.style.left = (100 * (r[0] - low) / size) + "%";
        bar.style.width = (100 * (r[1] - r[0]) / size) + "%";
        return el("div", { class: "house-row" }, el("span", null, label),
          el("span", { class: "house-track" }, bar), el("span", { class: "house-range" }, range(r)));
      };
      return el("figure", { class: "houses" },
        el("figcaption", null, "House numbers named in block " + block),
        row("Road", road, "road"), row(KIND[line.kind].replace(" line", ""), pipe, "pipe"));
    });
  }

  function showEvidence(conflict) {
    const panel = byId("evidence");
    panel.replaceChildren();
    if (!conflict) {
      panel.append(el("p", { class: "empty" }, "No conflict matches these filters. Clear the search or choose All."));
      return;
    }
    const best = conflict.lines[0];
    const road = conflict.road;
    // The road sits at day 0; line works with no date go last.
    const notices = [{ at: 0, card: noticeCard(road, best, road, best) }]
      .concat(conflict.lines.map((line) => ({ at: line.gap_days ?? Infinity, card: noticeCard(line, line, road, line, gapText(line.gap_days)) })))
      .sort((a, b) => a.at - b.at);
    panel.append(
      el("h2", null, wardName(conflict)),
      el("p", { class: "tags" },
        el("span", { class: "tag " + conflict.priority }, conflict.priority + " priority"),
        road.status === "aoc" ? el("span", { class: "tag awarded" }, "road contract awarded") : null),
      el("div", { class: "next" }, el("h3", null, "Suggested next step"), el("p", null, nextStep(conflict))),
      el("p", null, "Match: " + conflict.level + " (" + conflict.shared.join(", ") + "). " + ORDER_TEXT[conflict.order]),
      el("p", { class: "small" }, conflict.point
        ? "Approximate map point: " + conflict.point.matched + ". It marks " + precision(conflict.point).marks + "."
        : "Not on the map: neither the city's ward map nor OpenStreetMap shows this locality."),
      ...[].concat(houseChart(conflict) || []),
      el("ol", { class: "timeline", "aria-label": "Notices in date order" }, ...notices.map((n) => n.card)));

    const buttons = ["Real clash", "Not a clash"].map((label) => {
      const button = el("button", { type: "button", "aria-pressed": String(verdicts[conflict.id] === label) }, label);
      button.addEventListener("click", () => {
        if (verdicts[conflict.id] === label) delete verdicts[conflict.id];
        else verdicts[conflict.id] = label;
        try { localStorage.setItem(STORE, JSON.stringify(verdicts)); } catch { /* private window */ }
        select(conflict);
      });
      return button;
    });
    const copy = el("button", { type: "button", class: "copy" }, "Copy link");
    copy.addEventListener("click", () => {
      const done = (text) => { copy.textContent = text; };
      if (!navigator.clipboard) return done("Copy from address bar");
      navigator.clipboard.writeText(location.href).then(() => done("Link copied"), () => done("Copy from address bar"));
    });
    panel.append(el("div", { class: "verdict" }, ...buttons, copy));
  }

  /* List */

  function showFilters() {
    byId("filter").replaceChildren(...Object.entries(FILTERS).map(([key, f]) => {
      const n = data.conflicts.filter(f.test).length;
      const button = el("button", { type: "button", "aria-pressed": String(key === priority) },
        f.label, " ", el("b", null, String(n)));
      button.addEventListener("click", () => { priority = key; refresh(); byId("filter").querySelector('[aria-pressed="true"]').focus(); });
      return button;
    }));
    const chip = byId("ward-chip");
    chip.hidden = ward === null;
    chip.textContent = ward === null ? "" : "Ward " + ward + " only. Show all wards";
  }

  function showList() {
    const shown = visible();
    byId("conflicts").replaceChildren(...shown.map((c) => {
      const button = el("button", { type: "button", class: c.priority, "aria-current": String(c === selected) },
        el("strong", null, wardName(c)),
        el("span", { class: "tag " + c.priority }, c.priority),
        el("span", { class: "small" }, c.level + ", " + (c.order === "unknown" ? "order unknown" : c.order) + (c.point ? "" : ", not mapped")),
        verdicts[c.id] ? el("span", { class: "small marked" }, "Marked: " + verdicts[c.id]) : null);
      button.addEventListener("click", () => {
        select(c);
        // select() rebuilds the list, so put keyboard focus back on the chosen row.
        byId("conflicts").querySelector('[aria-current="true"]').focus({ preventScroll: true });
        // On narrow screens the evidence sits below the list.
        if (matchMedia("(max-width: 1000px)").matches) byId("evidence").scrollIntoView();
      });
      return el("li", null, button);
    }));
    const reviewed = shown.filter((c) => verdicts[c.id]).length;
    byId("reviewed").textContent = shown.length + " shown, " + reviewed + " reviewed";
    byId("export").disabled = !shown.length;
  }

  /* Map */

  const map = L.map("map").setView([26.46, 80.32], 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  const COLOURS = { high: "#c4261d", medium: "#f5b301", low: "#52606d" };
  const markers = L.layerGroup([], {
    attribution: '<a href="https://kmc.up.nic.in/images/Kanpur_City_Map_2017.pdf">Kanpur Nagar Nigam ward map, 2017</a>',
  }).addTo(map);

  function showMarkers() {
    markers.clearLayers();
    const shown = visible();
    const spots = new Map();
    for (const c of shown) {
      if (!c.point) continue;
      const key = c.point.lat + "," + c.point.lon;
      if (!spots.has(key)) spots.set(key, []);
      spots.get(key).push(c);
    }
    let front = null;
    for (const group of spots.values()) {
      const chosen = group.includes(selected);
      const top = chosen ? selected : group[0];
      if (chosen) {
        L.circle([top.point.lat, top.point.lon], {
          radius: precision(top.point).radius, interactive: false,
          color: "#202b36", weight: 1.5, dashArray: "5 5", fillColor: COLOURS[top.priority], fillOpacity: 0.18,
        }).addTo(markers).bringToBack();
      }
      const marker = L.circleMarker([top.point.lat, top.point.lon], {
        radius: chosen ? 15 : 10, color: chosen ? "#202b36" : "#fff", weight: chosen ? 4 : 2,
        fillColor: COLOURS[top.priority], fillOpacity: 0.95,
      });
      const many = group.length > 1 ? ", " + group.length + " conflicts here" : "";
      marker.bindTooltip(document.createTextNode((chosen ? wardName(selected) : top.point.matched) + many),
        { permanent: chosen, direction: "top", offset: [0, -14] });
      // Several works can share one approximate point: each click moves to the next.
      marker.on("click", () => select(group[(group.indexOf(selected) + 1) % group.length]));
      marker.addTo(markers);
      if (chosen) front = marker;
    }
    if (front) front.bringToFront();
    const note = byId("map-note");
    note.hidden = !selected || Boolean(selected.point);
    note.textContent = note.hidden ? "" : wardName(selected) + " is not on the map: neither the city's ward map nor OpenStreetMap shows this locality. The Timeline view shows every match.";
    const placed = shown.filter((c) => c.point).length;
    byId("map-caption").textContent = placed + " of " + shown.length + " shown conflicts are on the map. Every point is approximate: it marks a block, neighbourhood or ward, never a street or a house.";
  }

  /* Timeline: one row per conflict, road and line tenders on a shared date axis. */

  const stamp = (iso) => Date.parse(iso + "T00:00:00Z");
  const DAY = 86400000;

  function rowDates(c) {
    const road = c.road;
    const best = c.lines[0];
    const roadDate = dateFor(road, road, best);
    const lines = c.lines.map((line) => {
      if (roadDate && line === best && line.gap_days !== null) return stamp(roadDate) + line.gap_days * DAY;
      const date = dateFor(line, road, line);
      return date ? stamp(date) : null;
    }).filter((t) => t !== null);
    return { road: roadDate ? stamp(roadDate) : null, lines, best: c.lines[0].gap_days === null || !roadDate ? null : stamp(roadDate) + c.lines[0].gap_days * DAY };
  }

  function showTimeline() {
    const box = byId("view-timeline");
    const shown = visible();
    const rows = shown.map((c) => ({ c, ...rowDates(c) }));
    const all = rows.flatMap((r) => [r.road, ...r.lines]).filter((t) => t !== null);
    if (!all.length) {
      box.replaceChildren(el("p", { class: "empty" }, "No dated notices to show for these filters."));
      return;
    }
    const start = new Date(Math.min(...all)), end = new Date(Math.max(...all));
    const from = Date.UTC(start.getUTCFullYear(), start.getUTCMonth(), 1);
    const to = Date.UTC(end.getUTCFullYear(), end.getUTCMonth() + 1, 1);
    const at = (t) => (100 * (t - from) / (to - from)) + "%";
    const months = (to - from) / (30.4 * DAY);
    const step = months > 14 ? 3 : months > 7 ? 2 : 1;
    const ticks = [];
    for (let t = new Date(from); t.getTime() < to; t = new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth() + step, 1))) {
      const tick = el("span", null, t.toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" }));
      tick.style.left = at(t.getTime());
      ticks.push(tick);
    }
    const dot = (t, kind) => {
      const node = el("i", { class: "dot " + kind });
      node.style.left = at(t);
      return node;
    };
    const items = rows.map(({ c, road, lines, best }) => {
      const track = el("span", { class: "track" });
      if (road !== null && best !== null) {
        const join = el("i", { class: "join" + (c.order === "road first" ? " risk" : "") });
        join.style.left = at(Math.min(road, best));
        join.style.width = (100 * Math.abs(best - road) / (to - from)) + "%";
        track.append(join);
      }
      track.append(...lines.map((t) => dot(t, "pipe")));
      if (road !== null) track.append(dot(road, "road"));
      const gap = c.lines[0].gap_days;
      const button = el("button", { type: "button", "aria-current": String(c === selected) },
        el("span", { class: "who" }, wardName(c),
          el("span", { class: "small" + (c.order === "road first" ? " risk" : "") }, "Line " + gapText(gap))), track);
      button.addEventListener("click", () => {
        select(c);
        byId("view-timeline").querySelector('[aria-current="true"]').focus({ preventScroll: true });
      });
      return el("li", null, button);
    });
    box.replaceChildren(
      el("p", { class: "legend" }, el("span", null, el("i", { class: "key road" }), "Road tender"),
        el("span", null, el("i", { class: "key pipe" }), "Sewer or water-line tender"),
        el("span", null, el("i", { class: "key risk" }), "Road goes first")),
      el("div", { class: "axis-row", "aria-hidden": "true" }, el("span", null, ""), el("span", { class: "axis" }, ...ticks)),
      el("ol", { class: "rows" }, ...items));
  }

  /* Wards: where road and line departments most need to talk. */

  function showWards() {
    const rows = data.wards.filter((w) => w.roads && w.lines);
    const most = Math.max(...rows.map((w) => Math.max(w.roads, w.lines)));
    const meter = (n, kind) => {
      const bar = el("i", { class: kind });
      bar.style.width = (60 * n / most) + "px";
      return el("td", null, el("span", { class: "meter" }, el("b", null, String(n)), bar));
    };
    const body = rows.map((w) => {
      let name = el("span", null, "Ward " + w.ward);
      if (w.conflicts) {
        name = el("button", { type: "button", "aria-pressed": String(ward === w.ward) }, "Ward " + w.ward);
        name.addEventListener("click", () => {
          ward = w.ward;
          priority = "all";
          byId("search").value = "";
          refresh();
          byId("view-wards").querySelector('[aria-pressed="true"]').focus({ preventScroll: true });
        });
      }
      return el("tr", { class: ward === w.ward ? "chosen" : "" },
        el("th", { scope: "row" }, name, w.locality ? el("span", { class: "small" }, w.locality) : null),
        meter(w.roads, "road"), meter(w.lines, "pipe"),
        el("td", null, w.conflicts ? w.conflicts + (w.strong ? " (" + w.strong + " high or medium)" : "") : "None"));
    });
    byId("view-wards").replaceChildren(
      el("p", { class: "intro" }, rows.length + " wards have both road and line works tendered. Wards with matches come first. Pick one to see its matches."),
      el("table", null,
        el("thead", null, el("tr", null, ...["Ward", "Road works", "Line works", "Matched roads"].map((h) => el("th", { scope: "col" }, h)))),
        el("tbody", null, ...body)));
  }

  /* Wiring */

  function select(conflict) {
    if (conflict !== selected) byId("evidence").scrollTop = 0;
    selected = conflict;
    history.replaceState(null, "", conflict ? "#" + conflict.id : location.pathname + location.search);
    showList();
    showMarkers();
    if (view === "timeline") showTimeline();
    showEvidence(conflict);
    if (conflict && conflict.point) map.panTo([conflict.point.lat, conflict.point.lon]);
  }

  function refresh() {
    showFilters();
    const scroll = byId("view-wards").scrollTop;
    if (view === "wards") { showWards(); byId("view-wards").scrollTop = scroll; }
    select(visible().includes(selected) ? selected : visible()[0] || null);
  }

  function showView(next) {
    view = next;
    for (const button of document.querySelectorAll(".tabs button")) button.setAttribute("aria-pressed", String(button.dataset.view === view));
    for (const name of ["map", "timeline", "wards"]) byId("view-" + name).hidden = name !== view;
    if (view === "map") {
      map.invalidateSize();
      if (selected && selected.point) map.panTo([selected.point.lat, selected.point.lon]);
    }
    if (view === "timeline") showTimeline();
    if (view === "wards") showWards();
  }

  function exportCsv() {
    // Text starting with =, +, - or @ would run as a formula in a spreadsheet. Numbers are left alone.
    const safe = (v) => (typeof v === "number" ? String(v) : String(v ?? "").replace(/^[=+\-@\t\r]/, "'$&"));
    const quote = (v) => '"' + safe(v).replace(/"/g, '""') + '"';
    const head = ["road_tender_id", "ward", "locality", "priority", "order", "evidence", "shared",
      "days_between", "road_title", "road_source", "line_title", "line_source", "verdict"];
    const rows = [head].concat(visible().map((c) => [c.id, c.ward, c.locality, c.priority, c.order, c.level,
      c.shared.join("; "), c.lines[0].gap_days, c.road.title, c.road.url, c.lines[0].title, c.lines[0].url, verdicts[c.id]]));
    const blob = new Blob(["\uFEFF" + rows.map((r) => r.map(quote).join(",")).join("\n")], { type: "text/csv" });
    const link = el("a", { href: URL.createObjectURL(blob), download: "sutradhar-conflicts.csv" });
    link.click();
    URL.revokeObjectURL(link.href);
  }

  byId("export").addEventListener("click", exportCsv);
  byId("search").addEventListener("input", refresh);
  byId("ward-chip").addEventListener("click", () => { ward = null; refresh(); });
  for (const button of document.querySelectorAll(".tabs button")) button.addEventListener("click", () => showView(button.dataset.view));

  // A link to one conflict opens it, even if the default filter would hide it.
  function openFromHash() {
    const wanted = data.conflicts.find((c) => "#" + c.id === location.hash);
    if (wanted && wanted !== selected) {
      if (!visible().includes(wanted)) { priority = "all"; ward = null; byId("search").value = ""; }
      selected = wanted;
      refresh();
    }
    return Boolean(wanted);
  }
  window.addEventListener("hashchange", openFromHash);

  byId("note").textContent = data.note;
  for (const [label, key] of [["Road works", "roads"], ["Line works", "lines"], ["Road works with a match", "conflicts"]]) {
    byId("counts").append(el("div", null, el("dt", null, label), el("dd", { class: "num" }, String(data.counts[key]))));
  }
  if (!openFromHash()) refresh();
})();
