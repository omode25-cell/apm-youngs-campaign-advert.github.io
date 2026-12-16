(() => {
  "use strict";
  const COMMUNITY_AUDIO_SOURCE = ""; // Set by scripts/install_community_audio.py after an authorised MP3 is supplied.
  const translations = {
    en: {
      label:"Language", skip:"Skip to main content", nav:["The mobile moment","Find your people","Public square","Creative Hub","Community dashboard"],
      cta:"Join the hub ↗", tagline:"Your phone. Your voice. Our future.",
      audioTitle:"Wale Waves community announcement", audioNote:"Shared community audio. Add an authorised recording at assets/audio/wale-waves-community-announcement.mp3. Press play when you are ready."
    },
    yo: {
      label:"Èdè", skip:"Fo sí àkóónú pàtàkì", nav:["Àǹfààní fóònù alágbèéká","Wá àwọn ènìyàn rẹ","Ibùdó ìjíròrò gbogbogbòò","Ibùdó Ìṣẹ̀dá","Pátákó àwùjọ"],
      cta:"Darapọ̀ mọ́ wa ↗", tagline:"Fóònù rẹ. Ohùn rẹ. Ọjọ́ iwájú wa.",
      audioTitle:"Ìkéde àwùjọ Wale Waves", audioNote:"Ohùn ìkéde gbogbogbòò fún àwùjọ. Fi fáìlì tí ẹ ní àṣẹ sí assets/audio/wale-waves-community-announcement.mp3. Tẹ bọ́tìnì ìṣiṣẹ́ nígbà tí o bá fẹ́ gbọ́."
    },
    saki: {
      label:"Èdè", skip:"Fo sí àkóónú pàtàkì", nav:["Àǹfààní fóònù","Wá àwọn ará rẹ","Ibi ìjíròrò gbogbo ènìyàn","Ibùdó iṣẹ́ ọnà","Ìròyìn àwùjọ"],
      cta:"Wá bá wa ↗", tagline:"Fóònù tìrẹ. Ohùn tìrẹ. Ọjọ́ ọ̀la tiwa.",
      audioTitle:"Ìkéde àwùjọ Wale Waves", audioNote:"Ẹ̀dà Yorùbá agbègbè Saki yìí nílò àyẹ̀wò àwọn agbọ́dọ̀gbọ́n èdè agbègbè kí a tó tẹ̀ ẹ́ jáde."
    },
    deep: {
      label:"Èdè ìbílẹ̀", skip:"Lọ sí ojú-ewé pàtàkì", nav:["Ìmúlò ẹ̀rọ alágbèéká","Pàdé àwọn ará wa","Gbọngàn ìjíròrò gbogbo ènìyàn","Ilé iṣẹ́ ọnà àti àṣà","Àkójọpọ̀ ìròyìn àwùjọ"],
      cta:"Darapọ̀ mọ́ ìṣọ̀kan wa ↗", tagline:"Ẹ̀rọ ìbánisọ̀rọ̀ rẹ; ohùn rẹ; ọjọ́ ọ̀la àwa gbogbo.",
      audioTitle:"Ìkéde àwùjọ Wale Waves", audioNote:"Ẹ̀dà Yorùbá ìjìnlẹ̀ yìí jẹ́ àkọ́kọ́ iṣẹ́; kí àwọn onímọ̀ èdè àti àgbàlagbà agbègbè ṣàyẹ̀wò rẹ̀."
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
  const cta=header.querySelector(".header-cta");
  if(cta) header.insertBefore(wrap,cta); else header.appendChild(wrap);
  const audio=document.createElement("section");
  audio.className="community-audio container";
  audio.setAttribute("aria-labelledby","community-audio-title");
  audio.innerHTML='<div class="audio-dock-body"><p class="eyebrow">COMMUNITY AUDIO</p><h2 id="community-audio-title">Wale Waves community announcement</h2><p id="community-audio-note">The authorised recording has not been added yet. The player will activate when the project audio file is installed.</p><audio id="community-audio-player" controls preload="none" aria-label="Wale Waves community announcement"></audio><p class="audio-player-status" id="audio-player-status" role="status" aria-live="polite">Audio not installed. Add the authorised MP3 with scripts/install_community_audio.py.</p></div>';
  const player=audio.querySelector("#community-audio-player");
  if(COMMUNITY_AUDIO_SOURCE){ player.src=COMMUNITY_AUDIO_SOURCE; } else { player.controls=false; player.setAttribute("aria-disabled","true"); }
  const main=document.querySelector("main");
  if(main) main.insertBefore(audio,main.firstChild);
  const select=wrap.querySelector("select");
  let saved="en"; try { saved=localStorage.getItem("ibadan-anthem-language")||"en"; } catch {}
  select.value=translations[saved]?saved:"en";
  select.addEventListener("change",()=>apply(select.value));
  apply(select.value);
})();