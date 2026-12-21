(() => {
  "use strict";

  // Remember the landing-page reading position on this browser and offer a
  // one-tap return to the beginning. Explicit in-page links take priority.
  const landingPositionKey = "ibadanAnthemLandingScroll:" + window.location.pathname;
  let restoreLandingPosition = null;
  try {
    const saved = JSON.parse(localStorage.getItem(landingPositionKey) || "null");
    if (saved && Number.isFinite(saved.y) && saved.y > 80 && !window.location.hash) {
      restoreLandingPosition = Math.max(0, saved.y);
    }
  } catch { /* Storage may be disabled; normal scrolling still works. */ }

  const topButton = document.createElement("button");
  topButton.type = "button";
  topButton.className = "landing-scroll-top";
  topButton.textContent = "↑ Back to top";
  topButton.setAttribute("aria-label", "Return to the top of the landing page");
  topButton.hidden = true;
  document.body.append(topButton);

  const updateTopButton = () => {
    topButton.hidden = window.scrollY < 500;
  };
  let scrollSaveTimer = 0;
  const saveLandingPosition = () => {
    try {
      localStorage.setItem(landingPositionKey, JSON.stringify({
        y: Math.max(0, window.scrollY),
        savedAt: Date.now()
      }));
    } catch { /* Private browsing or storage limits: do not interrupt the page. */ }
  };
  window.addEventListener("scroll", () => {
    updateTopButton();
    window.clearTimeout(scrollSaveTimer);
    scrollSaveTimer = window.setTimeout(saveLandingPosition, 180);
  }, {passive:true});
  window.addEventListener("pagehide", saveLandingPosition);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") saveLandingPosition();
  });
  topButton.addEventListener("click", () => {
    window.scrollTo({top:0, behavior:"smooth"});
    try { localStorage.removeItem(landingPositionKey); } catch { /* Optional storage. */ }
  });

  if (restoreLandingPosition !== null) {
    window.addEventListener("load", () => {
      requestAnimationFrame(() => requestAnimationFrame(() => {
        window.scrollTo({top:restoreLandingPosition, behavior:"instant"});
        updateTopButton();
      }));
    }, {once:true});
  }
  updateTopButton();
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


  // Expandable election directory. One level remains open at a time.
  const electionDirectory = {
    presidential:{
      kicker:"LEVEL 01 · FEDERAL EXECUTIVE",
      title:"President and Vice-President of Nigeria",
      copy:"The President is Head of State and Government. The Vice-President serves as the President’s constitutional deputy.",
      scope:"Current federal executive leadership · 2023–2027 term.",
      seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"],
      profiles:[
        {seat:"President of the Federal Republic of Nigeria",name:"Bola Ahmed Tinubu",role:"President of the Federal Republic of Nigeria",party:"All Progressives Congress (APC)",photos:[{src:"https://statehouse.gov.ng/wp-content/uploads/2025/07/bola-tinubu.jpg",alt:"Official State House portrait of President Bola Ahmed Tinubu"},{src:"https://statehouse.gov.ng/wp-content/uploads/2025/10/Mr-Anders-Holch-Povlsen-of-BESTSELLER-BESTSELLER-FOUNDATION-2.jpg",alt:"President Tinubu at the State House swearing-in ceremony, December 2025"},{src:"https://global.ariseplay.com/amg/www.arise.tv/uploads/2023/06/Bola-Tinubu.jpg",alt:"President Tinubu at an official national ceremony"}],photoAlt:"Official State House portrait of President Bola Ahmed Tinubu",bio:"Bola Ahmed Tinubu is a professional accountant and former senior executive at Mobil Oil Producing, Nigeria, where he rose to Treasurer. He served as Governor of Lagos State from 1999 to 2007 and assumed office as Nigeria’s 16th President on 29 May 2023.",achievements:["Served two terms as Governor of Lagos State (1999–2007).","The State House records the signing of tax and fiscal policy legislation as part of his administration’s federal reform programme."],partner:"Current Vice-President and 2023 running mate: Senator Kashim Shettima.",source:"https://statehouse.gov.ng/team/bola-ahmed-tinubu/"},
        {seat:"Vice-President of the Federal Republic of Nigeria",name:"Kashim Shettima",role:"Vice-President of the Federal Republic of Nigeria",party:"All Progressives Congress (APC)",photos:[{src:"https://statehouse.gov.ng/wp-content/uploads/2025/07/kashim-shettima.jpg",alt:"Official State House portrait of Vice-President Kashim Shettima"},{src:"https://statehouse.gov.ng/wp-content/uploads/2025/10/VP-TO-ACF-6.jpg",alt:"Vice-President Shettima at the Customs Pact opening, November 2025"},{src:"https://pbs.twimg.com/media/G7UDC3-XMAAZS9g.jpg",alt:"Vice-President Shettima at a Federal Executive Council meeting"}],photoAlt:"Official State House portrait of Vice-President Kashim Shettima",bio:"Kashim Shettima is an agricultural economist. He earned a BSc in Agricultural Economics from the University of Maiduguri and an MSc from the University of Ibadan. Before national office, he worked in banking, served as a Borno State commissioner, governed Borno State from 2011 to 2019 and represented Borno Central in the Senate from 2019.",achievements:["Rose to General Manager at Zenith Bank before entering public service.","Served as Governor of Borno State for two terms (2011–2019).","Served as Senator for Borno Central (2019–2023) before becoming Vice-President."],partner:"Current President and 2023 ticket partner: Bola Ahmed Tinubu.",source:"https://statehouse.gov.ng/team/kashim-shettima/"}
      ]
    },
    governorship:{
      kicker:"LEVEL 02 · OYO STATE EXECUTIVE",
      title:"Governor and Deputy Governor of Oyo State",
      copy:"The Governor leads the Oyo State Executive. The Deputy Governor serves as the state’s constitutional deputy.",
      scope:"Current Oyo State executive leadership · 2023–2027 term.",
      seats:["Governor of Oyo State","Deputy Governor of Oyo State"],
      profiles:[
        {seat:"Governor of Oyo State",name:"Oluseyi Abiodun Makinde",role:"Executive Governor of Oyo State",party:"People’s Democratic Party (PDP)",photos:[{src:"https://oyostate.gov.ng/wp-content/uploads/2020/08/seyimakinde.jpg",alt:"Official Oyo State Government portrait of Governor Seyi Makinde"},{src:"https://seyimakinde.com/wp-content/uploads/2023/05/Gala-Night-Jesse-26-1024x682.jpg.webp",alt:"Governor Seyi Makinde speaking at the 2023 Oyo State inauguration gala"},{src:"https://seyimakinde.com/wp-content/uploads/2023/05/Gala-Night-Jesse-15-1024x683.jpg.webp",alt:"Governor Seyi Makinde at the 2023 inauguration gala night"}],photoAlt:"Official Oyo State Government portrait of Governor Seyi Makinde",bio:"Oluseyi Abiodun Makinde is an electrical engineer and business executive from Ibadan. He graduated in Electrical Engineering from the University of Lagos in 1990, worked in the oil and gas sector and founded Makon Engineering and Technical Services. He has served as Governor of Oyo State since 29 May 2019.",achievements:["Established Makon Engineering and Technical Services after working as an engineer in the oil and gas sector.","The Oyo State Government profile records his 2019 election as Governor and lists public-service and professional recognitions."],partner:"Current Deputy Governor: Barrister Bayo Lawal.",source:"https://oyostate.gov.ng/meet-gov-seyi-makinde/"},
        {seat:"Deputy Governor of Oyo State",name:"Barrister Bayo Lawal",role:"Deputy Governor of Oyo State",party:"People’s Democratic Party (PDP) · current Oyo State executive ticket",photos:[{src:"https://officeofthegovernor.oyostate.gov.ng/wp-content/uploads/2020/10/Barrister-Bayo-Lawal-1000x960.jpg",alt:"Official Office of the Governor portrait of Deputy Governor Bayo Lawal"},{src:"https://cdn.businessday.ng/2022/07/Bayo-Lawal.jpg",alt:"Deputy Governor Bayo Lawal at his 2022 swearing-in ceremony"},{src:"https://i0.wp.com/www.westernpost.ng/wp-content/uploads/2022/07/seyi_amakinde_2885276325741827000_4257372073_6_1440x959.jpg?resize=780%2C519&ssl=1",alt:"Deputy Governor Bayo Lawal with Governor Seyi Makinde at the 2022 swearing-in"}],photoAlt:"Official Office of the Governor portrait of Deputy Governor Bayo Lawal",bio:"Barrister Bayo Lawal is a Nigerian lawyer and public administrator. He previously served as Attorney-General of Oyo State and was sworn in as Deputy Governor in July 2022. Radio Nigeria reports that he holds degrees in Economics and Law from the University of Ibadan.",achievements:["Served as Attorney-General of Oyo State before becoming Deputy Governor.","Has served as Deputy Governor since July 2022."],partner:"Current Governor: Engr. Oluseyi Abiodun Makinde.",source:"https://officeofthegovernor.oyostate.gov.ng/team/barrister-bayo-lawal/"}
      ]
    },
    senate:{kicker:"LEVEL 03 · NATIONAL ASSEMBLY",title:"Oyo State senatorial representation",copy:"Oyo State returns three senators to the Senate of the National Assembly, representing its three senatorial districts.",scope:"Three senatorial seats · 2027 INEC final candidate list.",seats:["Oyo Central Senatorial District","Oyo North Senatorial District","Oyo South Senatorial District"],candidateNote:"Only APM candidates recorded in INEC’s final 2027 senatorial register are displayed here. Candidate photographs are not supplied by the register.",registerUrl:"https://www.inecnigeria.org/documents/uploads/2026/10/c7bcba45-c7eb-49a1-8cc9-89d14062dce5-final-list-oyo-senatorial-districts.pdf",registerLabel:"Open official INEC 2027 senatorial register ↗"},
    reps:{kicker:"LEVEL 04 · NATIONAL ASSEMBLY",title:"Federal constituency representation",copy:"Members of the House of Representatives represent federal constituencies and participate in national law-making, oversight and constituency representation.",scope:"14 Oyo State federal constituencies · 2027 INEC final candidate list.",seats:["Afijio / Oyo East / Oyo West / Atiba","Akinyele / Lagelu","Egbeda / Ona-Ara","Ibadan North","Ibadan North East / Ibadan South East","Ibadan North West / Ibadan South West","Ibarapa Central / Ibarapa North","Ido / Ibarapa East","Irepo / Oorelope / Olorunsogo","Iseyin / Itesiwaju / Kajola / Iwajowa","Ogbomoso North / Ogbomoso South / Oriire","Ogo Oluwa / Surulere","Oluyole","Saki East / Saki West / Atisbo"],candidateNote:"Only APM candidates recorded in INEC’s final 2027 House of Representatives register are displayed here, grouped by federal constituency.",registerUrl:"https://www.inecnigeria.org/documents/uploads/2026/10/c45831d4-7d94-4bff-8af2-bd6f1c8b1b78-final-list-oyo-house-of-representatives.pdf",registerLabel:"Open official INEC 2027 House of Representatives register ↗"},
    assembly:{kicker:"LEVEL 05 · OYO STATE LEGISLATURE",title:"Oyo State House of Assembly",copy:"Members of the Oyo State House of Assembly represent state constituencies, make laws for the state and perform oversight of the state executive.",scope:"Oyo State constituency candidates · 2027 INEC final list.",seats:["Afijio","Akinyele I","Akinyele II","Atiba","Egbeda","Ibadan North East I","Ibadan North I","Ibadan North II","Ibadan North West","Ibadan North-East II","Ibadan South West II","Ibadan South-East I","Ibadan South-East II","Ibadan South-West I","Ibarapa East","Ibarapa Central / Ibarapa North","Ido","Irepo / Olorunsogo","Iseyin / Itesiwaju","Iwajowa","Kajola","Lagelu","Ogbomoso North","Ogbomoso South","Ogo-Oluwa / Surulere","Oluyole","Ona-Ara","Oorelope","Oriire","Oyo West / Oyo East","Saki East and Atisbo","Saki West"],candidateNote:"Only APM candidates recorded in INEC’s final 2027 Oyo State House of Assembly register are displayed, grouped by constituency. The INEC register is the reference for spelling and constituency.",registerUrl:"https://www.inecnigeria.org/documents/uploads/2026/11/a752f3ef-224f-4d5b-8ffb-fbfe23436e4a-final-list-oyo-state-house-of-assembly.pdf",registerLabel:"Open official INEC 2027 Oyo State Assembly register ↗"},
    local:{kicker:"LEVEL 06 · LOCAL GOVERNMENT",title:"Local Government Areas of Oyo State",copy:"Explore all 33 Local Government Areas in Oyo State. This is an administrative directory, not a claim that INEC conducts local council elections.",scope:"33 Local Government Areas · administrative directory.",seats:["Afijio","Akinyele","Atiba","Atisbo","Egbeda","Ibadan North","Ibadan North East","Ibadan North West","Ibadan South East","Ibadan South West","Ibarapa Central","Ibarapa East","Ibarapa North","Ido","Irepo","Iseyin","Itesiwaju","Iwajowa","Kajola","Lagelu","Ogbomoso North","Ogbomoso South","Ogo Oluwa","Olorunsogo","Oluyole","Ona Ara","Oorelope","Oriire","Oyo East","Oyo West","Saki East","Saki West","Surulere"],candidateNote:"Selected LGA administrative area. OYSIEC announced its final chairmanship and councillorship candidate list for the 29 December 2026 council elections on 27 October 2026; the detailed list was directed to be displayed at OYSIEC offices. INEC’s 2023 Oyo RAC document is the reference for ward / Registration Area names and centre details. Candidate names are not entered here until the downloadable or displayed official register can be checked.",registerUrl:"https://oysiec.org/blog/oysiec-releases-final-list-of-candidates-for-december-29-elections-4",registerLabel:"Open OYSIEC official 2026 candidate-list announcement ↗",registerExtraUrl:"https://www.inecnigeria.org/documents/resources/rac/OYO.pdf",registerExtraLabel:"Open INEC Oyo ward and Registration Area directory ↗"},
    wards:{kicker:"LEVEL 07 · WARD REPRESENTATION",title:"Ward-level community directory",copy:"Select an LGA to locate its Registration Areas (electoral wards). The official INEC 2023 Oyo RAC document lists ward names and their Registration Area Centre details.",scope:"351 Registration Areas across 33 LGAs · INEC 2023 delimitation and logistics register.",seats:["Afijio","Akinyele","Atiba","Atisbo","Egbeda","Ibadan North","Ibadan North East","Ibadan North West","Ibadan South East","Ibadan South West","Ibarapa Central","Ibarapa East","Ibarapa North","Ido","Irepo","Iseyin","Itesiwaju","Iwajowa","Kajola","Lagelu","Ogbomoso North","Ogbomoso South","Ogo Oluwa","Olorunsogo","Oluyole","Ona Ara","Oorelope","Oriire","Oyo East","Oyo West","Saki East","Saki West","Surulere"],candidateNote:"The selected LGA is the parent area for its wards. INEC’s 2023 Oyo RAC document lists the Registration Area (ward) names and centre details; INEC’s 2023 election report records 351 Registration Areas across Oyo State. Polling-unit assignments and voter-register records are separate and should be checked through INEC’s live voter services. For 2026 local chairmanship and councillorship nominations, the responsible authority is OYSIEC.",registerUrl:"https://www.inecnigeria.org/documents/resources/rac/OYO.pdf",registerLabel:"Open official INEC Oyo ward / Registration Area register ↗",registerExtraUrl:"https://oysiec.org/blog/oysiec-releases-final-list-of-candidates-for-december-29-elections-4",registerExtraLabel:"Open OYSIEC 2026 local-election candidate-list announcement ↗"}
  };

  electionDirectory.presidential.upcomingCandidates = [
      {name:"Bola Ahmed Tinubu",role:"Presidential candidate",party:"APC",runningMate:"Vice-presidential candidate: Kashim Shettima · APC",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Rufai Adekunle Omo-Aje",role:"Presidential candidate",party:"AA",runningMate:"Vice-presidential candidate: Shehu Hussaini · AA",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Omoyele Sowore",role:"Presidential candidate",party:"AAC",runningMate:"Vice-presidential candidate: Haruna Garba Magashi · AAC",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Abubakar Atiku",role:"Presidential candidate",party:"ADC",runningMate:"Vice-presidential candidate: Chibuike Rotimi Amaechi · ADC",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Abbas-bin Aliyu",role:"Presidential candidate",party:"ADP",runningMate:"Vice-presidential candidate: Chinazam Ike · ADP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Oluseyi Abiodun Makinde",role:"Presidential candidate",party:"APM",runningMate:"Vice-presidential candidate: Musa Lawal Daura · APM",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Yusuf Kabiru",role:"Presidential candidate",party:"APP",runningMate:"Vice-presidential candidate: Peace Egobia OfoRdile · APP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Sunday Adenuga",role:"Presidential candidate",party:"BP",runningMate:"Vice-presidential candidate: Usman Turaki Mustapha · BP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Moses Olusoji Adebisi",role:"Presidential candidate",party:"DLA",runningMate:"Vice-presidential candidate: Nafisat Usaku Abubakar · DLA",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Sunday Chibuzo Okereke",role:"Presidential candidate",party:"LP",runningMate:"Vice-presidential candidate: Hajja Bintu Konto · LP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Peter Gregory Obi",role:"Presidential candidate",party:"NDC",runningMate:"Vice-presidential candidate: Mohammed Rabiu Kwankwaso Musa · NDC",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Ada Elizabeth Fredrick Okwori",role:"Presidential candidate",party:"NDP",runningMate:"Vice-presidential candidate: Uchenna Anthony Chukwuemeka · NDP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Nkem Esther Okereke",role:"Presidential candidate",party:"NRM",runningMate:"Vice-presidential candidate: Nasir Muhammed Sulaiman · NRM",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Sandy Ojang Onor",role:"Presidential candidate",party:"PDP",runningMate:"Vice-presidential candidate: Babangida Umaru · PDP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Donald Duke",role:"Presidential candidate",party:"PRP",runningMate:"Vice-presidential candidate: Sule Mohammed · PRP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Adewole Ebenezer Adebayo",role:"Presidential candidate",party:"SDP",runningMate:"Vice-presidential candidate: Usman Muhammed Bugaje · SDP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Peter Ada Agada",role:"Presidential candidate",party:"YPP",runningMate:"Vice-presidential candidate: Patience Ndidi Key · YPP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]},
      {name:"Daniel Daberechukwu Nwanyanwu",role:"Presidential candidate",party:"ZLP",runningMate:"Vice-presidential candidate: Khalid Hassan · ZLP",seats:["President of the Federal Republic of Nigeria","Vice-President of the Federal Republic of Nigeria"]}
  ];
  electionDirectory.governorship.upcomingCandidates = [
      {name:"Oriyomi Hamzat Abdulrahman",role:"Oyo State governorship candidate",party:"A",runningMate:"Deputy-governorship candidate: Adesokan Taiwo Bimpe · A",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Saheed Oladele",role:"Oyo State governorship candidate",party:"AAC",runningMate:"Deputy-governorship candidate: Jaye Damola Tunrayo · AAC",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Taofeek Adegboyega Adegoke",role:"Oyo State governorship candidate",party:"ADC",runningMate:"Deputy-governorship candidate: Salako Aderoju Oladayo · ADC",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Kunle James Olatunji",role:"Oyo State governorship candidate",party:"ADP",runningMate:"Deputy-governorship candidate: Olanrewaju Taofeek · ADP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Sharafadeen Abiodun Alli",role:"Oyo State governorship candidate",party:"APC",runningMate:"Deputy-governorship candidate: Adedeji Adesoji Michael · APC",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Gbolagade Tajudeen Salami",role:"Oyo State governorship candidate",party:"APGA",runningMate:"Deputy-governorship candidate: Oyewole Emmanuel Oyetayo · APGA",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Abimbola Adekanmbi",role:"Oyo State governorship candidate",party:"APM",runningMate:"Deputy-governorship candidate: Salawu Muftau Open · APM",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Ismaila Akinboye Tijani",role:"Oyo State governorship candidate",party:"APP",runningMate:"Deputy-governorship candidate: Faneye Yemisi · APP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Thompson Sola Kareem",role:"Oyo State governorship candidate",party:"LP",runningMate:"Deputy-governorship candidate: Olabode Simeon Bolaji · LP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Yusuf Akim Adebola",role:"Oyo State governorship candidate",party:"NDC",runningMate:"Deputy-governorship candidate: Olowookere Monsurat Ayoade · NDC",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Ibiyemi Otegbeye Taiwo",role:"Oyo State governorship candidate",party:"NDP",runningMate:"Deputy-governorship candidate: Adeniji Seliat Olajumoke · NDP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Adewumi Joseph Ogunjimi",role:"Oyo State governorship candidate",party:"NNPP",runningMate:"Deputy-governorship candidate: Folawiyo Moshood Oladipupo · NNPP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Taofeek Ademola Afolabi",role:"Oyo State governorship candidate",party:"NRM",runningMate:"Deputy-governorship candidate: Oyinola Oluwakemi Toyin · NRM",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Hazeem Ola Gbolarumi",role:"Oyo State governorship candidate",party:"PDP",runningMate:"Deputy-governorship candidate: Aderoju Ademola Emmanuel · PDP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Kazeem Ayandoye Yinusa",role:"Oyo State governorship candidate",party:"PRP",runningMate:"Deputy-governorship candidate: Olaifa Sola Otolola · PRP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Idowu Adedeji Adeyemi",role:"Oyo State governorship candidate",party:"YPP",runningMate:"Deputy-governorship candidate: Adetunji Adeniyi Temitope · YPP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]},
      {name:"Waheed Olanrewaju Azzan",role:"Oyo State governorship candidate",party:"ZLP",runningMate:"Deputy-governorship candidate: Oladokun Ajibola Johnson · ZLP",seats:["Governor of Oyo State","Deputy Governor of Oyo State"]}
  ];
  // Split tickets into seat-specific candidate records. Selecting a deputy seat
  // must show deputy candidates, not repeat the lead candidate list.
  const presidentialTickets = electionDirectory.presidential.upcomingCandidates;
  electionDirectory.presidential.upcomingCandidates = presidentialTickets.flatMap(ticket => {
    const runningMate = ticket.runningMate.replace("Vice-presidential candidate: ", "").split(" · ")[0];
    return [
      {...ticket, seats:["President of the Federal Republic of Nigeria"]},
      {name:runningMate,role:"Vice-presidential candidate",party:ticket.party,
       runningMate:"Presidential ticket: " + ticket.name + " · " + ticket.party,
       seats:["Vice-President of the Federal Republic of Nigeria"]}
    ];
  });
  const governorshipTickets = electionDirectory.governorship.upcomingCandidates;
  electionDirectory.governorship.upcomingCandidates = governorshipTickets.flatMap(ticket => {
    const runningMate = ticket.runningMate.replace("Deputy-governorship candidate: ", "").split(" · ")[0];
    return [
      {...ticket, seats:["Governor of Oyo State"]},
      {name:runningMate,role:"Deputy-governorship candidate",party:ticket.party,
       runningMate:"Governorship ticket: " + ticket.name + " · " + ticket.party,
       seats:["Deputy Governor of Oyo State"]}
    ];
  });

  electionDirectory.senate.upcomingCandidates = [
    ["Jimoh Shakirulahi Orankan","A","Oyo Central"],["Kamil Akinlabi Mudashiru","ADC","Oyo Central"],["Hammed Abimbola","ADP","Oyo Central"],["Akintunde Yunus Abiodun","APC","Oyo Central"],["Oguntoyinbo Olufemi Ajadi","APM","Oyo Central"],["Adeyeye Abiodun","LP","Oyo Central"],["Salawu Akeem","NDC","Oyo Central"],["Adediji-Ogunsanya Funmilayo Ayonade","NDP","Oyo Central"],["Olunloyo Ayobami Akinyode","PDP","Oyo Central"],["Akinpade Temitope Folashade","PRP","Oyo Central"],["Olatunji Alade Ismaila","SDP","Oyo Central"],
    ["Muslim Yisa Yusuff","A","Oyo North"],["Agoro Lanre Adehirah","ADC","Oyo North"],["Ige Salawudeen Adeyemi","ADP","Oyo North"],["Ogunesan Hannah Olawumi","APC","Oyo North"],["Peller Shina Abiola","APM","Oyo North"],["Owoyemi Obafemi Emmanuel","LP","Oyo North"],["Ojekunle Abigail Olanike","NDC","Oyo North"],["Adeoye Beulah Olufemi Ayodeji","PDP","Oyo North"],["Taiwo Ajiboye","PRP","Oyo North"],["Adeboye Braheem Saheed","SDP","Oyo North"],["Obisesan David Oluwafemi","YPP","Oyo North"],["Ojo James","ZLP","Oyo North"],
    ["Owolabi Oludare Amos","A","Oyo South"],["Kolawole Dayo","AA","Oyo South"],["Lukman Adeola Adetunji","ADC","Oyo South"],["Oloyede Esther","ADP","Oyo South"],["Oseni Abasi Aderemi","APC","Oyo South"],["Adedeji Stanley Olajide","APM","Oyo South"],["Oni Ayobami Opeyemi","LP","Oyo South"],["Adoyi Paul Oche","NDC","Oyo South"],["Oluwafemi Akinola Solomon","NNPP","Oyo South"],["Omotosho Taohfeed Adekunle","NRM","Oyo South"],["Sarumi-Aliyu Caroline Bolanle","PDP","Oyo South"],["Abdulateef Gbolagade","PRP","Oyo South"],["Baale Ayoade Raimi","SDP","Oyo South"],["Akinola Olanrewaju","YPP","Oyo South"],["Oladimeji Theophilus Oluwasegun","ZLP","Oyo South"]
  ].map(([name,party,district]) => ({
    name, party, role:"2027 senatorial candidate · " + district,
    seats:[district + " Senatorial District"]
  }));

  // APM-only candidate records transcribed from the official INEC 2027 Oyo registers.
  electionDirectory.reps.upcomingCandidates = [
    ["ASHAMU NURUDEEN TEMILOLU","Afijio / Oyo East / Oyo West / Atiba"],
    ["ADEGOKE TOHEEB ADEKUNLE","Akinyele / Lagelu"],
    ["OLADIMEJI EZEKIEL TEMITOPE","Egbeda / Ona-Ara"],
    ["OYEKUNLE FOLA SUNDAY","Ibadan North"],
    ["ADIGUN ABASS ADEKUNLE","Ibadan North East / Ibadan South East"],
    ["FAGBEMI STEPHEN AKINTOMIDE","Ibadan North West / Ibadan South West"],
    ["ADEPOJU ANTHONY ADEBAYO","Ibarapa Central / Ibarapa North"],
    ["ADEDEJI KOLAWOLE SHEU","Ido / Ibarapa East"],
    ["ONI ABIODUN JOHN","Irepo / Oorelope / Olorunsogo"],
    ["OYEDEJI NAJIMDEEN OYESHINA","Iseyin / Itesiwaju / Kajola / Iwajowa"],
    ["ADISA-OKE JOHN ABISOYE","Ogbomoso North / Ogbomoso South / Oriire"],
    ["OJO SUNDAY MAKAJUOLA","Ogo Oluwa / Surulere"],
    ["OLATUNJI AKEEM AKINWALE","Oluyole"],
    ["ADEBISI ADENIYI OLABODE","Saki East / Saki West / Atisbo"]
  ].map(([name, seat]) => ({name, party:"APM", role:"APM House of Representatives candidate · 2027", seats:[seat]}));

  electionDirectory.assembly.upcomingCandidates = [
    ["OYEWO OLUWASEUN","Afijio"],
    ["ABIOLA MONSURU OLALEKAN","Akinyele I"],
    ["OLALERE SOLOMON","Akinyele II"],
    ["OYEKOLA GBENGA","Atiba"],
    ["BABALOLA OLASUNKANMI SAMSON","Egbeda"],
    ["BABALOLA ABIODUN","Ibadan North East I"],
    ["OLAJIDE PAT OLUFUNKE COMFORTER","Ibadan North I"],
    ["ADEBAYO BABAJIDE GABRIEL","Ibadan North II"],
    ["GBOLAHAN OLAYINKA ADEWALE","Ibadan North West"],
    ["AKINLOYE YERIMA ABDULRAZAQ ROGER","Ibadan North-East II"],
    ["OLAKUNLE AKINSETE","Ibadan South West II"],
    ["AKANDE MODIU OPEYEMI","Ibadan South-East I"],
    ["OLAYINKA OMIKUNLE AYOBAMI","Ibadan South-East II"],
    ["ADEBISI YUSUF OLADENI","Ibadan South-West I"],
    ["ADEBO EDWARD OGUNDOYIN","Ibarapa East"],
    ["LAWAL LATEEF ADEBARE","Ibarapa Central / Ibarapa North"],
    ["OMOTOSHO OLAYINKA RAFIU","Ido"],
    ["SALIU SARAF ADEEN AYINDE","Irepo / Olorunsogo"],
    ["ADEFABI DASOLA FADIRAN","Iseyin / Itesiwaju"],
    ["BELLO TAJUDEEN OLUFEMI","Iwajowa"],
    ["GEORGE OLUGBENGA ADETUNJI","Kajola"],
    ["OLAJIDE AKINTUNDE EMMANUEL","Lagelu"],
    ["MICHEAL OLUBISI MARGARET","Ogbomoso North"],
    ["ONAOLAPO SANJO ADEDOYIN","Ogbomoso South"],
    ["OGUNDARE ABIDEEN ADEOYE","Ogo-Oluwa / Surulere"],
    ["AKINTAYO WAHEED KOLAWOLE","Oluyole"],
    ["FADEYI ABIODUN ADEREMI","Ona-Ara"],
    ["JIMOH ADISA OLABISI","Oorelope"],
    ["OGUNDELE JOHNSON AKINTOLA","Oriire"],
    ["RAHAMAN OLORUNPOTO CEPHAS","Oyo West / Oyo East"],
    ["SAMINU RILIWAN GBADAMOSI","Saki East and Atisbo"],
    ["SALAUDEEN KABEER ADEBAYO","Saki West"]
  ].map(([name, seat]) => ({name, party:"APM", role:"APM Oyo State House of Assembly candidate · 2027", seats:[seat]}));

  // Official INEC provenance is retained with the candidate data. Register links
  // are exposed in each legislative/local/ward seat detail for public verification.
  electionDirectory.presidential.candidateSource = "https://inecnigeria.org/elections/2027-general-elections-update";
  electionDirectory.presidential.registerUrl = "https://www.inecnigeria.org/documents/uploads/2026/10/b5af9099-864c-4d5e-924d-e1a2c771c529-final-list-presidential.pdf";
  electionDirectory.presidential.registerLabel = "Open official INEC 2027 presidential register ↗";
  electionDirectory.presidential.candidateNote = "Only the APM presidential ticket and its vice-presidential candidate are displayed, as listed in INEC’s final 2027 register.";
  electionDirectory.governorship.candidateSource = "https://www.inecnigeria.org/documents/uploads/2026/10/67453900-d8a3-4c9a-a123-595e678b8529-final-list-oyo-governorship.pdf";
  electionDirectory.governorship.registerUrl = electionDirectory.governorship.candidateSource;
  electionDirectory.governorship.registerLabel = "Open official INEC 2027 Oyo governorship register ↗";
  electionDirectory.governorship.candidateNote = "Only the APM governorship ticket and deputy-governorship candidate are displayed, as listed in INEC’s final 2027 Oyo register.";

  const subjectCarouselImages = [
    {src:"assets/images/subjects/images%20(1).jpeg",alt:"Subject photograph from the existing project image collection"},
    {src:"assets/images/subjects/images%20(2).jpeg",alt:"Subject photograph from the existing project image collection"},
    {src:"assets/images/subjects/images%20(3).jpeg",alt:"Subject photograph from the existing project image collection"},
    {src:"assets/images/subjects/images%20(4).jpeg",alt:"Subject photograph from the existing project image collection"},
    {src:"assets/images/subjects/images%20(5).jpeg",alt:"Subject photograph from the existing project image collection"},
    {src:"assets/images/subjects/images%20(6).jpeg",alt:"Subject photograph from the existing project image collection"}
  ];
  const electionAccordion = document.querySelector("#election-level-accordion");
  if (electionAccordion) {
    const buildElectionDetail = (key, item) => {
      const panel = document.querySelector("#election-detail-" + key);
      if (!panel) return;
      panel.replaceChildren();

      const seatMenu = document.createElement("section");
      seatMenu.className = "election-seat-menu";
      seatMenu.setAttribute("aria-label", item.title + " seat list");
      const menuHeading = document.createElement("div");
      menuHeading.className = "election-seat-menu-heading";
      const menuTitle = document.createElement("h3");
      menuTitle.textContent = "Select a seat";
      const menuHelp = document.createElement("p");
      menuHelp.textContent = "Choose an office or constituency below to view its information.";
      menuHeading.append(menuTitle, menuHelp);

      const seatSelectorWrap = document.createElement("div");
      seatSelectorWrap.className = "election-seat-selector-wrap";
      const seatLabel = document.createElement("label");
      seatLabel.textContent = "Select a seat";
      const seatSelector = document.createElement("select");
      seatSelector.className = "election-seat-selector";
      seatSelector.setAttribute("aria-label", "Select a seat to view details");
      const seatPrompt = document.createElement("option");
      seatPrompt.value = "";
      seatPrompt.textContent = "Choose a seat to view details";
      seatPrompt.selected = true;
      seatSelector.append(seatPrompt);
      const detail = document.createElement("section");
      detail.className = "election-seat-information";
      detail.hidden = true;
      detail.setAttribute("aria-live", "polite");

      const intro = document.createElement("div");
      intro.className = "election-detail-intro";
      const kicker = document.createElement("p");
      kicker.className = "eyebrow";
      kicker.textContent = item.kicker;
      const title = document.createElement("h3");
      const copy = document.createElement("p");
      copy.className = "election-detail-copy";
      copy.textContent = item.copy;
      const scope = document.createElement("p");
      scope.className = "election-detail-scope";
      scope.textContent = item.scope;
      intro.append(kicker, title, copy, scope);

      const candidate = document.createElement("p");
      candidate.className = "election-candidate-note";
      candidate.textContent = item.candidateNote || "Candidate records for this seat are not yet loaded.";
      if (item.registerUrl) {
        const registerLink = document.createElement("a");
        registerLink.href = item.registerUrl;
        registerLink.target = "_blank";
        registerLink.rel = "noopener noreferrer";
        registerLink.className = "election-register-source";
        registerLink.textContent = item.registerLabel || "Open official register ↗";
        candidate.append(document.createTextNode(" "), registerLink);
      }
      if (item.registerExtraUrl) {
        const extraRegisterLink = document.createElement("a");
        extraRegisterLink.href = item.registerExtraUrl;
        extraRegisterLink.target = "_blank";
        extraRegisterLink.rel = "noopener noreferrer";
        extraRegisterLink.className = "election-register-source";
        extraRegisterLink.textContent = item.registerExtraLabel || "Open additional official register ↗";
        candidate.append(document.createTextNode(" "), extraRegisterLink);
      }

      const upcomingSection = document.createElement("section");
      upcomingSection.className = "election-upcoming-candidates";
      const upcomingHeading = document.createElement("div");
      upcomingHeading.className = "election-upcoming-heading";
      const upcomingTitle = document.createElement("h4");
      upcomingTitle.textContent = "APM · 2027 CANDIDATES";
      const upcomingNote = document.createElement("p");
      upcomingNote.textContent = "This view shows APM candidates only, as listed in the official INEC 2027 final candidate registers. Current office-holder profiles are shown separately.";
      upcomingHeading.append(upcomingTitle, upcomingNote);
      if (item.registerUrl && (key === "presidential" || key === "governorship")) {
        const upcomingSource = document.createElement("a");
        upcomingSource.href = item.registerUrl;
        upcomingSource.target = "_blank";
        upcomingSource.rel = "noopener noreferrer";
        upcomingSource.className = "election-register-source";
        upcomingSource.textContent = item.registerLabel || "Open official INEC register ↗";
        upcomingHeading.append(upcomingSource);
      }
      const upcomingList = document.createElement("div");
      upcomingList.className = "election-upcoming-list";
      upcomingSection.append(upcomingHeading, upcomingList);

      const gallery = document.createElement("section");
      gallery.className = "election-subject-gallery";
      gallery.setAttribute("aria-label", "Current executive leadership photo carousel");
      const galleryHeading = document.createElement("div");
      galleryHeading.className = "election-gallery-heading";
      const galleryTitle = document.createElement("b");
      galleryTitle.textContent = item.profiles ? "Current executive leadership" : "Subject gallery";
      const galleryCaption = document.createElement("span");
      galleryCaption.textContent = item.profiles ? "Official portraits · select an office below" : "Photographs from the existing project image collection";
      galleryHeading.append(galleryTitle, galleryCaption);
      let galleryImages = item.profiles?.[0]?.photos || subjectCarouselImages;
      const track = document.createElement("div");
      track.className = "election-gallery-track";
      const image = document.createElement("img");
      image.loading = "lazy";
      const imageFrame = document.createElement("div");
      imageFrame.className = "election-gallery-frame";
      imageFrame.append(image);
      const imageCaption = document.createElement("p");
      imageCaption.className = "election-gallery-image-caption";
      const controls = document.createElement("div");
      controls.className = "election-gallery-controls";
      const prev = document.createElement("button");
      prev.type = "button";
      prev.className = "election-gallery-prev";
      prev.setAttribute("aria-label", "Previous leadership photograph");
      prev.textContent = "←";
      const count = document.createElement("span");
      count.className = "election-gallery-count";
      const next = document.createElement("button");
      next.type = "button";
      next.className = "election-gallery-next";
      next.setAttribute("aria-label", "Next leadership photograph");
      next.textContent = "→";
      controls.append(prev, count, next);
      const thumbnails = document.createElement("div");
      thumbnails.className = "election-gallery-thumbnails";
      thumbnails.setAttribute("role", "group");
      thumbnails.setAttribute("aria-label", "Choose a photograph");
      let imageIndex = 0;
      const setImage = index => {
        if (!galleryImages.length) {
          image.hidden = true;
          thumbnails.replaceChildren();
          controls.hidden = true;
          count.textContent = "No photographs";
          imageCaption.textContent = "No verified photographs are available for this subject.";
          return;
        }
        imageIndex = (index + galleryImages.length) % galleryImages.length;
        const photo = galleryImages[imageIndex];
        image.hidden = false;
        image.src = photo.src;
        image.alt = photo.alt;
        imageCaption.textContent = photo.alt;
        count.textContent = String(imageIndex + 1).padStart(2, "0") + " / " + String(galleryImages.length).padStart(2, "0");
        controls.hidden = galleryImages.length < 2;
        thumbnails.replaceChildren();
        galleryImages.forEach((entry, entryIndex) => {
          const thumb = document.createElement("button");
          thumb.type = "button";
          thumb.className = "election-gallery-thumbnail";
          thumb.setAttribute("aria-label", "Show photograph " + (entryIndex + 1) + ": " + entry.alt);
          thumb.setAttribute("aria-pressed", String(entryIndex === imageIndex));
          const preview = document.createElement("img");
          preview.src = entry.src;
          preview.alt = "";
          preview.loading = "lazy";
          preview.decoding = "async";
          thumb.append(preview);
          thumb.addEventListener("click", () => setImage(entryIndex));
          thumbnails.append(thumb);
        });
        thumbnails.hidden = galleryImages.length < 2;
      };
      image.addEventListener("error", () => {
        image.hidden = true;
        imageCaption.textContent = "This photograph could not be loaded. The subject profile remains available below.";
      });
      prev.addEventListener("click", () => setImage(imageIndex - 1));
      next.addEventListener("click", () => setImage(imageIndex + 1));
      track.append(imageFrame);
      gallery.append(galleryHeading, track, imageCaption, thumbnails, controls);
      if (galleryImages.length < 2) controls.hidden = true;
      setImage(0);

      const profileInformation = document.createElement("section");
      profileInformation.className = "election-officeholder-profile";
      const addProfileSection = (headingText, bodyText) => {
        const section = document.createElement("section");
        section.className = "election-profile-section";
        const heading = document.createElement("h4");
        heading.textContent = headingText;
        const body = document.createElement("p");
        body.textContent = bodyText;
        section.append(heading, body);
        profileInformation.append(section);
      };
      const renderUpcoming = (seat, profile) => {
        upcomingList.replaceChildren();
        const records = (item.upcomingCandidates || []).filter(record =>
          record.party === "APM" && record.seats.includes(seat)
        );
        upcomingSection.hidden = records.length === 0;
        if (!records.length) return;
        records.forEach((record, recordIndex) => {
          const card = document.createElement("article");
          card.className = "election-upcoming-card";
          const party = document.createElement("span");
          party.className = "election-upcoming-party";
          party.textContent = record.party;
          const name = document.createElement("h5");
          name.textContent = record.name;
          const role = document.createElement("p");
          role.textContent = record.role;
          card.append(party, name, role);
          if (record.runningMate) {
            const mate = document.createElement("p");
            mate.className = "election-upcoming-running-mate";
            mate.textContent = record.runningMate;
            card.append(mate);
          }

          const view = document.createElement("button");
          view.type = "button";
          view.className = "election-candidate-view";
          view.textContent = "View candidate details";
          view.setAttribute("aria-expanded", "false");
          const candidateDetails = document.createElement("section");
          candidateDetails.className = "election-candidate-details";
          candidateDetails.hidden = true;
          candidateDetails.setAttribute("aria-live", "polite");
          candidateDetails.setAttribute("aria-label", "Candidate information for " + record.name);
          const detailsHeading = document.createElement("h6");
          detailsHeading.textContent = "Candidate information";
          const detailsGrid = document.createElement("dl");
          detailsGrid.className = "election-candidate-facts";
          const addFact = (labelText, valueText) => {
            const group = document.createElement("div");
            const label = document.createElement("dt");
            label.textContent = labelText;
            const value = document.createElement("dd");
            value.textContent = valueText;
            group.append(label, value);
            detailsGrid.append(group);
          };
          addFact("Candidate", record.name);
          addFact("Party", record.party);
          addFact("Office / role", record.role);
          addFact("Constituency / seat", seat);
          if (record.runningMate) addFact("Ticket information", record.runningMate);
          const sourceNote = document.createElement("p");
          sourceNote.className = "election-candidate-source-note";
          sourceNote.textContent = "Candidate name, party and seat are shown from the recorded INEC register entry. A biography, personal photograph and additional claims are not displayed unless independently verified and supplied.";
          candidateDetails.append(detailsHeading, detailsGrid, sourceNote);
          view.addEventListener("click", () => {
            const stableScrollTop = window.scrollY;
            const rootStyle = document.documentElement.style;
            const bodyStyle = document.body.style;
            const previousScrollBehavior = rootStyle.scrollBehavior;
            const previousRootAnchor = rootStyle.getPropertyValue("overflow-anchor");
            const previousRootPriority = rootStyle.getPropertyPriority("overflow-anchor");
            const previousBodyAnchor = bodyStyle.getPropertyValue("overflow-anchor");
            const previousBodyPriority = bodyStyle.getPropertyPriority("overflow-anchor");

            // Lock the document scrollport before changing the card height.
            // !important prevents other page rules from re-enabling anchoring.
            rootStyle.scrollBehavior = "auto";
            rootStyle.setProperty("overflow-anchor", "none", "important");
            bodyStyle.setProperty("overflow-anchor", "none", "important");
            const opening = candidateDetails.hidden;
            candidateDetails.hidden = !opening;
            view.setAttribute("aria-expanded", String(opening));
            view.textContent = opening ? "Close candidate details" : "View candidate details";

            // Force the changed layout to commit, then restore scroll instantly.
            void candidateDetails.getBoundingClientRect().height;
            view.focus({ preventScroll: true });
            document.documentElement.scrollTop = stableScrollTop;
            document.body.scrollTop = stableScrollTop;
            window.scrollTo({ top: stableScrollTop, left: 0, behavior: "instant" });

            requestAnimationFrame(() => {
              void document.documentElement.offsetHeight;
              window.scrollTo({ top: stableScrollTop, left: 0, behavior: "instant" });
              requestAnimationFrame(() => {
                window.scrollTo({ top: stableScrollTop, left: 0, behavior: "instant" });
                rootStyle.scrollBehavior = previousScrollBehavior;
                if (previousRootAnchor) rootStyle.setProperty("overflow-anchor", previousRootAnchor, previousRootPriority);
                else rootStyle.removeProperty("overflow-anchor");
                if (previousBodyAnchor) bodyStyle.setProperty("overflow-anchor", previousBodyAnchor, previousBodyPriority);
                else bodyStyle.removeProperty("overflow-anchor");
              });
            });
          });
          card.append(view, candidateDetails);
          upcomingList.append(card);
        });
      };
      const renderProfile = profile => {
        profileInformation.replaceChildren();
        if (!profile) {
          profileInformation.hidden = true;
          candidate.hidden = false;
          return;
        }
        profileInformation.hidden = false;
        candidate.hidden = true;
        galleryImages = profile.photos;
        setImage(0);
        const party = document.createElement("p");
        party.className = "election-officeholder-party";
        party.textContent = "CURRENT OFFICE-HOLDER · PARTY: " + profile.party;
        profileInformation.append(party);
        addProfileSection("Biography", profile.bio);
        addProfileSection("Documented public record and achievements", profile.achievements.join(" "));
        const partnerHeading = key === "presidential" ? (profile.role.startsWith("President") ? "Current running mate / vice-presidential partner" : "Current presidential ticket partner") : (profile.role.startsWith("Deputy") ? "Current Governor" : "Current Deputy Governor");
        addProfileSection(partnerHeading, profile.partner);

      };
            const back = document.createElement("button");
      back.type = "button";
      back.className = "election-seat-back";
      back.textContent = "← Back to seat list";
      back.addEventListener("click", () => {
        detail.hidden = true;
        seatMenu.hidden = false;
        const active = seats.querySelector(".election-seat-card[aria-pressed='true']");
        if (active) active.focus();
      });
      detail.append(back, gallery, intro, profileInformation, upcomingSection, candidate);

      item.seats.forEach((seat, index) => {
        const option = document.createElement("option");
        option.value = String(index);
        option.textContent = String(index + 1).padStart(2, "0") + " · " + seat;
        seatSelector.append(option);
      });
      seatSelector.addEventListener("change", () => {
        const selectedIndex = Number(seatSelector.value);
        if (seatSelector.value === "" || !Number.isInteger(selectedIndex) || !item.seats[selectedIndex]) {
          detail.hidden = true;
          return;
        }
        const seat = item.seats[selectedIndex];
        const profile = item.profiles?.find(entry => entry.seat === seat) || null;
        title.textContent = profile ? profile.name + " — " + profile.role : seat;
        detail.hidden = false;
        if (profile) {
          gallery.hidden = false;
          copy.textContent = "Selected current office-holder: " + profile.name + ". Biography, party, public record and executive partner are shown below.";
          scope.textContent = "CURRENT OFFICE-HOLDER · " + profile.role;
        } else {
          // Never present unrelated project photographs as portraits of a candidate.
          // Candidate galleries will appear only when verified subject images are supplied.
          gallery.hidden = true;
          copy.textContent = item.copy;
          scope.textContent = item.scope;
        }
        renderProfile(profile);
        renderUpcoming(seat, profile);
      });
      seatLabel.htmlFor = "election-seat-select-" + key;
      seatSelector.id = "election-seat-select-" + key;
      seatSelectorWrap.append(seatLabel, seatSelector);
      seatMenu.append(menuHeading, seatSelectorWrap);
      panel.append(seatMenu, detail);
    };
    Object.entries(electionDirectory).forEach(([key,item])=>buildElectionDetail(key,item));
    electionAccordion.querySelectorAll(".election-level-item").forEach(details=>{
      details.addEventListener("toggle",()=>{
        if(!details.open)return;
        electionAccordion.querySelectorAll(".election-level-item").forEach(other=>{
          if(other!==details)other.open=false;
        });
      });
    });
  }

  // Achievement selector swaps factual copy and photographs together. Videos are
  // embedded only where a matching source video is available.
  const makindeAchievements = [{"id":"01","group":"Infrastructure & roads","title":"Construction of Moniya–Iseyin Road"},{"id":"02","group":"Infrastructure & roads","title":"Construction of Oyo–Iseyin Road"},{"id":"03","group":"Infrastructure & roads","title":"Construction of Iseyin–Ogbomoso Road"},{"id":"04","group":"Agriculture, sports & public facilities","title":"Renovation of Fasola Farm"},{"id":"05","group":"Agriculture, sports & public facilities","title":"Renovation of Adamasingba Stadium"},{"id":"06","group":"Agriculture, sports & public facilities","title":"Renovation of Olubadan Stadium"},{"id":"07","group":"Infrastructure & roads","title":"Construction of Olodo Bridge"},{"id":"08","group":"Infrastructure & roads","title":"Construction of Odo-Ona Apata Bridge"},{"id":"09","group":"Infrastructure & roads","title":"Construction of Odo-Ona Kekere Bridge"},{"id":"10","group":"Infrastructure & roads","title":"Construction of General Gas to Iyanan Church Road"},{"id":"11","group":"Agriculture, sports & public facilities","title":"Construction of Iwo Road Terminal"},{"id":"12","group":"Agriculture, sports & public facilities","title":"Construction of Ojoo Terminal"},{"id":"13","group":"Agriculture, sports & public facilities","title":"Construction of Challenge Terminal"},{"id":"14","group":"Energy & public services","title":"Solar plant for Agodi Secretariat"},{"id":"15","group":"Infrastructure & roads","title":"Circular Road Phase 1"},{"id":"16","group":"Infrastructure & roads","title":"Renovation of Ring Road"},{"id":"17","group":"Infrastructure & roads","title":"Renovation of Challenge to Gate Road"},{"id":"18","group":"Infrastructure & roads","title":"Renovation of Molete to Dugbe Road"},{"id":"19","group":"Infrastructure & roads","title":"Renovation of Dugbe to UI Road"},{"id":"20","group":"Infrastructure & roads","title":"Renovation of Beere to UI Junction Road"},{"id":"21","group":"Infrastructure & roads","title":"Road at the back of Recreational Centre"},{"id":"22","group":"Infrastructure & roads","title":"Circular Road Phase 2 (reported under construction)"},{"id":"23","group":"Infrastructure & roads","title":"Okaka–Otu–Igbojaye Road (reported under construction)"},{"id":"24","group":"Energy & public services","title":"Payment of 13 months’ salary to workers"},{"id":"25","group":"Education, employment & aviation","title":"Employment of 20,000 workers"},{"id":"26","group":"Infrastructure & roads","title":"Continuation of General Gas to Olohunda Road"},{"id":"27","group":"Infrastructure & roads","title":"Renovation of Beere to Academy Road"},{"id":"28","group":"Infrastructure & roads","title":"Renovation of Bodija inner roads"},{"id":"29","group":"Infrastructure & roads","title":"Renovation of Beere to Olorunsogo Road"},{"id":"30","group":"Education, employment & aviation","title":"Establishment of LAUTECH Iseyin Campus"},{"id":"31","group":"Education, employment & aviation","title":"Ibadan Airport renovation (reported under construction)"},{"id":"32","group":"Infrastructure & roads","title":"Construction of Airport Road"},{"id":"33","group":"Infrastructure & roads","title":"Continuation of Old Ife Road"},{"id":"34","group":"Infrastructure & roads","title":"Ido–Eruwa Road (reported under construction)"},{"id":"35","group":"Infrastructure & roads","title":"Construction of Omi-Adio to Ido Road"},{"id":"36","group":"Agriculture, sports & public facilities","title":"Ijaye Agricultural Hub (reported under construction)"},{"id":"37","group":"Infrastructure & roads","title":"Construction of Apete–Akufo Road"},{"id":"38","group":"Infrastructure & roads","title":"Reconstruction of New Garage to Apata Road"},{"id":"39","group":"Infrastructure & roads","title":"Continuation of Idi-Ape to Iwo Road"},{"id":"40","group":"Energy & public services","title":"Light Up Oyo State"},{"id":"41","group":"Infrastructure & roads","title":"Dualisation of Eruwa to Igbo-Ora Road"},{"id":"42","group":"Infrastructure & roads","title":"Renovation of Liberty Road"},{"id":"43","group":"Agriculture, sports & public facilities","title":"Construction of Olunloyo Park"}];
  const eventSelect = document.querySelector("#makinde-event-select");
  if (eventSelect) {
    const renderMakindeEvent = key => {
      const item = makindeAchievements.find(entry => "achievement-" + entry.id === key);
      if (!item) return;
      const statusText = /under construction/i.test(item.title)
        ? "STATUS AS DESCRIBED IN SUBMITTED LIST · VERIFY CURRENT POSITION"
        : "PROJECT / INITIATIVE LISTED · STATUS REQUIRES VERIFICATION";
      document.querySelector("#makinde-event-status").textContent = statusText;
      document.querySelector("#makinde-event-title").textContent = item.title.replace(/^\\d+\\. /,"");
      document.querySelector("#makinde-event-description").textContent =
        "Category: " + item.group + ". This item appears in the 43-point achievements list supplied to the project. Its precise scope, dates, delivery status and supporting evidence should be checked against official project records before being presented as completed.";
      const facts = document.querySelector("#makinde-event-facts");
      facts.replaceChildren();
      const fact = document.createElement("span");
      const value = document.createElement("b"); value.textContent = "Item " + item.id + " of 43";
      const label = document.createElement("small"); label.textContent = item.group + " · project-team submitted entry";
      fact.append(value,label); facts.append(fact);
      const photos = document.querySelector("#makinde-photo-strip");
      photos.replaceChildren();
      const figure = document.createElement("figure");
      const placeholder = document.createElement("div");
      placeholder.className = "makinde-media-placeholder";
      placeholder.textContent = "Project photographs for this specific item will appear here when verified images are supplied.";
      const caption = document.createElement("figcaption"); caption.textContent = "Project-specific photo gallery · awaiting verified media";
      figure.append(placeholder,caption); photos.append(figure);
      const source = document.querySelector("#makinde-source-link");
      source.href = "https://feedbackoysg.com/completed-and-ongoing-projects-2019-to-july-2025/";
      source.textContent = "Cross-check Oyo State project register ↗";
      document.querySelector("#makinde-video-caption").textContent = "Project video · awaiting verified link";
      document.querySelector("#makinde-video-note").textContent = "No project-specific video has been matched to this entry yet. A relevant video can be added when its source and project identity are confirmed.";
      const frame = document.querySelector("#makinde-video-frame");
      frame.replaceChildren();
      const videoPlaceholder = document.createElement("div");
      videoPlaceholder.className = "makinde-video-placeholder";
      videoPlaceholder.textContent = "Project-specific video will be displayed here when verified footage is available.";
      frame.append(videoPlaceholder);
    };
    eventSelect.addEventListener("change", () => renderMakindeEvent(eventSelect.value));
    renderMakindeEvent(eventSelect.value);
  }


})();