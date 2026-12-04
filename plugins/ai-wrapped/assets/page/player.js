const cards=[...document.querySelectorAll(".card")];
cards.forEach(c=>{if(c.dataset.g!=="none"){const cv=document.createElement("canvas");cv.className="glow";cv.setAttribute("aria-hidden","true");c.prepend(cv)}});
const drawAll=()=>cards.forEach(c=>{const cv=c.querySelector(".glow");if(cv)glow(cv,c.dataset.g)});
const FIT=".y26,.num,.t.tl,.holo h3,.holo .st b,.recap .k,.recap ol li,.list strong,.lab,.recap .ft span";
const fitCard=c=>{const box=c.querySelector(".c");if(!box)return;box.style.zoom="";
 c.querySelectorAll(FIT).forEach(el=>{if(!("fs" in el.dataset))el.dataset.fs=el.style.fontSize||"";el.style.fontSize=el.dataset.fs;let fs=parseFloat(getComputedStyle(el).fontSize),n=0;while(el.scrollWidth>el.clientWidth+1&&n<30){fs*=.94;el.style.fontSize=fs+"px";n++}});
 let z=1;while(box.scrollHeight>box.clientHeight+1&&z>.72){z-=.04;box.style.zoom=z}};
const fitAll=()=>cards.forEach(fitCard);
const ro=new ResizeObserver(()=>{drawAll();fitAll()});ro.observe($("frame"));
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(fitAll);

const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
const DUR=C.map(c=>c.dur||7000);let cur=-1,t=0,last=0,paused=reduce,held=false,skip=false,hold=null,raf=0,raf2=0;
const finalCount=()=>{const a=$("adj"),w=$("cw"),el=$("cnt");if(!a)return;const N=+el.dataset.t,q=lvlOf(N);el.textContent=nf(N);a.textContent=q[1];w.style.color=q[2]};
/* le compteur grimpe en échelle logarithmique : chaque palier reste lisible un instant */
const runCount=()=>{const el=$("cnt"),a=$("adj"),w=$("cw"),N=+el.dataset.t;cancelAnimationFrame(raf);if(reduce){finalCount();return}const t0=performance.now(),L=Math.log10(Math.max(N,10));const f=now=>{const k=Math.max(0,Math.min(1,(now-t0-400)/3800)),kk=1-Math.pow(1-k,1.7),v=k>=1?N:N>1e6?10**(6+(L-6)*kk):N*kk;el.textContent=nf(v);const q=lvlOf(v);a.textContent=q[1];w.style.color=q[2];if(k<1)raf=requestAnimationFrame(f)};raf=requestAnimationFrame(f)};
const runTick=()=>{const el=$("dtk");if(!el)return;cancelAnimationFrame(raf2);const n=+el.dataset.to;if(reduce||!n){el.textContent=el.dataset.final;return}const t0=performance.now();const f=now=>{const k=Math.max(0,Math.min(1,(now-t0-700)/2000)),e=1-Math.pow(1-k,3);const d=new Date(Y,0,1+Math.round(n*e));el.textContent=dlong(d);if(k<1)raf2=requestAnimationFrame(f);else el.textContent=el.dataset.final};raf2=requestAnimationFrame(f)};
const setPP=()=>{$("pp").setAttribute("aria-label",paused?S.play:S.pause);$("ppi").innerHTML=paused?'<path d="M5 3l10 6-10 6z"/>':'<rect x="4" y="3" width="3.5" height="12" rx="1"/><rect x="10.5" y="3" width="3.5" height="12" rx="1"/>';$("np").classList.toggle("playing",!paused)};
const show=i=>{i=Math.max(0,Math.min(cards.length-1,i));if(i===cur)return;const prev=cur;cards.forEach(el=>el.classList.remove("in","out","tin","tout"));cards.forEach((el,j)=>el.classList.toggle("on",j===i));
 if(!reduce&&prev>=0&&i===prev+1){const A=cards[prev],B=cards[i];A.classList.add("on");
  if(C[i].tx){A.classList.add("tout");A.dataset.txo=C[i].tx;B.classList.add("tin");const ga=A.querySelector(".glow"),gb=B.querySelector(".glow");if(ga&&gb){const pa=ga.getAnimations()[0],na=gb.getAnimations()[0];if(pa&&na)na.currentTime=pa.currentTime}}
  else{A.classList.add("out");B.classList.add("in")}}
 cur=i;t=0;$("pg").style.transform="scaleX(0)";
 if(C[i].counter)runCount();if(C[i].tick)runTick();$("shr").classList.toggle("on",!!(C[i].share||XP[xmap[C[i].k]]));$("bp").disabled=i===0};
