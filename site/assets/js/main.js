(() => {
  "use strict";
  const menuButton = document.querySelector(".menu-toggle");
  const navigation = document.querySelector("#primary-navigation");
  if (menuButton && navigation) {
    const closeMenu = () => {
      menuButton.setAttribute("aria-expanded", "false");
      menuButton.setAttribute("aria-label", "Open navigation");
      navigation.classList.remove("is-open");
    };
    menuButton.addEventListener("click", () => {
      const isOpen = menuButton.getAttribute("aria-expanded") === "true";
      menuButton.setAttribute("aria-expanded", String(!isOpen));
      menuButton.setAttribute("aria-label", isOpen ? "Open navigation" : "Close navigation");
      navigation.classList.toggle("is-open", !isOpen);
    });
    navigation.querySelectorAll("a").forEach(link => link.addEventListener("click", closeMenu));
    document.addEventListener("keydown", event => {
      if (event.key === "Escape") { closeMenu(); menuButton.focus(); }
    });
    window.addEventListener("resize", () => {
      if (window.matchMedia("(min-width: 681px)").matches) closeMenu();
    });
  }
  const year = document.querySelector("#year");
  if (year) year.textContent = String(new Date().getFullYear());

  const interestForm = document.querySelector("#interestForm");
  const interestStatus = document.querySelector("#formStatus");
  if (interestForm && interestStatus) {
    interestForm.addEventListener("submit", event => {
      event.preventDefault();
      if (!interestForm.reportValidity()) return;
      const entry = Object.fromEntries(new FormData(interestForm).entries());
      try {
        const key = "ibadanAnthemInterest";
        const saved = JSON.parse(localStorage.getItem(key) || "[]");
        const entries = Array.isArray(saved) ? saved : [];
        entries.push({ ...entry, submittedAt: new Date().toISOString() });
        localStorage.setItem(key, JSON.stringify(entries));
        interestStatus.textContent = "Saved on this device only. Your details have not been sent to the project team.";
        interestForm.reset();
      } catch {
        interestStatus.textContent = "This browser could not save your entry. No information was sent.";
      }
    });
  }

  const discussionForm = document.querySelector("#discussionForm");
  const discussionText = document.querySelector("#discussionText");
  const discussionStatus = document.querySelector("#discussionStatus");
  const discussionList = document.querySelector("#localDiscussions");
  const charCount = document.querySelector("#charCount");
  const discussionKey = "ibadanAnthemLocalDiscussions";

  const renderDiscussions = () => {
    if (!discussionList) return;
    try {
      const entries = JSON.parse(localStorage.getItem(discussionKey) || "[]");
      discussionList.replaceChildren();
      if (!Array.isArray(entries) || entries.length === 0) return;
      const heading = document.createElement("p");
      heading.className = "local-discussions-heading";
      heading.textContent = "YOUR SAVED DRAFTS · THIS DEVICE ONLY";
      discussionList.append(heading);
      entries.slice(-3).reverse().forEach(entry => {
        const card = document.createElement("article");
        card.className = "local-post";
        const copy = document.createElement("p");
        copy.textContent = entry.text;
        const date = document.createElement("small");
        date.textContent = new Date(entry.savedAt).toLocaleString();
        card.append(copy, date);
        discussionList.append(card);
      });
    } catch {
      discussionList.textContent = "Saved drafts could not be displayed in this browser.";
    }
  };

  if (discussionText && charCount) {
    discussionText.addEventListener("input", () => {
      charCount.textContent = String(discussionText.value.length);
    });
  }
  document.querySelectorAll("[data-prompt]").forEach(button => {
    button.addEventListener("click", () => {
      if (!discussionText) return;
      discussionText.value = button.dataset.prompt || "";
      if (charCount) charCount.textContent = String(discussionText.value.length);
      discussionText.focus();
      discussionText.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  });
  if (discussionForm && discussionText && discussionStatus) {
    discussionForm.addEventListener("submit", event => {
      event.preventDefault();
      const value = discussionText.value.trim();
      if (!value) { discussionText.focus(); return; }
      try {
        const stored = JSON.parse(localStorage.getItem(discussionKey) || "[]");
        const entries = Array.isArray(stored) ? stored : [];
        entries.push({ text: value, savedAt: new Date().toISOString() });
        localStorage.setItem(discussionKey, JSON.stringify(entries.slice(-20)));
        discussionStatus.textContent = "Your draft has been saved on this device only. It has not been published or shared.";
        discussionForm.reset();
        if (charCount) charCount.textContent = "0";
        renderDiscussions();
      } catch {
        discussionStatus.textContent = "This browser could not save your draft. Nothing was published.";
      }
    });
  }
  renderDiscussions();
})();