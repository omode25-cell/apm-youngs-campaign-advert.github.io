(() => {
  "use strict";
  const apiBase = String(window.APP_CONFIG?.apiBaseUrl || "").replace(/\/$/, "");
  const byId = id => document.getElementById(id);
  const number = value => Number(value || 0).toLocaleString();
  const when = value => value ? new Date(value).toLocaleString() : "not available";
  const tags = ["#OyoYouthforContinuity", "#OyoYouthAppreciationWalk"];
  async function refresh() {
    const status = byId("home-meta-freshness");
    if (!apiBase) {
      if (status) status.textContent = "API URL NOT CONFIGURED · The five-minute Meta worker is scheduled, but live figures require the deployed API, database and Meta credentials.";
      return;
    }
    try {
      const response = await fetch(apiBase + "/api/v1/public/meta/hashtags", {cache:"no-store"});
      if (!response.ok) throw new Error("API " + response.status);
      const result = await response.json();
      if (result.status !== "connected" || !result.data) {
        if (status) status.textContent = "WAITING FOR FIRST SUCCESSFUL META SYNC · No sample counts are displayed.";
        return;
      }
      const data = result.data;
      const fbTags = data.facebook?.hashtags || data.hashtags || {};
      const igTags = data.instagram?.hashtags || {};
      let fbPosts = 0, igPosts = 0, newPosts = 0;
      const intervalSeconds = Number(data.incremental?.interval_seconds || 300);
      const observedRatePerHour = data.incremental?.baseline_available ? (newPosts / intervalSeconds) * 3600 : null;
      tags.forEach((tag, index) => {
        const fb = fbTags[tag] || {};
        const ig = igTags[tag] || {};
        const fbDelta = data.incremental?.facebook?.[tag] || {};
        const igDelta = data.incremental?.instagram?.[tag] || {};
        fbPosts += Number(fb.matched_posts || 0);
        igPosts += Number(ig.matched_posts || 0);
        const tagNew = Number(fbDelta.new_posts || 0) + Number(igDelta.new_posts || 0);
        newPosts += tagNew;
        const prefix = index === 0 ? "continuity" : "walk";
        const state = byId("home-meta-" + prefix + "-state");
        if (state) state.textContent = "Facebook Page: " + number(fb.matched_posts || 0) + " · Instagram public media: " + (data.instagram?.status === "connected" ? number(ig.matched_posts || 0) : "not connected") + " · New since previous check: +" + number(tagNew);
      });
      const fbEng = tags.reduce((a,t)=>{const x=fbTags[t]||{};a.r+=Number(x.reactions||0);a.c+=Number(x.comments||0);a.s+=Number(x.shares||0);return a;},{r:0,c:0,s:0});
      const igEng = tags.reduce((a,t)=>{const x=igTags[t]||{};a.l+=Number(x.likes||0);a.c+=Number(x.comments||0);return a;},{l:0,c:0});
      if (byId("home-fb-posts")) byId("home-fb-posts").textContent = number(fbPosts);
      if (byId("home-fb-engagement")) byId("home-fb-engagement").textContent = "Reactions " + number(fbEng.r) + " · Comments " + number(fbEng.c) + " · Shares " + number(fbEng.s);
      if (byId("home-ig-posts")) byId("home-ig-posts").textContent = data.instagram?.status === "connected" ? number(igPosts) : "Not connected";
      if (byId("home-ig-engagement")) byId("home-ig-engagement").textContent = data.instagram?.status === "connected" ? "Likes " + number(igEng.l) + " · Comments " + number(igEng.c) : "Requires connected Instagram professional account and Meta permissions";
      if (byId("home-new-matches")) byId("home-new-matches").textContent = data.incremental?.baseline_available ? "+" + number(newPosts) : "Baseline pending";
      if (byId("home-delta-note")) byId("home-delta-note").textContent = data.incremental?.baseline_available ? "+" + number(newPosts) + " new matches in " + Math.max(1, Math.round(intervalSeconds / 60)) + " min · observed pace " + number((newPosts / intervalSeconds) * 3600) + " per hour (not a forecast)." : "First successful snapshot saved; rate calculation begins after the next successful run.";
      if (status) status.textContent = "Last successful sync: " + when(result.checked_at) + " · Latest Facebook post: " + when(result.data_as_of) + " · Instagram: " + when(data.instagram?.data_as_of);
    } catch (error) {
      if (status) status.textContent = "LIVE SOCIAL REPORT UNAVAILABLE · The last stored snapshot is retained. Check the API, database and Meta sync logs.";
    }
  }
  refresh();
  window.setInterval(refresh, 5 * 60 * 1000);
})();