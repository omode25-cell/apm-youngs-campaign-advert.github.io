(() => {
  "use strict";
  const year = document.querySelector("#year");
  if (year) year.textContent = String(new Date().getFullYear());
  const period = document.querySelector("#periodFilter");
  const area = document.querySelector("#areaFilter");
  const values = {
    quarter: {people:"1,240",sessions:"36",opportunities:"84",projects:"19"},
    month: {people:"420",sessions:"12",opportunities:"28",projects:"6"},
    year: {people:"4,860",sessions:"142",opportunities:"310",projects:"73"}
  };
  const render = () => {
    const selected = values[period?.value || "quarter"] || values.quarter;
    document.querySelectorAll("[data-metric]").forEach(node => {
      const key = node.dataset.metric;
      if (selected[key]) node.textContent = selected[key];
    });
    const focus = area?.value || "all";
    document.querySelectorAll(".bar-row").forEach(row => {
      row.hidden = focus !== "all" && row.dataset.area !== focus;
    });
    const chart = document.querySelector("#activityChart");
    if (chart) chart.setAttribute("aria-label", focus === "all"
      ? "Illustrative activity comparison across all focus areas"
      : "Illustrative activity for " + focus + " only");
  };
  period?.addEventListener("change", render);
  area?.addEventListener("change", render);
  render();
})();