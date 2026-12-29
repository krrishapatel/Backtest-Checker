// The two charts, drawn as plain SVG.

const NS = "http://www.w3.org/2000/svg";
const W = 520;
const H = 230;
const PAD = { left: 44, right: 14, top: 14, bottom: 26 };

function add(parent, tag, attrs, text) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text != null) node.textContent = text;
  parent.append(node);
  return node;
}

function frame(dates, series, format, label) {
  const values = series.flat().filter((v) => v != null);
  let lo = Math.min(...values);
  let hi = Math.max(...values);
  const room = (hi - lo || 1) * 0.06;
  lo -= room;
  hi += room;
  const x = (i) => PAD.left + (i / Math.max(1, dates.length - 1)) * (W - PAD.left - PAD.right);
  const y = (v) => PAD.top + ((hi - v) / (hi - lo)) * (H - PAD.top - PAD.bottom);
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", label);
  const step = niceStep((hi - lo) / 4);
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    add(svg, "line", { x1: PAD.left, x2: W - PAD.right, y1: y(v), y2: y(v), class: Math.abs(v) < step / 1e6 ? "zero" : "grid" });
    add(svg, "text", { x: PAD.left - 6, y: y(v) + 3.5, class: "tick", "text-anchor": "end" }, format(v));
  }
  add(svg, "text", { x: PAD.left, y: H - 8, class: "tick" }, dates[0]);
  add(svg, "text", { x: W - PAD.right, y: H - 8, class: "tick", "text-anchor": "end" }, dates.at(-1));
  return { svg, x, y };
}

function niceStep(raw) {
  const size = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].find((m) => m * size >= raw) * size;
}

function line(svg, x, y, values, cls, from = 0) {
  const points = values
    .map((v, i) => (v == null || i < from ? null : `${x(i).toFixed(1)},${y(v).toFixed(1)}`))
    .filter(Boolean);
  add(svg, "polyline", { points: points.join(" "), class: cls });
}

/** Real prices, the rewritten future, and the past position that moved anyway. */
export function proofChart(p, proof) {
  const { svg, x, y } = frame(p.dates, [p.real, p.rewritten], (v) => String(Math.round(v)),
    `Prices up to ${proof.prices_changed_after} are the same in both runs and differ after it. The position on ${proof.position_date} still changed.`);
  const edge = (x(p.cut) + x(Math.min(p.cut + 1, p.dates.length - 1))) / 2;
  const shade = add(svg, "rect", { x: edge, y: PAD.top, width: W - PAD.right - edge, height: H - PAD.top - PAD.bottom, class: "future" });
  svg.prepend(shade);
  add(svg, "text", { x: edge + 6, y: PAD.top + 12, class: "note" }, "rewritten");
  line(svg, x, y, p.real, "real");
  line(svg, x, y, p.rewritten, "fake", p.cut);
  const at = x(p.row);
  add(svg, "line", { x1: at, x2: at, y1: PAD.top, y2: H - PAD.bottom, class: "moved" });
  add(svg, "circle", { cx: at, cy: y(p.real[p.row]), r: 4, class: "moved-dot" });
  return svg;
}

/** What the backtest showed next to what the strategy would really have earned. */
export function returnsChart(c) {
  const pct = (v) => `${Math.round(v * 100)}%`.replace("-", "−");
  const { svg, x, y } = frame(c.dates, [c.backtest, c.replayed], pct,
    `As backtested ends at ${pct(c.backtest.at(-1))}. Replayed day by day ends at ${pct(c.replayed.at(-1))}.`);
  line(svg, x, y, c.backtest, "claimed");
  line(svg, x, y, c.replayed, "honest");
  return svg;
}
