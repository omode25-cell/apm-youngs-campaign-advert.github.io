(() => {
  "use strict";
  const root = new URL("../../", document.currentScript.src);
  const sections = [
    ["appreciation","Oyo Youth Say Thank You","assets/images/subjects/images.jpeg"],
    ["gratitude-walk","The Gratitude Walk","assets/images/subjects/images%20(1).jpeg"],
    ["top","Oyo Youth Creative Hub","assets/images/subjects/images%20(2).jpeg"],
    ["election-seats","Oyo State Election Seat Directory","assets/images/subjects/images%20(3).jpeg"],
    ["makinde-record","Public Office Performance Record","assets/images/subjects/Governor%2BSeyi%2BMakinde%2B-%2BPhoto.jpg"],
    ["digital-impact","Youth, Women & Children","assets/images/subjects/images%20(4).jpeg"],
    ["campaign-music","Campaign Music & Creative Audio","assets/images/subjects/images%20(5).jpeg"],
    ["why-mobile","Why Mobile Participation Matters","assets/images/subjects/images%20(6).jpeg"],
    ["games-rewards","Games & Rewards","assets/images/subjects/images%20(7).jpeg"],
    ["community","Find Your Community","assets/images/subjects/images%20(8).jpeg"],
    ["conversations","The Public Square","assets/images/subjects/images%20(9).jpeg"],
    ["live-hashtags","Oyo Youth Hashtag Monitor","Oyo%20Youth%20Creative%20Hub%20Poster.png","hashtags"],
    ["civic-learning","Civic Learning","assets/images/subjects/images%20(10).jpeg"],
    ["stories","Community Stories","assets/images/subjects/images%20(11).jpeg"],
    ["statewide-structure","Statewide Structure","assets/images/subjects/images%20(12).jpeg"],
    ["field-portal","Organiser & Field Portal","assets/images/subjects/images%20(13).jpeg"],
    ["participation-challenge","Participation Challenge","assets/images/subjects/images%20(14).jpeg"],
    ["creative-hub","Creative Hub","assets/images/subjects/images%20(15).jpeg"],
    ["programmes","Programmes & Opportunities","assets/images/subjects/images%20(16).jpeg"],
    ["join","Join the Hub","assets/images/subjects/images%20(17).jpeg"],
    ["advertise","Advertise & Partner","assets/images/subjects/images%20(18).jpeg"]
  ];
  let activePreview = null;
  const closePreview = () => {
    if (!activePreview) return;
    activePreview.remove();
    activePreview = null;
  };
  const showPreview = (section, title, imagePath, slug, x, y) => {
    closePreview();
    const url = new URL("share/" + slug + "/", root).href;
    const panel = document.createElement("aside");
    panel.className = "section-share-preview";
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-label", title + " link preview");
    const heading = document.createElement("strong");
    heading.className = "section-share-preview-title";
    heading.textContent = title;
    const imageLink = document.createElement("a");
    imageLink.href = url;
    imageLink.setAttribute("aria-label", "Open " + title);
    const image = document.createElement("img");
    image.src = new URL(imagePath, root).href;
    image.alt = title + " preview thumbnail";
    image.loading = "lazy";
    imageLink.append(image);
    const actions = document.createElement("div");
    actions.className = "section-share-preview-actions";
    const open = document.createElement("a");
    open.href = url;
    open.textContent = "Open section ↗";
    const copy = document.createElement("button");
    copy.type = "button";
    copy.textContent = "Copy link";
    copy.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(url); copy.textContent = "Copied"; }
      catch { window.prompt("Copy this section link:", url); }
    });
    const close = document.createElement("button");
    close.type = "button";
    close.className = "section-share-preview-close";
    close.setAttribute("aria-label", "Close preview");
    close.textContent = "×";
    close.addEventListener("click", closePreview);
    actions.append(open, copy);
    panel.append(close, heading, imageLink, actions);
    document.body.append(panel);
    const width = Math.min(310, window.innerWidth - 24);
    const left = Math.max(12, Math.min(x, window.innerWidth - width - 12));
    panel.style.left = left + "px";
    panel.style.top = Math.max(12, Math.min(y, window.innerHeight - 330)) + "px";
    activePreview = panel;
    close.focus({ preventScroll: true });
  };
  sections.forEach(([id, title, imagePath, custom]) => {
    const section = document.getElementById(id);
    if (!section) return;
    const slug = custom || id;
    const header = section.querySelector(":scope > .section-heading, :scope > .gratitude-heading, :scope > .creative-top, :scope > header") || section.querySelector("h2")?.parentElement;
    if (!header || header.dataset.sectionPreviewReady) return;
    header.dataset.sectionPreviewReady = "true";
    header.classList.add("section-preview-trigger");
    header.setAttribute("title", "Right-click (or press Shift+F10) for this section's image and share link");
    header.addEventListener("contextmenu", event => {
      event.preventDefault();
      showPreview(section, title, imagePath, slug, event.clientX, event.clientY);
    });
    header.addEventListener("keydown", event => {
      if (event.shiftKey && event.key === "F10") {
        event.preventDefault();
        const rect = header.getBoundingClientRect();
        showPreview(section, title, imagePath, slug, rect.right - 300, rect.bottom + 8);
      }
    });
  });
  document.addEventListener("pointerdown", event => {
    if (activePreview && !activePreview.contains(event.target)) closePreview();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") closePreview();
  });
  window.addEventListener("scroll", closePreview, { passive: true });
})();