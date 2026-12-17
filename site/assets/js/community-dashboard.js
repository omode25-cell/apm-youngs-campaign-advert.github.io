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
  const apiBase = (window.APP_CONFIG && window.APP_CONFIG.apiBaseUrl || "").replace(/\\/$/, "");
  const metaStatus = document.querySelector("#meta-status");
  const fmtTime = value => value ? new Date(value).toLocaleString() : "unavailable";
  async function refreshMeta() {
    const note = document.querySelector("#meta-note");
    if (!apiBase) {
      if (metaStatus) metaStatus.textContent = "API URL NOT CONFIGURED";
      if (note) note.textContent = "The backend URL is not configured in assets/js/config.js. Live Meta figures will appear after the API is deployed and connected.";
      return;
    }
    try {
      const response = await fetch(apiBase + "/api/v1/public/meta/hashtags", {cache:"no-store"});
      if (!response.ok) throw new Error("API returned " + response.status);
      const result = await response.json();
      if (metaStatus) metaStatus.textContent = result.status === "connected" ? "META SNAPSHOT AVAILABLE" : "WAITING FOR FIRST SYNC";
      if (result.status !== "connected" || !result.data) {
        if (note) note.textContent = "The API is reachable, but no successful Meta sync has been stored yet.";
        return;
      }
      const data = result.data;
      const items = data.hashtags || {};
      const renderTag = (tag, prefix) => {
        const item = items[tag] || {};
        const set = (id, value) => { const node = document.getElementById(id); if (node) node.textContent = value; };
        set("meta-" + prefix + "-posts", Number(item.matched_posts || 0).toLocaleString());
        set("meta-" + prefix + "-engagement", "Facebook · Reactions " + Number(item.reactions || 0).toLocaleString() +
          " · Comments " + Number(item.comments || 0).toLocaleString() + " · Shares " + Number(item.shares || 0).toLocaleString());
        const ig = data.instagram?.hashtags?.[tag] || {};
        set("meta-" + prefix + "-instagram", ig.status === "connected"
          ? "Instagram · " + Number(ig.matched_posts || 0).toLocaleString() + " media · Likes " + Number(ig.likes || 0).toLocaleString() + " · Comments " + Number(ig.comments || 0).toLocaleString()
          : "Instagram · awaiting authorised professional-account connection");
        const fbDelta = data.incremental?.facebook?.[tag] || {};
        const igDelta = data.incremental?.instagram?.[tag] || {};
        set("meta-" + prefix + "-delta", "Since last successful check · Facebook +" + Number(fbDelta.new_posts || 0).toLocaleString() +
          " posts · Instagram +" + Number(igDelta.new_posts || 0).toLocaleString() + " media");
      };
      renderTag("#OyoYouthforContinuity", "continuity");
      renderTag("#OyoYouthAppreciationWalk", "walk");
      const check = document.querySelector("#meta-last-check");
      const asof = document.querySelector("#meta-data-asof");
      if (check) check.textContent = "Last API check: " + fmtTime(result.checked_at);
      if (asof) asof.textContent = "Latest Facebook post: " + fmtTime(result.data_as_of) + " · Instagram: " + fmtTime(data.instagram?.data_as_of);
      if (note) note.textContent = (data.notes || []).join(" ");
      const list = document.querySelector("#meta-post-list");
      if (list) {
        list.replaceChildren();
        for (const tag of ["#OyoYouthforContinuity", "#OyoYouthAppreciationWalk"]) {
          for (const post of (items[tag]?.posts || []).slice(0, 3)) {
            if (!post.permalink_url) continue;
            const link = document.createElement("a");
            link.href = post.permalink_url; link.target = "_blank"; link.rel = "noopener noreferrer";
            link.textContent = tag + " · " + fmtTime(post.created_time);
            list.append(link);
          }
        }
      }
    } catch (error) {
      if (metaStatus) metaStatus.textContent = "API UNAVAILABLE";
      if (note) note.textContent = "Could not retrieve the latest Meta report. The last stored snapshot remains in the database; check the backend and Meta sync logs.";
    }
  }
  refreshMeta();
  window.setInterval(refreshMeta, 5 * 60 * 1000);
  period?.addEventListener("change", paint);
  area?.addEventListener("change", paint);
  fetch("../data/community-metrics.json", {cache:"no-store"})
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