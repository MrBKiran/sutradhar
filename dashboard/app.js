"use strict";
(function () {
  const data = window.SUTRADHAR;
  const STORE = "sutradhar-verdicts";
  const byId = (id) => document.getElementById(id);
  const readVerdicts = () => {
    try { return JSON.parse(localStorage.getItem(STORE)) || {}; } catch { return {}; }
  };
  let verdicts = readVerdicts();
  let selected = null;

  // All text from tender sites goes in as text, never as HTML.
  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
    node.append(...children.filter((c) => c !== null && c !== undefined));
    return node;
  }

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

  const KIND = { road: "Road work", sewer: "Sewer line", water: "Water line" };
  const day = (iso) => new Date(iso + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
  const gapText = (days) => days === null ? "order unknown" : days === 0 ? "same day as the road"
    : Math.abs(days) + (Math.abs(days) === 1 ? " day " : " days ") + (days > 0 ? "after" : "before") + " the road";

  // Same rule as match.py: publish dates when both notices have one, otherwise closing dates.
  function noticeCard(notice, hit, road, line, gap) {
    const date = (road.published && line.published ? notice.published : notice.bid_close) || notice.published || notice.bid_close;
    return el("li", { class: "notice " + notice.kind },
      el("p", { class: "date" }, date ? day(date) : "Date not listed",
        date ? el("span", null, date === notice.published ? " published" : " bids close") : null),
      el("p", { class: "kind" }, KIND[notice.kind] + (gap ? ", " + gap : "")),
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

  function showEvidence(conflict) {
    const panel = byId("evidence");
    panel.replaceChildren();
    if (!conflict) {
      panel.append(el("p", null, "Pick a conflict to see both tender notices."));
      return;
    }
    const best = conflict.lines[0];
    const road = conflict.road;
    // The road sits at day 0; line works with no date go last.
    const notices = [{ at: 0, card: noticeCard(road, best, road, best) }]
      .concat(conflict.lines.map((line) => ({ at: line.gap_days ?? Infinity, card: noticeCard(line, line, road, line, gapText(line.gap_days)) })))
      .sort((a, b) => a.at - b.at);
    panel.append(
      el("h2", null, "Ward " + (conflict.ward || "not stated") + (conflict.locality ? ", " + conflict.locality : "")),
      el("span", { class: "tag " + conflict.priority }, conflict.priority + " priority"),
      el("p", null, "Match: " + conflict.level + " (" + conflict.shared.join(", ") + "). " + ORDER_TEXT[conflict.order]),
      el("p", { class: "small" }, conflict.point ? "Mapped near: " + conflict.point.matched : "Not mapped."),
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
    panel.append(el("div", { class: "verdict" }, ...buttons));
  }

  const visible = () => {
    const want = byId("filter").value;
    return data.conflicts.filter((c) => want === "all" || (want === "top" ? c.priority !== "low" : c.priority === "high"));
  };

  function showList() {
    byId("conflicts").replaceChildren(...visible().map((c) => {
      const button = el("button", { type: "button", class: c.priority, "aria-current": String(c === selected) },
        el("strong", null, "Ward " + (c.ward || "?") + (c.locality ? ", " + c.locality : "")),
        el("span", { class: "tag " + c.priority }, c.priority),
        el("span", { class: "small" }, c.level + ", " + (c.order === "unknown" ? "order unknown" : c.order) + (c.point ? "" : ", not mapped")),
        verdicts[c.id] ? el("span", { class: "small" }, "Marked: " + verdicts[c.id]) : null);
      button.addEventListener("click", () => {
        select(c);
        // select() rebuilds the list, so put keyboard focus back on the chosen row.
        byId("conflicts").querySelector('[aria-current="true"]').focus({ preventScroll: true });
        // On narrow screens the evidence sits below the list.
        if (matchMedia("(max-width: 1000px)").matches) byId("evidence").scrollIntoView();
      });
      return el("li", null, button);
    }));
  }

  const map = L.map("map").setView([26.46, 80.32], 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  const COLOURS = { high: "#c4261d", medium: "#f5b301", low: "#52606d" };
  const markers = L.layerGroup().addTo(map);

  function showMarkers() {
    markers.clearLayers();
    const spots = new Map();
    for (const c of visible()) {
      if (!c.point) continue;
      const key = c.point.lat + "," + c.point.lon;
      if (!spots.has(key)) spots.set(key, []);
      spots.get(key).push(c);
    }
    for (const group of spots.values()) {
      const chosen = group.includes(selected);
      const top = chosen ? selected : group[0];
      const marker = L.circleMarker([top.point.lat, top.point.lon], {
        radius: chosen ? 15 : 10, color: chosen ? "#202b36" : "#fff", weight: chosen ? 4 : 2,
        fillColor: COLOURS[top.priority], fillOpacity: 0.95,
      });
      marker.bindTooltip(document.createTextNode(top.point.matched + ": " + group.length + (group.length > 1 ? " conflicts" : " conflict")));
      // Several works can share one approximate point: each click moves to the next.
      marker.on("click", () => select(group[(group.indexOf(selected) + 1) % group.length]));
      marker.addTo(markers);
    }
  }

  function select(conflict) {
    if (conflict !== selected) byId("evidence").scrollTop = 0;
    selected = conflict;
    showList();
    showMarkers();
    showEvidence(conflict);
    if (conflict && conflict.point) map.panTo([conflict.point.lat, conflict.point.lon]);
  }

  byId("export").addEventListener("click", () => {
    const quote = (v) => '"' + String(v).replace(/"/g, '""') + '"';
    const rows = [["road_tender_id", "ward", "priority", "verdict"]].concat(
      data.conflicts.filter((c) => verdicts[c.id]).map((c) => [c.id, c.ward || "", c.priority, verdicts[c.id]]));
    const blob = new Blob([rows.map((r) => r.map(quote).join(",")).join("\n")], { type: "text/csv" });
    const link = el("a", { href: URL.createObjectURL(blob), download: "sutradhar-verdicts.csv" });
    link.click();
    URL.revokeObjectURL(link.href);
  });
  byId("filter").addEventListener("change", () => select(visible().includes(selected) ? selected : visible()[0] || null));

  byId("city").textContent = data.city + " tenders.";
  byId("note").textContent = data.note;
  for (const [label, key] of [["Road works", "roads"], ["Line works", "lines"], ["Road works with a match", "conflicts"]]) {
    byId("counts").append(el("div", null, el("dt", null, label), el("dd", null, String(data.counts[key]))));
  }
  select(visible()[0] || null);
})();
