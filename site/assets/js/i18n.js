(() => {
  "use strict";
  const COMMUNITY_AUDIO_TRACK_URL = "https://music.amazon.in/tracks/B0BSB9WXZW"; // Official Amazon Music track page for Ibadan Lawa.
  const translations = {
    en: {
      label:"Language", skip:"Skip to main content", nav:["The mobile moment","Find your people","Public square","Creative Hub","Community dashboard"],
      cta:"Join the hub ↗", tagline:"Your phone. Your voice. Our future.",
      audioTitle:"Ibadan Anthem Music Player", audioNote:"Your music player is ready. Playback will begin when an authorised music track is added."
    },
    yo: {
      label:"Èdè", skip:"Fo sí àkóónú pàtàkì", nav:["Àǹfààní fóònù alágbèéká","Wá àwọn ènìyàn rẹ","Ibùdó ìjíròrò gbogbogbòò","Ibùdó Ìṣẹ̀dá","Pátákó àwùjọ"],
      cta:"Darapọ̀ mọ́ wa ↗", tagline:"Fóònù rẹ. Ohùn rẹ. Ọjọ́ iwájú wa.",
      audioTitle:"Ẹrọ orin orin Ibadan Anthem", audioNote:"Ẹrọ orin ti ṣetan. Orin yóò ṣiṣẹ́ nígbà tí a bá fi orin tí a ní àṣẹ sí i."
    },
    saki: {
      label:"Èdè", skip:"Fo sí àkóónú pàtàkì", nav:["Àǹfààní fóònù","Wá àwọn ará rẹ","Ibi ìjíròrò gbogbo ènìyàn","Ibùdó iṣẹ́ ọnà","Ìròyìn àwùjọ"],
      cta:"Wá bá wa ↗", tagline:"Fóònù tìrẹ. Ohùn tìrẹ. Ọjọ́ ọ̀la tiwa.",
      audioTitle:"Ẹrọ orin orin Ibadan Anthem", audioNote:"Ẹrọ orin orin Ibadan Anthem ti ṣetan; orin tí a ní àṣẹ yóò ṣiṣẹ́ nígbà tí a bá fi kún un."
    },
    deep: {
      label:"Èdè ìbílẹ̀", skip:"Lọ sí ojú-ewé pàtàkì", nav:["Ìmúlò ẹ̀rọ alágbèéká","Pàdé àwọn ará wa","Gbọngàn ìjíròrò gbogbo ènìyàn","Ilé iṣẹ́ ọnà àti àṣà","Àkójọpọ̀ ìròyìn àwùjọ"],
      cta:"Darapọ̀ mọ́ ìṣọ̀kan wa ↗", tagline:"Ẹ̀rọ ìbánisọ̀rọ̀ rẹ; ohùn rẹ; ọjọ́ ọ̀la àwa gbogbo.",
      audioTitle:"Ẹrọ orin orin Ibadan Anthem", audioNote:"Ẹrọ orin orin Ibadan Anthem ti ṣetan; orin tí a ní àṣẹ yóò ṣiṣẹ́ nígbà tí a bá fi kún un."
    }
  };
  const navSelectors = [".nav-links a:nth-child(1)",".nav-links a:nth-child(2)",".nav-links a:nth-child(3)",".nav-links a:nth-child(4)",".nav-links a:nth-child(5)"];
  const setText = (selector, value) => { const node=document.querySelector(selector); if(node) node.textContent=value; };
  const apply = code => {
    const t=translations[code] || translations.en;
    document.documentElement.lang = code==="yo" || code==="saki" || code==="deep" ? "yo" : "en";
    setText(".skip-link",t.skip);
    navSelectors.forEach((s,i)=>setText(s,t.nav[i]));
    setText(".header-cta",t.cta);
    const h=document.querySelector(".appreciation-opening h1");
    if(h && h.dataset.defaultText===undefined) h.dataset.defaultText=h.textContent.trim();
    if(h) h.textContent = code === "en" ? "Oyo Youth Say Thank You." : t.tagline;
    setText("#community-audio-title",t.audioTitle);
    setText("#community-audio-note",t.audioNote);
    const headerSelect=document.querySelector("#site-language");
    const footerSelect=document.querySelector("#footer-site-language");
    if(headerSelect) headerSelect.value=code;
    if(footerSelect) footerSelect.value=code;
    try { localStorage.setItem("ibadan-anthem-language",code); } catch {}
  };
  const header=document.querySelector(".header-inner");
  if(!header) return;
  const wrap=document.createElement("label");
  wrap.className="language-control";
  wrap.innerHTML='<span>Language</span><select id="site-language" aria-label="Choose language"><option value="en">English</option><option value="yo">Yorùbá</option><option value="saki">Saki Yorùbá · review</option><option value="deep">Deep Yorùbá · review</option></select>';
  const navigation=header.querySelector("#primary-navigation");
  if(navigation) navigation.appendChild(wrap);
  const audio=document.createElement("section");
  audio.className="community-audio container";
  audio.setAttribute("aria-labelledby","community-audio-title");
  audio.innerHTML='<div class="audio-dock-head"><div class="audio-dock-heading"><span class="eyebrow">IBADAN ANTHEM · MUSIC</span><h2 id="community-audio-title">Ibadan Lawa</h2><p class="audio-track-meta">Wale Waves · feat. Tolu Maintain &amp; Oloye</p></div><div class="audio-dock-actions"><button class="audio-dock-btn audio-minimize-btn" type="button" aria-label="Minimize audio player" title="Minimize player" aria-expanded="true">−</button><button class="audio-dock-btn audio-maximize-btn" type="button" aria-label="Restore music notification" title="Restore player" aria-expanded="false" hidden>＋</button></div></div><div class="audio-dock-body"><p id="community-audio-note">Listen to the official track on Amazon Music. Playback opens in the music service.</p><a class="audio-open-track" id="community-audio-open" href="https://music.amazon.in/tracks/B0BSB9WXZW" target="_blank" rel="noopener noreferrer">▶ Listen to Ibadan Lawa</a><p class="audio-player-status" id="audio-player-status" role="status" aria-live="polite">Ready · Official Amazon Music track · 4:18</p></div>';
  const minimizeButton=audio.querySelector(".audio-minimize-btn");
  const maximizeButton=audio.querySelector(".audio-maximize-btn");
  const setAudioMinimized=minimized=>{
    audio.classList.toggle("is-minimized",minimized);
    minimizeButton.hidden=minimized;
    maximizeButton.hidden=!minimized;
    minimizeButton.setAttribute("aria-expanded",String(!minimized));
    maximizeButton.setAttribute("aria-expanded",String(minimized));
    audio.setAttribute("data-player-state",minimized?"minimized":"expanded");
  };
  minimizeButton.addEventListener("click",()=>setAudioMinimized(true));
  maximizeButton.addEventListener("click",()=>setAudioMinimized(false));
  const openTrack=audio.querySelector("#community-audio-open");
  const status=audio.querySelector("#audio-player-status");
  openTrack.href=COMMUNITY_AUDIO_TRACK_URL;
  openTrack.addEventListener("click",()=>{
    status.textContent="Opening Ibadan Lawa on Amazon Music · Wale Waves";
    setAudioMinimized(true);
  });
  const campaignMusic=document.querySelector("#campaign-music .campaign-music-copy");
  if(campaignMusic && !campaignMusic.querySelector("#ibadan-lawa-track-link")){
    const trackCard=document.createElement("div");
    trackCard.className="ibadan-lawa-track-card";
    trackCard.innerHTML='<p class="eyebrow">FEATURED TRACK · OFFICIAL LISTENING LINK</p><h3>Ibadan Lawa</h3><p>Wale Waves · feat. Tolu Maintain &amp; Oloye · 4:18</p><a class="button button-dark" id="ibadan-lawa-track-link" href="'+COMMUNITY_AUDIO_TRACK_URL+'" target="_blank" rel="noopener noreferrer">▶ Listen to Ibadan Lawa on Amazon Music ↗</a><p class="music-rights-note">Opens the official Amazon Music track. Full playback availability depends on Amazon Music access in your region and account.</p>';
    campaignMusic.appendChild(trackCard);
    trackCard.querySelector("a").addEventListener("click",()=>{
      status.textContent="Opening the official Ibadan Lawa track on Amazon Music.";
      setAudioMinimized(true);
    });
  }
  const main=document.querySelector("main");
  if(main) main.insertBefore(audio,main.firstChild);

  const select=wrap.querySelector("select");
  let saved="en"; try { saved=localStorage.getItem("ibadan-anthem-language")||"en"; } catch {}
  select.value=translations[saved]?saved:"en";
  select.addEventListener("change",()=>apply(select.value));
  const footerSelect=document.querySelector("#footer-site-language");
  if(footerSelect) footerSelect.addEventListener("change",()=>apply(footerSelect.value));
  apply(select.value);
})();