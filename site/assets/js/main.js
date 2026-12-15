(() => {
  "use strict";
  const menuButton = document.querySelector(".menu-toggle");
  const navigation = document.querySelector("#primary-navigation");
  if (menuButton && navigation) {
    const closeMenu = (restoreFocus = false) => {
      menuButton.setAttribute("aria-expanded", "false");
      menuButton.setAttribute("aria-label", "Open navigation");
      navigation.classList.remove("is-open");
      if (restoreFocus) menuButton.focus();
    };
    menuButton.addEventListener("click", () => {
      const isOpen = menuButton.getAttribute("aria-expanded") === "true";
      menuButton.setAttribute("aria-expanded", String(!isOpen));
      menuButton.setAttribute("aria-label", isOpen ? "Open navigation" : "Close navigation");
      navigation.classList.toggle("is-open", !isOpen);
    });
    navigation.querySelectorAll("a").forEach(link => link.addEventListener("click", () => closeMenu()));
    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && navigation.classList.contains("is-open")) closeMenu(true);
    });
    document.addEventListener("click", event => {
      if (navigation.classList.contains("is-open") &&
          !navigation.contains(event.target) && !menuButton.contains(event.target)) closeMenu();
    });
    window.addEventListener("resize", () => {
      if (window.matchMedia("(min-width: 681px)").matches) closeMenu();
    });
  }

  const year = document.querySelector("#year");
  if (year) year.textContent = String(new Date().getFullYear());

  const safeReadArray = key => {
    try {
      const value = JSON.parse(localStorage.getItem(key) || "[]");
      return Array.isArray(value) ? value : [];
    } catch {
      return [];
    }
  };

  const interestForm = document.querySelector("#interestForm");
  const interestStatus = document.querySelector("#formStatus");
  if (interestForm && interestStatus) {
    interestForm.addEventListener("submit", async event => {
      event.preventDefault();
      if (!interestForm.reportValidity()) return;
      const formData = new FormData(interestForm);
      const entry = {
        name: String(formData.get("name") || "").trim(),
        email: String(formData.get("email") || "").trim(),
        interest: String(formData.get("interest") || "").trim(),
        message: String(formData.get("message") || "").trim(),
        consent: formData.get("consent") === "yes",
        privacy_notice_version: "2026-12-15"
      };
      const apiBaseRaw = String(window.APP_CONFIG?.apiBaseUrl || "");
      const apiBase = apiBaseRaw.endsWith("/") ? apiBaseRaw.slice(0, -1) : apiBaseRaw;
      if (apiBase) {
        interestStatus.textContent = "Submitting securely…";
        try {
          const response = await fetch(apiBase + "/api/v1/participants", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify(entry)
          });
          const result = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(result.detail || "The registration service is unavailable.");
          interestStatus.textContent = "Thank you. Your interest has been received.";
          interestForm.reset();
        } catch (error) {
          interestStatus.textContent = error.message || "Submission failed. Please try again later.";
        }
        return;
      }
      try {
        const key = "ibadanAnthemInterest";
        const entries = safeReadArray(key);
        entries.push({ ...entry, savedAt: new Date().toISOString() });
        localStorage.setItem(key, JSON.stringify(entries.slice(-50)));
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
    const entries = safeReadArray(discussionKey);
    discussionList.replaceChildren();
    if (entries.length === 0) return;
    const heading = document.createElement("p");
    heading.className = "local-discussions-heading";
    heading.textContent = "YOUR SAVED DRAFTS · THIS DEVICE ONLY";
    discussionList.append(heading);
    entries.slice(-3).reverse().forEach(entry => {
      const card = document.createElement("article");
      card.className = "local-post";
      const copy = document.createElement("p");
      copy.textContent = typeof entry.text === "string" ? entry.text : "";
      const date = document.createElement("small");
      const timestamp = Date.parse(entry.savedAt);
      date.textContent = Number.isNaN(timestamp) ? "Saved locally" : new Date(timestamp).toLocaleString();
      card.append(copy, date);
      discussionList.append(card);
    });
  };

  if (discussionText && charCount) {
    const updateCount = () => { charCount.textContent = String(discussionText.value.length); };
    discussionText.addEventListener("input", updateCount);
    updateCount();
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
    discussionForm.addEventListener("submit", async event => {
      event.preventDefault();
      const value = discussionText.value.trim();
      if (!value) { discussionText.focus(); return; }
      const consent = document.querySelector("#discussionConsent");
      if (consent && !consent.checked) { consent.focus(); return; }
      const apiBaseRaw = String(window.APP_CONFIG?.apiBaseUrl || "");
      const apiBase = apiBaseRaw.endsWith("/") ? apiBaseRaw.slice(0, -1) : apiBaseRaw;
      if (apiBase) {
        discussionStatus.textContent = "Submitting feedback securely…";
        try {
          const response = await fetch(apiBase + "/api/v1/feedback", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: value, category: "community-discussion", consent: true })
          });
          const result = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(result.detail || "Feedback service is unavailable.");
          discussionStatus.textContent = "Thank you. Your feedback has been received for review.";
          discussionForm.reset();
          if (charCount) charCount.textContent = "0";
        } catch (error) {
          discussionStatus.textContent = error.message || "Feedback submission failed. Please try again.";
        }
        return;
      }
      try {
        const entries = safeReadArray(discussionKey);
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
  // i18n.js inserts the player after this deferred script; initialize after parsing.
  const initAudioDock=()=>{
    const audioDock=document.querySelector(".community-audio");
    if(audioDock){
      const player=audioDock.querySelector("audio");
      const body=audioDock.querySelector("div");
      if(player&&body){
        const head=document.createElement("div");head.className="audio-dock-head";
        const title=body.querySelector("h2");const eyebrow=body.querySelector(".eyebrow");
        const titleWrap=document.createElement("div");if(eyebrow)titleWrap.append(eyebrow);if(title)titleWrap.append(title);
        const actions=document.createElement("div");actions.className="audio-dock-actions";
        const minimize=document.createElement("button");minimize.className="audio-dock-btn";minimize.type="button";minimize.textContent="−";minimize.setAttribute("aria-label","Minimize audio player");
        const maximize=document.createElement("button");maximize.className="audio-dock-btn";maximize.type="button";maximize.textContent="□";maximize.setAttribute("aria-label","Maximize audio player");maximize.hidden=true;
        actions.append(minimize,maximize);head.append(titleWrap,actions);body.insertBefore(head,body.firstChild);
        const transport=document.createElement("div");transport.className="audio-transport";
        const make=(label,glyph,cls,fn)=>{const b=document.createElement("button");b.type="button";b.className="audio-dock-btn "+(cls||"");b.textContent=glyph;b.setAttribute("aria-label",label);b.title=label;b.addEventListener("click",fn);return b;};
        const play=make("Play","▶","primary",()=>player.play().catch(()=>{}));
        const pause=make("Pause","Ⅱ","",()=>player.pause());
        const stop=make("Stop","■","",()=>{player.pause();player.currentTime=0;});
        transport.append(play,pause,stop);body.append(transport);
        minimize.addEventListener("click",()=>{audioDock.classList.add("is-minimized");minimize.hidden=true;maximize.hidden=false;});
        maximize.addEventListener("click",()=>{audioDock.classList.remove("is-minimized");maximize.hidden=true;minimize.hidden=false;});
        player.addEventListener("ended",()=>{player.currentTime=0;});
      }
    }
  };
  if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",initAudioDock,{once:true});
  else initAudioDock();

  // Sample challenge feedback. Preview answers do not create points or prizes.
  document.querySelectorAll(".challenge-options button").forEach(button=>{
    button.addEventListener("click",()=>{
      const feedback=document.querySelector(".challenge-feedback");
      if(!feedback)return;
      const correct=button.dataset.answer==="right";
      feedback.textContent=correct
        ?"Correct. Checking reliable sources and context helps assess a public claim. This is a preview; no points or rewards are issued."
        :"Not quite. Look for reliable sources and context before sharing a public claim. Try again.";
      feedback.setAttribute("data-result",correct?"correct":"try-again");
    });
  });

})();