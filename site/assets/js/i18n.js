(() => {
  "use strict";
  const COMMUNITY_AUDIO_SOURCE = ""; // Set by scripts/install_community_audio.py after an authorised MP3 is supplied.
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
  audio.innerHTML='<div class="audio-dock-head"><div class="audio-dock-heading"><span class="eyebrow">IBADAN ANTHEM · MUSIC</span><h2 id="community-audio-title">Ibadan Anthem Music Player</h2></div><div class="audio-dock-actions"><button class="audio-dock-btn audio-minimize-btn" type="button" aria-label="Minimize audio player" title="Minimize player" aria-expanded="true">−</button><button class="audio-dock-btn audio-maximize-btn" type="button" aria-label="Maximize audio player" title="Maximize player" aria-expanded="false" hidden>＋</button></div></div><div class="audio-dock-body"><p id="community-audio-note">Your music player is ready. Playback will begin when an authorised music track is added.</p><audio id="community-audio-player" controls preload="none" aria-label="Ibadan Anthem Music Player"></audio><p class="audio-player-status" id="audio-player-status" role="status" aria-live="polite">Player ready · authorised audio track pending.</p></div>';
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
  const player=audio.querySelector("#community-audio-player");
  if(COMMUNITY_AUDIO_SOURCE){ player.src=COMMUNITY_AUDIO_SOURCE; } else { player.controls=true; player.setAttribute("aria-disabled","true"); }
  const main=document.querySelector("main");
  if(main) main.insertBefore(audio,main.firstChild);

/* Language picker lives inside the expandable navigation menu. */
.nav-links .language-control{display:flex;align-items:center;gap:9px;margin:8px 0 0;padding:13px 10px;border-top:1px solid var(--line);color:var(--muted);font-size:11px;font-weight:850}
.nav-links .language-control select{width:auto;max-width:100%;min-width:145px;border:1px solid var(--line);border-radius:999px;background:#f8faf5;color:var(--ink);padding:8px 12px;font-size:12px}
@media(max-width:900px){
  .nav-links .language-control{justify-content:space-between;margin:8px 0 0;padding:14px 10px 8px}
  .nav-links .language-control>span{display:inline}
  .nav-links .language-control select{width:min(190px,60%);max-width:190px}
}
@media(max-width:680px){
  .nav-links .language-control{margin-top:6px}
  .nav-links .language-control select{width:58%;max-width:190px}
}

  const select=wrap.querySelector("select");
  let saved="en"; try { saved=localStorage.getItem("ibadan-anthem-language")||"en"; } catch {}
  select.value=translations[saved]?saved:"en";
  select.addEventListener("change",()=>apply(select.value));
  apply(select.value);
})();