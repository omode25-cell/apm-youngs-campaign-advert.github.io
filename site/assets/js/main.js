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

    navigation.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", closeMenu);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        closeMenu();
        menuButton.focus();
      }
    });

    window.addEventListener("resize", () => {
      if (window.matchMedia("(min-width: 641px)").matches) closeMenu();
    });
  }

  const year = document.querySelector("#year");
  if (year) year.textContent = String(new Date().getFullYear());

  const form = document.querySelector("#interestForm");
  const status = document.querySelector("#formStatus");

  if (form && status) {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (!form.reportValidity()) return;

      const data = Object.fromEntries(new FormData(form).entries());
      const storageKey = "ibadanAnthemInterest";
      let savedEntries = [];

      try {
        const existing = localStorage.getItem(storageKey);
        savedEntries = existing ? JSON.parse(existing) : [];
        if (!Array.isArray(savedEntries)) savedEntries = [];
        savedEntries.push({ ...data, submittedAt: new Date().toISOString() });
        localStorage.setItem(storageKey, JSON.stringify(savedEntries));
        status.textContent = "Saved in this browser on this device only. Your information has not been sent to the project team.";
        form.reset();
      } catch (error) {
        status.textContent = "This browser could not save your entry. No information was sent. Please try again later.";
      }
    });
  }
})();
