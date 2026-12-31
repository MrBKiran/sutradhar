"use strict";
window.UI = (function () {
  // All text from tender sites goes in as text, never as HTML.
  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
    node.append(...children.filter((c) => c !== null && c !== undefined && c !== false));
    return node;
  }
  const day = (iso) => new Date(iso + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
  const KIND = { road: "Road work", sewer: "Sewer line", water: "Water line" };

  // Blocks that both notices number houses in, with the range each one names.
  const sharedBlocks = (road, line) => Object.keys(road.houses || {})
    .filter((block) => line.houses && line.houses[block])
    .map((block) => ({ block, road: road.houses[block], line: line.houses[block] }));

  return { el, day, KIND, sharedBlocks };
})();
