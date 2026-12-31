"use strict";
(function () {
  const data = window.SUTRADHAR;
  const { el, day, KIND, sharedBlocks } = window.UI;
  const byId = (id) => document.getElementById(id);
  const count = (n) => n.toLocaleString("en-IN");

  const strong = data.conflicts.filter((c) => c.priority !== "low").length;
  const steps = [
    [data.counts.listed, "tender listings read"],
    [data.counts.works, "road, sewer and water-line works"],
    [data.counts.conflicts, "road works that share evidence with a line work"],
    [strong, "of those are high or medium priority"],
  ];
  byId("funnel").append(...steps.map(([n, label]) => {
    const bar = el("span", { class: "fill" });
    bar.style.width = (100 * n / data.counts.listed) + "%";
    return el("li", null, el("span", { class: "num" }, count(n)), el("span", { class: "label" }, label),
      el("span", { class: "track", "aria-hidden": "true" }, bar));
  }));

  const SHOTS = {
    evidence: ["Read both notices side by side, see what they share, and record a verdict.",
      "The dashboard: matched works on the left, a Kanpur map in the middle, both notices and a suggested next step on the right."],
    timeline: ["See which was tendered first for every match. A red bar means the road came before the line.",
      "Timeline view: one row per match, with road and line tender dates on a shared axis."],
    wards: ["Find the wards where the road and water departments most need to talk.",
      "Wards view: road works, line works and matches counted for each ward."],
  };
  const buttons = document.querySelectorAll("[data-shot]");
  for (const button of buttons) {
    button.addEventListener("click", () => {
      const name = button.dataset.shot;
      const [text, alt] = SHOTS[name];
      byId("shot").src = "img/" + name + ".jpg";
      byId("shot").alt = alt;
      byId("shot-text").textContent = text;
      for (const other of buttons) other.setAttribute("aria-pressed", String(other === button));
    });
  }

  // The case on the page is the top match whose house numbers can be drawn.
  const top = data.conflicts.find((c) => c.order === "road first" && sharedBlocks(c.road, c.lines[0]).length);
  if (!top) return;
  const road = top.road, line = top.lines[0];
  const span = sharedBlocks(road, line)[0];
  byId("case-link").setAttribute("href", "dashboard.html#" + top.id);

  const low = Math.min(span.road[0], span.line[0]), high = Math.max(span.road[1], span.line[1]);
  const pad = Math.max(2, Math.round((high - low) * 0.06));
  const at = (n) => 100 * (n - (low - pad)) / (high - low + 2 * pad);
  const place = (node, range) => {
    node.style.left = at(range[0]) + "%";
    node.style.width = (at(range[1]) - at(range[0])) + "%";
    return node;
  };
  const house = (n) => span.block + "/" + n;
  const dated = (notice) => notice.published ? "tendered " + day(notice.published)
    : notice.bid_close ? "bids closed " + day(notice.bid_close) : "date not listed";
  const later = line.gap_days + (line.gap_days === 1 ? " day later" : " days later");
  const tick = (n) => {
    const node = el("span", null, String(n));
    node.style.left = at(n) + "%";
    return node;
  };
  const middle = at((span.road[0] + span.road[1]) / 2) + "%";
  const trench = el("i", { class: "trench" });
  trench.style.left = middle;
  const gap = el("span", { class: "gap" }, later);
  gap.style.left = middle;

  const figure = byId("street");
  figure.style.setProperty("--slab", Math.min(at(span.road[0]), 48) + "%");
  figure.append(
    el("p", { class: "callout road" }, el("strong", null, "New road, " + house(span.road[0]) + " to " + span.road[1]), dated(road)),
    el("div", { class: "section", role: "img", "aria-label":
        "Road tendered from " + house(span.road[0]) + " to " + house(span.road[1]) + ". " + KIND[line.kind] +
        " tendered from " + house(span.line[0]) + " to " + house(span.line[1]) + ", " + later + "." },
      el("div", { class: "surface" }, place(el("i", { class: "slab" }), span.road)),
      el("div", { class: "soil" }, trench, gap, place(el("i", { class: "pipe" }), span.line)),
      el("div", { class: "axis" }, ...[span.line[0], span.road[0], span.line[1]].filter((v, i, a) => a.indexOf(v) === i).map(tick))),
    el("p", { class: "callout line" }, el("strong", null, KIND[line.kind] + ", " + house(span.line[0]) + " to " + span.line[1]), dated(line)),
    el("figcaption", null, "Ward " + top.ward + ", " + top.locality + ", " + data.city +
      ". Drawn by house number, not by distance. A likely clash on paper, not checked on site."));
  figure.hidden = false;

  // The same road title, with the parts the matcher reads marked.
  const parts = [house(span.road[0]), house(span.road[1]), top.locality, "Ward " + top.ward, "CC road"].filter(Boolean);
  const pattern = new RegExp("(" + parts.map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "i");
  const title = road.title.split(pattern).map((text, i) => (i % 2 ? el("mark", null, text) : text));
  byId("parse").append(
    el("blockquote", null, ...title),
    el("dl", null, ...[["Ward", String(top.ward)], ["House numbers", house(span.road[0]) + " to " + span.road[1]],
      ["Place", top.locality], ["Work", KIND[road.kind]]].map(([k, v]) => el("div", null, el("dt", null, k), el("dd", null, v)))),
    el("figcaption", null, "A real road notice from the Kanpur data, and what is read from its title."));
  byId("parse").hidden = false;
})();
