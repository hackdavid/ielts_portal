/* Line charts: one line per skill, same colour for a skill on every page. */
document.addEventListener("DOMContentLoaded", () => {
  if (!window.Chart) return;
  document.querySelectorAll("canvas[data-chart]").forEach(draw);
});

function draw(canvas) {
  const source = document.getElementById(canvas.dataset.chart);
  if (!source) return;
  const data = JSON.parse(source.textContent);
  const colours = { listening: "#5b4cf0", reading: "#0891b2", writing: "#d97706", speaking: "#be185d" };
  const shapes = { listening: "circle", reading: "rect", writing: "triangle", speaking: "rectRot" };
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  new window.Chart(canvas, {
    type: "line",
    data: {
      labels: data.labels,
      datasets: data.lines.map((line) => ({
        label: line.label, data: line.values, spanGaps: true, borderWidth: 2, tension: 0,
        borderColor: colours[line.code], backgroundColor: colours[line.code],
        pointStyle: shapes[line.code], pointRadius: 4, pointHoverRadius: 6,
        pointBorderColor: "#ffffff", pointBorderWidth: 1.5,
      })),
    },
    options: {
      maintainAspectRatio: false,
      animation: calm ? false : { duration: 400 },
      interaction: { mode: "index", intersect: false },
      scales: {
        x: { grid: { display: false }, ticks: { color: "#64748b", maxRotation: 0, autoSkipPadding: 16 } },
        y: { min: data.min, max: data.max, border: { display: false }, grid: { color: "#eef2f7" }, ticks: { color: "#64748b" } },
      },
      plugins: {
        legend: { position: "bottom", labels: { usePointStyle: true, color: "#334155", padding: 18 } },
        tooltip: { backgroundColor: "#0a0d1f", padding: 10, usePointStyle: true },
      },
    },
  });
}
