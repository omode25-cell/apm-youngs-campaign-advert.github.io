(() => {
  "use strict";
  const rail=document.querySelector("[data-lew-rail]");
  if(!rail)return;
  document.querySelectorAll("[data-lew-scroll]").forEach(button=>{
    button.addEventListener("click",()=>{
      const direction=Number(button.dataset.lewScroll)||1;
      const card=rail.querySelector(".lew-card");
      const step=card?card.getBoundingClientRect().width+14:340;
      rail.scrollBy({left:direction*step,behavior:window.matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"});
    });
  });
  const countdown=document.querySelector("[data-election-countdown]");
  if(countdown){
    const election=new Date("2026-12-29T08:00:00+01:00");
    const now=new Date();
    const days=Math.ceil((election-now)/86400000);
    countdown.textContent=days>1?days+" DAYS":days===1?"1 DAY":days===0?"TODAY":"29 DEC";
    if(days<0)countdown.textContent="29 DEC";
  }
  rail.addEventListener("keydown",event=>{
    if(event.key==="ArrowRight"||event.key==="ArrowLeft"){
      event.preventDefault();
      rail.scrollBy({left:event.key==="ArrowRight"?340:-340,behavior:"smooth"});
    }
  });
})();