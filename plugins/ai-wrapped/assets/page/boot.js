const ready=()=>{const f=()=>{fitAll();document.documentElement.dataset.ready="1"};document.fonts&&document.fonts.ready?document.fonts.ready.then(f):f()};
const sh=(location.hash.match(/^#(share|reel)-([a-z0-9-]+)$/)||[]);
if(sh[1])document.documentElement.dataset.k=sh[2];
if(sh[1]==="share"&&XP[sh[2]]){paused=true;showX(sh[2]);document.documentElement.dataset.shown=sh[2];const f=()=>{fitX();document.documentElement.dataset.ready="1"};document.fonts?document.fonts.ready.then(f):f()}
else if(sh[1]==="share"){document.documentElement.dataset.shown=sh[2];document.documentElement.classList.add("share","solo");$("hdt").textContent=soloTitle;paused=true;const i=Math.max(0,cards.findIndex(c=>c.dataset.k===sh[2]));cards.forEach((el,j)=>el.classList.toggle("on",j===i));cur=i;if(C[i].counter)finalCount();if(C[i].tick)$("dtk").textContent=$("dtk").dataset.final;drawAll();ready()}
else if(sh[1]==="reel"){document.documentElement.classList.add("reel","solo");$("hdt").textContent=soloTitle;$("np").classList.add("playing");paused=true;const i=Math.max(0,cards.findIndex(c=>c.dataset.k===sh[2]));drawAll();document.body.offsetHeight;show(i);ready()}
else if(RL){document.documentElement.classList.add("reel","solo");drawAll();const sg=document.createElement("div");sg.className="segs";sg.setAttribute("aria-hidden","true");sg.innerHTML=C.map(c=>`<i style="--g:${c.dur||7000}"><b></b></i>`).join("");$("frame").appendChild(sg);segFills=[...sg.querySelectorAll("b")];paused=false;document.body.offsetHeight;show(0);requestAnimationFrame(tick);ready()}
else{setPP();show(0);requestAnimationFrame(tick)}
