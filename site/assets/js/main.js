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

  // Project photographs are used as section and feature-card background artwork.
  // CSS applies tinted overlays so headings, controls and body text remain readable.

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


  // Election seat explorer: office structure is shown immediately; candidate names
  // remain pending until verified nomination records are available.
  const electionDirectory = {
    presidential:{kicker:"LEVEL 01 · FEDERAL",title:"Presidential",copy:"The President is the head of the Federal Executive and serves the Federal Republic of Nigeria. This is the first level in the directory.",candidate:"Presidential candidate",note:"Candidate name, party, running mate and manifesto will appear after official nomination and verification."},
    governorship:{kicker:"LEVEL 02 · OYO STATE",title:"Governorship",copy:"The Governor leads the Oyo State Executive, oversees state ministries and agencies, and is accountable for state-level policy and public services.",candidate:"Oyo State governorship candidate",note:"Candidate profiles will be added after official party nomination and INEC publication."},
    senate:{kicker:"LEVEL 03 · NATIONAL ASSEMBLY",title:"Senatorial seats",copy:"Oyo State is represented in the Senate through Oyo Central, Oyo North and Oyo South senatorial districts.",candidate:"Senatorial candidates",note:"District-by-district candidate names and parties will be listed after official verification."},
    reps:{kicker:"LEVEL 04 · NATIONAL ASSEMBLY",title:"House of Representatives",copy:"Federal constituencies elect members to the House of Representatives. Each profile will identify the constituency, candidate, party and published source.",candidate:"House of Representatives candidates",note:"Constituency-by-constituency candidate listings are pending verified nomination data."},
    assembly:{kicker:"LEVEL 05 · OYO STATE",title:"Oyo State House of Assembly",copy:"State assembly members represent constituencies and perform legislative, oversight and representation functions within Oyo State.",candidate:"State Assembly candidates",note:"Candidate names and constituency details will be populated from official records."},
    local:{kicker:"LEVEL 06 · LOCAL GOVERNMENT",title:"Local Government",copy:"Oyo State has 33 Local Government Areas. The directory will list chairmanship and council-level contests by LGA when the applicable election schedule and nominations are confirmed.",candidate:"Local Government candidates",note:"LGA-specific candidates and party affiliations are not yet loaded."},
    wards:{kicker:"LEVEL 07 · WARD REPRESENTATION",title:"Ward representation",copy:"Ward-level listings will organise councillorship and other applicable local representation by LGA and ward, with source links and nomination status.",candidate:"Ward-level candidates",note:"Ward names, office types and candidate details require confirmation against official electoral records."}
  };
  const electionButtons = document.querySelectorAll("[data-election-level]");
  if (electionButtons.length) {
    electionButtons.forEach(button => button.addEventListener("click", () => {
      const item = electionDirectory[button.dataset.electionLevel];
      if (!item) return;
      electionButtons.forEach(other => {
        const active = other === button;
        other.classList.toggle("is-active", active);
        other.setAttribute("aria-pressed", String(active));
        const icon = other.querySelector("i");
        if (icon) icon.textContent = active ? "−" : "＋";
      });
      document.querySelector("#election-detail-kicker").textContent = item.kicker;
      document.querySelector("#election-detail-title").textContent = item.title;
      document.querySelector("#election-detail-copy").textContent = item.copy;
      const list = document.querySelector("#candidate-list");
      list.replaceChildren();
      const heading = document.createElement("div");
      heading.className = "candidate-list-heading";
      const strong = document.createElement("b"); strong.textContent = "Candidate profiles";
      const state = document.createElement("span"); state.textContent = "Awaiting official confirmation";
      heading.append(strong,state);
      const row = document.createElement("article"); row.className = "candidate-placeholder";
      const avatar = document.createElement("span"); avatar.className = "candidate-avatar"; avatar.textContent = String(item.title.charAt(0));
      const copy = document.createElement("div");
      const name = document.createElement("b"); name.textContent = item.candidate;
      const note = document.createElement("small"); note.textContent = item.note;
      copy.append(name,note);
      const status = document.createElement("span"); status.className = "candidate-status"; status.textContent = "PENDING";
      row.append(avatar,copy,status); list.append(heading,row);
    }));
  }

  // Achievement selector swaps factual copy and photographs together. Videos are
  // embedded only where a matching source video is available.
  const makindeEvents = {
    roads:{status:"COMPLETED AND ONGOING PROJECTS",title:"Roads & transport infrastructure",description:"The Oyo State Feedback Service’s July 2025 project register lists road works across the state. It marks the 76.7 km Iseyin–Fapote–Ogbomoso Road as completed and sections of the 110 km Ibadan Circular Road as ongoing.",facts:[["76.7 km","Iseyin–Fapote–Ogbomoso Road · completed"],["110 km","Ibadan Circular Road · sections ongoing"]],images:[["https://feedbackoysg.com/wp-content/uploads/2025/07/Circular-Road_9-1024x768.jpg","Aerial view of the Ibadan Circular Road project","Ibadan Circular Road"],["https://feedbackoysg.com/wp-content/uploads/2025/07/Oyo-Iseyin-Road-1024x576.jpg","Oyo–Iseyin Road project","Oyo–Iseyin Road"]],source:"https://feedbackoysg.com/completed-and-ongoing-projects-2019-to-july-2025/",sourceLabel:"View project register",video:"",videoTitle:"No road-specific video linked",videoNote:"A matching road-project video has not yet been added. The photo strip and linked public project register are available for review."},
    health:{status:"COMPLETED AND ONGOING PROJECTS",title:"Healthcare facilities & access",description:"The July 2025 project register reports 209 primary healthcare centres renovated or reconstructed, a solarised medical oxygen plant at Jericho Specialist Hospital, and 264 PHCs equipped. The same register also lists additional PHC renovation work as ongoing.",facts:[["209 PHCs","Renovated / reconstructed · reported completed"],["264 PHCs","Equipped across the state · reported completed"]],images:[["https://feedbackoysg.com/wp-content/uploads/2025/07/Solarised-PSA-1024x683.jpeg","Solarised medical oxygen plant at Jericho Specialist Hospital","Jericho oxygen plant"],["https://feedbackoysg.com/wp-content/uploads/2025/07/Oranyan-PHC-Solar-Panels-1024x683.jpeg","Solar panels installed at Oranyan Primary Health Centre","Oranyan PHC solar installation"]],source:"https://feedbackoysg.com/completed-and-ongoing-projects-2019-to-july-2025/",sourceLabel:"View healthcare project register",video:"",videoTitle:"No healthcare-specific video linked",videoNote:"A matching healthcare video has not yet been added. The photo strip and linked public project register are available for review."},
    education:{status:"COMPLETED AND ONGOING PROJECTS",title:"Education & schools",description:"The state project register lists 60 model schools under SUBEB–UBEC, 339 classrooms constructed, 443 classrooms renovated and 90 boreholes installed in the 2019–2022 intervention period. It also records further school projects and recruitment as ongoing.",facts:[["60","Model schools listed under SUBEB–UBEC"],["339 + 443","Classrooms constructed and renovated in the listed intervention"]],images:[["https://feedbackoysg.com/wp-content/uploads/2025/07/DSC08718-1024x576.jpg","College of Agricultural Sciences and Renewable Natural Resources, Iseyin","College of Agricultural Sciences, Iseyin"],["https://feedbackoysg.com/wp-content/uploads/2025/07/LAUTECH-Iseyin-Campus-1024x683.jpg","LAUTECH Iseyin Campus","LAUTECH Iseyin Campus"]],source:"https://feedbackoysg.com/completed-and-ongoing-projects-2019-to-july-2025/",sourceLabel:"View education project register",video:"",videoTitle:"No education-specific video linked",videoNote:"A matching education video has not yet been added. The photo strip and linked public project register are available for review."},
    agriculture:{status:"PROJECTS AND PROGRAMMES REPORTED",title:"Agribusiness & youth training",description:"The project register reports the Fasola Agribusiness Industrial Hub, 30,130 farmers biometrically captured by June 2025, and training for 3,300 youths under the Youth Entrepreneurship in Agribusiness Project (YEAP). Investment and delivery figures should be checked against the source record.",facts:[["3,300 youths","YEAP training reported"],["30,130 farmers","Biometrically captured as of June 2025"]],images:[["https://feedbackoysg.com/wp-content/uploads/2025/07/DSC08718-1024x576.jpg","College of Agricultural Sciences and Renewable Natural Resources, Iseyin","Agricultural sciences college"],["https://feedbackoysg.com/wp-content/uploads/2025/07/Fasola-Agribusiness-Industrial-Hub-1024x683.jpg","Fasola Agribusiness Industrial Hub","Fasola Agribusiness Hub"]],source:"https://feedbackoysg.com/completed-and-ongoing-projects-2019-to-july-2025/",sourceLabel:"View agribusiness project register",video:"m8iWWYDj0P8",videoTitle:"Fasola Agribusiness Industrial Hub project video",videoNote:"Video link surfaced from the Oyo State Feedback Service project register. Video playback is hosted by YouTube."},
    energy:{status:"PROJECT STATUS · OFFICIAL ADDRESS",title:"Energy & public infrastructure",description:"In his 20 June 2025 State of the State Address, Governor Makinde said the first phase of the Oyo State–Elektron Energy 11MW Independent Power Project was commissioned in December 2024 and was powering the state secretariat around the clock, with supply being extended to surrounding communities.",facts:[["11 MW","Independent Power Project · phase one"],["December 2024","First phase commissioning reported"]],images:[["https://feedbackoysg.com/wp-content/uploads/2025/07/Circular-Road_9-1024x768.jpg","Public infrastructure project image","Public infrastructure"],["https://feedbackoysg.com/wp-content/uploads/2025/07/Solarised-PSA-1024x683.jpeg","Solarised infrastructure at a public health facility","Solar-powered public facility"]],source:"https://seyimakinde.com/2025-state-of-the-state-address/",sourceLabel:"Read 2025 State of the State Address",video:"",videoTitle:"No energy-project video linked",videoNote:"A matching energy-project video has not yet been added. The linked State of the State Address provides the administration’s account."}
  };
  const eventSelect = document.querySelector("#makinde-event-select");
  if (eventSelect) {
    const renderMakindeEvent = key => {
      const item = makindeEvents[key];
      if (!item) return;
      document.querySelector("#makinde-event-status").textContent = item.status;
      document.querySelector("#makinde-event-title").textContent = item.title;
      document.querySelector("#makinde-event-description").textContent = item.description;
      const facts = document.querySelector("#makinde-event-facts"); facts.replaceChildren();
      item.facts.forEach(([value,label]) => {const span=document.createElement("span");const b=document.createElement("b");const small=document.createElement("small");b.textContent=value;small.textContent=label;span.append(b,small);facts.append(span);});
      const photos = document.querySelector("#makinde-photo-strip"); photos.replaceChildren();
      item.images.forEach(([src,alt,caption])=>{const figure=document.createElement("figure");const img=document.createElement("img");img.src=src;img.alt=alt;img.loading="lazy";const figcaption=document.createElement("figcaption");figcaption.textContent=caption;figure.append(img,figcaption);photos.append(figure);});
      const source = document.querySelector("#makinde-source-link");source.href=item.source;source.textContent=item.sourceLabel+" ↗";
      document.querySelector("#makinde-video-caption").textContent=item.videoTitle;
      document.querySelector("#makinde-video-note").textContent=item.videoNote;
      const frame = document.querySelector("#makinde-video-frame");frame.replaceChildren();
      if(item.video){const iframe=document.createElement("iframe");iframe.src="https://www.youtube-nocookie.com/embed/"+encodeURIComponent(item.video);iframe.title=item.videoTitle;iframe.loading="lazy";iframe.allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";iframe.referrerPolicy="strict-origin-when-cross-origin";iframe.allowFullscreen=true;frame.append(iframe);}
      else {const placeholder=document.createElement("div");placeholder.className="makinde-video-placeholder";placeholder.textContent="Video not yet linked for this project";frame.append(placeholder);}
    };
    eventSelect.addEventListener("change",()=>renderMakindeEvent(eventSelect.value));
    renderMakindeEvent(eventSelect.value);
  }

})();