(() => {
  "use strict";
  const year = document.querySelector("#year");
  if (year) year.textContent = String(new Date().getFullYear());
  const period = document.querySelector("#periodFilter");
  const area = document.querySelector("#areaFilter");
  const banner = document.querySelector(".demo-banner");
  const metrics = { quarter: {people:"—",sessions:"—",opportunities:"—",projects:"—"}, month:{}, year:{} };
  let report = null;
  const fmt = n => Number(n || 0).toLocaleString();
  const paint = () => {
    const key = period?.value || "quarter";
    const values = report?.periods?.[key] || metrics[key] || metrics.quarter;
    document.querySelectorAll("[data-metric]").forEach(node => {
      const value = values[node.dataset.metric];
      if (value !== undefined) node.textContent = fmt(value);
    });
    const focus = area?.value || "all";
    document.querySelectorAll(".bar-row").forEach(row => {
      const match = report?.focus_areas?.find(x => x.key === row.dataset.area);
      row.hidden = (focus !== "all" && row.dataset.area !== focus) || (!!report && report.demo === false && !match);
      if (match && report?.demo === false) {
        const bar = row.querySelector(".bar-track i");
        const value = Number(match.activity_score || 0);
        if (bar) bar.style.width = Math.max(0, Math.min(100, value)) + "%";
        const label = row.querySelector("b");
        if (label) label.textContent = Math.round(value) + "%";
      }
    });
    const chart = document.querySelector("#activityChart");
    if (chart) chart.setAttribute("aria-label", "Community activity indicators; aggregated reporting only.");
  };
  period?.addEventListener("change", paint);
  area?.addEventListener("change", paint);
  fetch("../../data/community-metrics.json", {cache:"no-store"})
    .then(response => { if (!response.ok) throw new Error("No published community report"); return response.json(); })
    .then(data => {
      if (!data || data.schema_version !== 1 || !data.periods) throw new Error("Report format not recognised");
      report = data;
      if (banner) {
        banner.querySelector("strong").textContent = data.demo ? "PREVIEW DASHBOARD" : "AGGREGATED COMMUNITY REPORT";
        banner.querySelector("span").textContent = data.demo
          ? "Figures are illustrative sample data, not live community measurements."
          : "Aggregated, voluntarily submitted programme totals. No individual profiles or personal identifiers are displayed. Last updated: " + (data.generated_at || "date unavailable") + ".";
      }
      paint();
    })
    .catch(() => { if (banner) banner.querySelector("span").textContent = "Preview data only. No verified community report has been published yet."; paint(); });
})();