let segFills=null;
const tick=now=>{const dt=last?Math.min(100,now-last):0;last=now;if(!paused&&!held&&cur>=0){t+=dt;$("pg").style.transform=`scaleX(${Math.min(1,t/DUR[cur])})`;if(segFills)segFills.forEach((b,j)=>b.style.transform=`scaleX(${j<cur?1:j===cur?Math.min(1,t/DUR[cur]):0})`);if(t>=DUR[cur]){if(cur<cards.length-1)show(cur+1);else{paused=true;setPP()}}}requestAnimationFrame(tick)};
const go=d=>{if(d>0&&cur===cards.length-1){show(0);paused=reduce;setPP();return}show(cur+d)};
const tap=d=>()=>{if(skip){skip=false;return}go(d)};
$("tl").addEventListener("click",tap(-1));$("tr").addEventListener("click",tap(1));
$("bp").addEventListener("click",()=>go(-1));$("bn").addEventListener("click",()=>go(1));$("back").addEventListener("click",()=>go(-1));
$("pp").addEventListener("click",()=>{paused=!paused;setPP()});
const toast=m=>{const e=$("toast");e.textContent=m;e.classList.add("on");setTimeout(()=>e.classList.remove("on"),1600)};
const recapTxt=()=>S.recapTxt(TTL,Y,kp.map(([a,b])=>`${a} ${b}`).join(", "),projs[0]?.name,ml[0]?.name,ST?.title);
let wasPaused=false;
const exitShare=()=>{document.documentElement.classList.remove("share","solo");$("hdt").textContent=TTL+" "+Y;paused=wasPaused;setPP();drawAll();fitAll()};
const exitX=()=>{document.documentElement.classList.remove("xmode");xpEl.innerHTML="";paused=wasPaused;setPP()};
$("shr").addEventListener("click",async e=>{e.stopPropagation();const xk=xmap[C[cur].k];if(xk&&XP[xk]){if(C[cur].recap){try{await navigator.clipboard.writeText(recapTxt())}catch(_){}}wasPaused=paused;paused=true;setPP();showX(xk);setTimeout(()=>document.addEventListener("click",exitX,{once:true}),100);return}if(C[cur].recap){try{await navigator.clipboard.writeText(recapTxt());toast(S.copied)}catch(_){}}
 wasPaused=paused;paused=true;setPP();if(C[cur].counter)finalCount();if(C[cur].tick){cancelAnimationFrame(raf2);$("dtk").textContent=$("dtk").dataset.final}
 document.documentElement.classList.add("share","solo");$("hdt").textContent=soloTitle;drawAll();fitAll();setTimeout(()=>toast(S.capture),50);
 setTimeout(()=>document.addEventListener("click",exitShare,{once:true}),100)});
document.addEventListener("keydown",e=>{if(document.documentElement.classList.contains("xmode")){if(e.key==="Escape")exitX();return}if(document.documentElement.classList.contains("solo")){if(e.key==="Escape")exitShare();return}if(e.key==="ArrowRight"){e.preventDefault();go(1)}else if(e.key==="ArrowLeft"){e.preventDefault();go(-1)}else if(e.key===" "){e.preventDefault();paused=!paused;setPP()}});
const fr=$("frame");
fr.addEventListener("pointerdown",e=>{if(!e.target.closest(".tap"))return;hold=setTimeout(()=>{held=true},280)});
const up=()=>{clearTimeout(hold);if(held){held=false;skip=true;setTimeout(()=>skip=false,400)}};
fr.addEventListener("pointerup",up);fr.addEventListener("pointercancel",up);fr.addEventListener("pointerleave",up);
