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
        lga: String(formData.get("lga") || "").trim() || null,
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
  // Native audio controls are supplied by i18n.js so keyboard, touch and assistive
  // technology users receive the browser's tested playback controls.
  const communityAudio = document.querySelector("#community-audio-player");
  const audioStatus = document.querySelector("#audio-player-status");
  if (communityAudio && audioStatus) {
    communityAudio.addEventListener("error", () => {
      audioStatus.textContent = "The Wale Waves recording is not available yet. Add the authorised MP3 at assets/audio/wale-waves-community-announcement.mp3.";
    });
    communityAudio.addEventListener("playing", () => {
      audioStatus.textContent = "Now playing: Wale Waves community announcement.";
    });
    communityAudio.addEventListener("pause", () => {
      if (!communityAudio.ended && communityAudio.currentTime > 0) audioStatus.textContent = "Playback paused.";
    });
    communityAudio.addEventListener("ended", () => {
      audioStatus.textContent = "Playback finished.";
    });
  }

  // Random, non-repeating subject-photo assignment using the 21 images
  // already uploaded to the repository root. Resolve paths from this script so
  // the same URLs work on the GitHub Pages /site/ route.
  const subjectPhotoFiles = [
    "Governor+Seyi+Makinde+-+Photo.jpg",
    "Seyi-Makinde.webp",
    "images.jpeg",
    "images (1).jpeg",
    "images (2).jpeg",
    "images (3).jpeg",
    "images (4).jpeg",
    "images (5).jpeg",
    "images (6).jpeg",
    "images (7).jpeg",
    "images (8).jpeg",
    "images (9).jpeg",
    "images (10).jpeg",
    "images (11).jpeg",
    "images (12).jpeg",
    "images (13).jpeg",
    "images (14).jpeg",
    "images (15).jpeg",
    "images (16).jpeg",
    "images (17).jpeg",
    "images (18).jpeg"
  ];
  const subjectPhotoSlots = subjectPhotoFiles.map(filename =>
    new URL("../../../" + encodeURIComponent(filename), document.currentScript?.src || document.baseURI).href
  );
  const subjectPhotoTargets = [
    ".appreciation-opening",
    ".gratitude-walk-section",
    ".hero-new",
    ".creative-feature",
    ".creative-art",
    ".community-card",
    ".pillar-card",
    ".programme-list article",
    ".phone-stage",
    ".games-rewards",
    ".join-panel"
  ];
  const shuffle = items => {
    const copy=items.slice();
    for(let i=copy.length-1;i>0;i--){
      const j=Math.floor(Math.random()*(i+1));
      [copy[i],copy[j]]=[copy[j],copy[i]];
    }
    return copy;
  };
  const loadSubjectPhotos = async () => {
    const available = await Promise.all(subjectPhotoSlots.map(src => new Promise(resolve => {
      const probe = new Image();
      probe.onload = () => resolve(src);
      probe.onerror = () => resolve(null);
      probe.src = src;
    })));
    const photos=shuffle(available.filter(Boolean));
    if(!photos.length)return;
    const targets=Array.from(document.querySelectorAll(subjectPhotoTargets.join(",")));
    let cursor=0;
    targets.forEach((node,index)=>{
      const src=photos[cursor % photos.length];
      cursor++;
      node.classList.add("subject-image-surface");
      node.style.setProperty("--subject-image",'url("' + src + '")');
      node.dataset.subjectImage=src;
      node.style.backgroundPosition="right 24% center";
      if(node.matches(".makinde-photo")) {
        const img=node.querySelector("img");
        if(img)img.style.objectPosition="78% 25%";
      }
    });
  };
  loadSubjectPhotos();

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

  // Platform forms use the existing backend feedback endpoint. They never
  // claim a submission succeeded when the API is not configured or reachable.
  const apiRoot = () => {
    const raw = String(window.APP_CONFIG?.apiBaseUrl || "").trim();
    return raw.endsWith("/") ? raw.slice(0, -1) : raw;
  };
  const submitPlatformFeedback = async (category, message, consent = true) => {
    const base = apiRoot();
    if (!base) throw new Error("The backend URL is not configured. Nothing has been submitted.");
    const response = await fetch(base + "/api/v1/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ category, message, consent })
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.detail || "The service could not accept this submission.");
    return result;
  };

  const civicQuiz = document.querySelector("#civicQuizForm");
  if (civicQuiz) civicQuiz.addEventListener("submit", async event => {
    event.preventDefault();
    const status = document.querySelector("#civicQuizStatus");
    if (!civicQuiz.reportValidity()) return;
    const data = new FormData(civicQuiz);
    const score = Number(data.get("q1") === "b") + Number(data.get("q2") === "a") + Number(data.get("q3") === "b");
    status.textContent = "Your result: " + score + "/3. Sending anonymous learning feedback…";
    try {
      await submitPlatformFeedback("civic-learning", "Anonymous civic knowledge check: " + score + " out of 3 correct.");
      status.textContent = "Your result: " + score + "/3. Anonymous learning feedback received.";
      civicQuiz.reset();
    } catch (error) {
      status.textContent = "Your result: " + score + "/3. " + error.message;
    }
  });

  const storyForm = document.querySelector("#storyForm");
  if (storyForm) storyForm.addEventListener("submit", async event => {
    event.preventDefault();
    const status = document.querySelector("#storyStatus");
    if (!storyForm.reportValidity()) return;
    const data = new FormData(storyForm);
    const message = "Story title: " + String(data.get("title") || "").trim() +
      "\nCategory: " + String(data.get("type") || "").trim() +
      "\nStory: " + String(data.get("story") || "").trim();
    status.textContent = "Submitting your story for review…";
    try {
      await submitPlatformFeedback("creative-story", message);
      status.textContent = "Your story has been received for review. It is not published automatically.";
      storyForm.reset();
    } catch (error) {
      status.textContent = error.message;
    }
  });

})();