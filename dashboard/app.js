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
  ].filter(Boolean).join(" · ");

  function noticeCard(notice, hit) {
    return el("div", { class: "notice" },
      el("div", null, ...highlight(notice.title, hit.shared, hit.level)),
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
    panel.append(
      el("h2", null, "Ward " + (conflict.ward || "not stated") + (conflict.locality ? ", " + conflict.locality : "")),
      el("span", { class: "tag " + conflict.priority }, conflict.priority + " priority"),
      el("p", null, "Match: " + conflict.level + " (" + conflict.shared.join(", ") + "). " + ORDER_TEXT[conflict.order]),
      el("p", { class: "small" }, conflict.point ? "Mapped near: " + conflict.point.matched : "Not mapped."),
      el("h3", null, "Road work"),
      noticeCard(conflict.road, best),
      el("h3", null, "Sewer and water-line works (" + conflict.lines.length + ")"),
      ...conflict.lines.map((line) => noticeCard(line, line)));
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
      const button = el("button", { type: "button", "aria-current": String(c === selected) },
        el("span", { class: "tag " + c.priority }, c.priority),
        el("strong", null, " Ward " + (c.ward || "?") + (c.locality ? ", " + c.locality : "")),
        el("span", { class: "small" }, c.level + " · " + c.order + (c.point ? "" : " · not mapped")),
        verdicts[c.id] ? el("span", { class: "small" }, "Marked: " + verdicts[c.id]) : null);
      button.addEventListener("click", () => select(c));
      return el("li", null, button);
    }));
  }

  const map = L.map("map").setView([26.46, 80.32], 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19, attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
  const COLOURS = { high: "#c2410c", medium: "#a16207", low: "#64748b" };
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
        radius: chosen ? 14 : 10, color: COLOURS[top.priority], weight: chosen ? 4 : 2, fillOpacity: 0.45,
      });
      marker.bindTooltip(document.createTextNode(top.point.matched + ": " + group.length + (group.length > 1 ? " conflicts" : " conflict")));
      // Several works can share one approximate point: each click moves to the next.
      marker.on("click", () => select(group[(group.indexOf(selected) + 1) % group.length]));
      marker.addTo(markers);
    }
  }

  function select(conflict) {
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
