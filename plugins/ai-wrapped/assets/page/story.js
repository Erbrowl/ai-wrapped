const C=[];const card=(g,k,html,opt={})=>C.push({g,k,html,...opt});
const R=(i,cls="",st="")=>`class="r ${cls}" style="--i:${i}${st?";"+st:""}"`;
const projs=G?.projects||[],models=U?.models||[];
const EX=E?.mode==="extrapolated";
const TOK=E?.total_tokens||U?.total_tokens||0,VAL=EX?0:U?.cost_usd||0;
const hh=S.hh;
const PF=W0.profile||{};
const peakH=PF.peak_hour??null,CHR=PF.chrono??(peakH<5?0:peakH<8?1:peakH<12?2:peakH<17?3:peakH<21?4:5),PLACE=S.places[CHR],FLAVOR=S.hourFlavor[CHR];
const ARC=PF.archetype,ST=ARC||G?.persona;

/* échelle absolue des tokens sur l'année : du simple curieux à l'usage intensif sur abonnement Max */
const LVS=S.lvl(esc(AI));
const LVL=[[0,"#9d97ff"],[1e7,"#5fe0e6"],[1e8,"#c6f04d"],[5e8,"#f6735f"],[1e9,"#9d97ff"],[3e9,"#5fe0e6"],[1e10,"#c6f04d"],[2e10,"#f6735f"],[5e10,"#9d97ff"]].map(([v,c],i)=>[v,LVS[i][0],c,LVS[i][1]]);
const TOOLF=S.tools;
const lvlOf=v=>{let q=LVL[0];for(const z of LVL)if(v>=z[0])q=z;return q};
const barsH=(arr,peak,cls="")=>{const m=Math.max(...arr)||1;return `<div class="bars ${cls}" aria-hidden="true">${arr.map((v,j)=>`<i class="${j===peak?"hot":""}" style="height:${Math.max(2,v/m*100).toFixed(1)}%;--j:${j}"></i>`).join("")}</div>`};
const hourAxis=`<div class="axis" aria-hidden="true">${S.ax.map(x=>`<span>${x}</span>`).join("")}</div>`;
/* équivalents rigolos, calculés à partir des données */
const EQ={};
if(U?.output_tokens)EQ.books=U.books||U.output_tokens/750000;
if(T?.run_hours)EQ.weeks=T.run_hours/40;
if(G?.lines_added)EQ.paper=G.lines_added/50*0.01;
{const m=String(T?.work_streak?.time||"").match(/(\d+)\D+(\d+)/);if(m)EQ.lotr=(+m[1]*60+ +m[2])/726}
const fr1=n=>n.toLocaleString(LOC,{maximumFractionDigits:1});
const cm=n=>n>=100?fr1(n/100)+" m":Math.round(n)+" cm";
const lotr=()=>EQ.lotr>=1?S.lotr(EQ.lotr>=1.5):"";
card("ripple","intro",`<div ${R(0,"orb")}></div><h1 ${R(1,"t tl lav")}>${S.intro(esc(W0.name))}</h1>`,{dur:4500});
const MF=S.months,MA=["janv","févr","mars","avr","mai","juin","juil","août","sept","oct","nov","déc"];
const dlong=d=>S.dlong(d.getDate(),MF[d.getMonth()]);
const parseFr=s=>{const m=String(s||"").match(/^(\d{1,2})(?:er)?\s+([^\s.]+)/);if(!m)return null;const mo=MA.findIndex(a=>m[2].toLowerCase().startsWith(a));return mo<0?null:new Date(Y,mo,+m[1])};
const isoD=s=>{const [a,b,c]=String(s).split("-").map(Number);return new Date(a,b-1,c)};
const fcDate=()=>W0.first_chat?.iso?isoD(W0.first_chat.iso):parseFr(W0.first_chat?.date);
if(W0.first_chat){const d=fcDate();const full=d?dlong(d):esc(W0.first_chat.date);
 card("lv3","debut",`<p ${R(0,"eb cor")}>${S.debutEb}</p><p ${R(1,"num cor","font-size:15cqw")} id="dtk" data-to="${d?Math.round((d-new Date(Y,0,1))/864e5):0}" data-final="${esc(full)}">${d?dlong(new Date(Y,0,1)):full}</p><span ${R(0,"cv late","width:40cqw;height:40cqw;margin:3cqw 0")}>${cover(W0.first_chat.title)}</span><p ${R(1,"sub late")}>${S.firstConv(Y)}</p><h2 ${R(2,"t cor late")}>${esc(W0.first_chat.title)}</h2>`,{tick:true,dur:8000})}
const CH=W0.chat;
if(CH?.conversations){const bm=CH.busiest_month,when=bm?S.chatIn(MF[+bm.month.slice(5)-1]):CH.busiest_day?S.chatOn(esc(CH.busiest_day.date)):"";
 card("lv1","chat",`<p ${R(0,"eb lav")}>${S.chatEb}</p><p ${R(1,"num lav")}>${nf(CH.conversations)}</p><p ${R(2,"lab lav")}>${S.chatLab}</p><p ${R(3,"sub")}>${S.chatSub(nf(CH.messages||0),when)}</p>`)}
if(TOK){
 card("sw3","riche",`<h2 ${R(0,"t tl lime")}>${S.richT}</h2><p ${R(1,"sub")}>${S.richS}</p>`,{dur:3500});
 card("lv2","tokens",`<div id="cw" style="display:contents"><p ${R(0,"eb","font-size:6.4cqw")} id="adj">Hello, world</p><p ${R(0,"num","font-size:11cqw;font-stretch:115%")} id="cnt" data-t="${TOK}">${nf(TOK)}</p><p ${R(1,"lab")}>${S.tokens}</p></div><p ${R(0,"sub after","font-size:4cqw;font-weight:600")}>${lvlOf(TOK)[3]}</p>`,{counter:true,share:true,dur:8000})}
if(U?.output_tokens)card("swirl","livres",`<p ${R(0,"eb lime")}>${S.booksEb}</p><p ${R(1,"num lime")}>${(U.books||U.output_tokens/750000).toLocaleString(LOC,{maximumFractionDigits:0})} ×</p><p ${R(2,"lab lime")}>${S.booksLab}</p><p ${R(3,"sub")}>${S.booksSub(short(U.output_tokens))}</p>`);
if(U?.cache_share)card("purple","cache",`<p ${R(0,"eb")}>${S.cacheEb}</p><p ${R(1,"num")}>${S.pct(Math.round(U.cache_share*100))}</p><p ${R(2,"lab")}>${S.cacheLab}</p>${U.cache_savings_usd?`<p ${R(3,"sub")}>${S.cacheSub(S.usd(nf(U.cache_savings_usd)))}</p>`:""}`);
if(U?.biggest)card("planet","pic",`<p ${R(0,"eb cor")}>${S.picEb}</p><p ${R(1,"num cor","font-size:17cqw")}>${esc(U.biggest.date)}</p><p ${R(2,"lab cor")}>${S.picLab(short(U.biggest.tokens))}</p>${U.daily?.length>4?`<div ${R(3,"cor")}>${barsH(U.daily,U.daily.indexOf(Math.max(...U.daily)),"thin")}</div><p ${R(4,"sub")}>${S.picSub(U.daily.length)}</p>`:""}`);
if(PF.trajectory){const mo=PF.months,v=mo.map(m=>m[1]),k=PF.trajectory.kind,mon=s=>+s.slice(5)-1;
 card("lv1","annee",`<p ${R(0,"eb cor")}>${S.trEb}</p><div ${R(1,"cor")}>${barsH(v,v.indexOf(Math.max(...v)))}<div class="axis" aria-hidden="true"><span>${S.ms[mon(mo[0][0])]}</span><span>${S.ms[mon(mo[mo.length-1][0])]}</span></div></div><h2 ${R(2,"t cor")}>${S.tr[k](k==="rise"?fr1(PF.trajectory.ratio):MF[mon(PF.trajectory.peak)])}</h2>`)}
if(peakH!=null){
 card("rippleB","question",`<h2 ${R(0,"t tl lav")}>${S.qT}</h2><p ${R(1,"sub")}>${S.qS}</p>`,{dur:3500});
 card("ripple2","minuit",`<div ${R(0,"","width:22cqw;height:22cqw;margin-bottom:3cqw")}>${badge("moon")}</div><p ${R(0,"eb lav")}>${S.chrQ[PF.chrono]}</p><p ${R(1,"num lav",`font-size:${peakH===0?20:26}cqw`)}>${hh(peakH)}</p><div ${R(2,"lav")}>${barsH(PF.hours,peakH)}${hourAxis}</div><p ${R(3,"sub")}>${PF.hours_of==="prompts"?S.hourT:S.hourG}</p>`,{share:true})}
if(PF.week){const w=PF.week;
 card("teal","jour",`<p ${R(0,"eb cy")}>${S.dayEb}</p><p ${R(1,"num cy")}>${esc(PF.weekday).replace(/^./,c=>c.toUpperCase())}</p><div ${R(2,"cy")}>${barsH(w,w.indexOf(Math.max(...w)))}<div class="axis" aria-hidden="true">${S.wkAx.map(x=>`<span>${x}</span>`).join("")}</div></div><p ${R(3,"sub")}>${Math.round(PF.weekend_share*100)?S.weLine(S.pct(Math.round(PF.weekend_share*100)),PF.week_kind):S.weNone}</p>`)}
if(U?.sessions){const ag=(U.agents||[]).filter(a=>typeof a==="object");
 card("lv1","sessions",`<p ${R(0,"eb lav")}>${S.sessEb}</p><p ${R(1,"num lav")}>${nf(U.sessions)}</p><p ${R(2,"lab lav")}>${S.sessLab}</p>`);
 if(ag.length>1)card("rippleT","agents",`<h2 ${R(0,"eb cor")}>${S.agentsT}</h2><ol ${R(1,"list")}>${ag.slice(0,5).map((a,i)=>`<li><span class="i">${i+1}</span><div><strong>${esc(a.name)}</strong></div><em>${a.sessions!=null?S.pct(Math.round(a.sessions/U.sessions*100)):""}</em></li>`).join("")}</ol>`)}
else if(U?.agents?.length>1)card("lv1","sessions",`<p ${R(0,"eb lav")}>${S.teamEb}</p><p ${R(1,"num lav")}>${U.agents.length}</p><h2 ${R(2,"t")}>${esc(U.agents.map(a=>a.name||a).join(", "))}</h2>`);
const LGS=T?.prompts?null:W0.logs;
const PR=T?.prompts?T:LGS?.prompts?LGS:null;
if(PR){card("glowc","prompts",`<p ${R(0,"eb cor")}>${S.prEb}</p><p ${R(1,"num cor")}>${nf(PR.prompts)}</p><p ${R(2,"lab cor")}>${S.prLab}</p>`);
 const tl=T?.tools||LGS?.top_tools||[];
 if(PR.per_prompt)card("sw2","actions",`<p ${R(0,"eb lime")}>${S.actEb}</p><p ${R(1,"num lime")}>${PR.per_prompt.toLocaleString(LOC)}</p><p ${R(2,"lab lime")}>${S.actLab}</p>${tl.length?`<ol ${R(3,"list")}>${tl.slice(0,4).map((t,i)=>`<li><span class="i">${i+1}</span><div><strong>${esc(t.name)}</strong></div><em>${nf(t.calls)}</em></li>`).join("")}</ol>`:""}`)}
if(T?.run_hours)card("teal","runs",`<p ${R(0,"eb")}>${S.runEb}</p><p ${R(1,"num")}>${nf(T.run_hours)} h</p><p ${R(2,"lab")}>${S.runLab}</p><p ${R(3,"sub")}>${S.runSub(fr1(EQ.weeks))}</p>`);
if(LGS?.files_edited)card("teal","runs",`<p ${R(0,"eb")}>${S.filesEb}</p><p ${R(1,"num")}>${nf(LGS.files_edited)}</p><p ${R(2,"lab")}>${S.filesLab}</p>`);
if(T?.work_streak)card("sw1","seance",`<div ${R(0,"","width:34cqw;height:34cqw;margin-bottom:5cqw")}>${badge("ring",(()=>{const m=String(T.work_streak.time).match(/(\d+)\D+(\d+)/);return m?Math.min(99,Math.round((+m[1]*60+ +m[2])/14.4)):60})())}</div><p ${R(0,"eb lime")}>${S.seanceEb}</p><p ${R(1,"num lime","font-size:19cqw")}>${esc(T.work_streak.time)}</p><p ${R(2,"lab lime")}>${S.seanceLab}</p><p ${R(3,"sub")}>${lotr()||S.on(esc(T.work_streak.date))}</p>`,{share:true});
else if(LGS?.longest_h>=3)card("sw1","seance",`<p ${R(0,"eb lime")}>${S.longEb}</p><p ${R(1,"num lime")}>${Math.round(LGS.longest_h)} h</p><p ${R(2,"lab lime")}>${S.longLab}</p><p ${R(3,"sub")}>${S.longSub(esc(LGS.longest_date))}</p>`,{share:true});
/* statut : l'archétype d'agent quand il existe, sinon le persona git ; avec les deux, le persona en seconde ligne */
if(ST){
 card("purple","etincelles",`${place("term",4,13,34,-12,0)}${place("branch",64,11,28,10,1.2)}${place("heart",8,63,26,-8,2)}${place("mug",60,64,30,8,.6)}${place("bolt",40,80,18,14,1.6)}<h2 ${R(0,"t tl")}>${S.sparkT(esc(AI))}</h2><p ${R(1,"sub")}>${S.sparkS}</p>`,{dur:4500});
 card("stars","statut",`<svg ${R(0,"","width:64cqw;height:50cqw")} viewBox="0 0 200 160" aria-hidden="true" id="docs"></svg><p ${R(1,"eb lav")}>${S.statusEb}</p><h2 ${R(2,"t tl lav")}>${esc(ST.title)}</h2><p ${R(3,"sub")}>${esc(ST.text)}</p>${ARC&&G?`<p ${R(4,"sub")}>${S.gitAlso(esc(G.persona.title).replace(/^./,c=>c.toLowerCase()))}</p>`:""}`,{share:true})}
if(G){
 card("lv2","commits",`<p ${R(0,"eb lime")}>${S.codeEb}</p><p ${R(1,"num lime")}>${nf(G.commits)}</p><p ${R(2,"lab lime")}>${S.commits}</p><p ${R(3,"sub")}>${S.codeSub(nf(G.lines_added),cm(EQ.paper))}</p>`);
 card("planet","heure",`<p ${R(0,"eb lav")}>${S.peakEb}</p><p ${R(1,"num lav")}>${hh(G.peak_hour)}</p><p ${R(2,"sub")}>${S.peakSub(nf(G.night))}</p>`);
 const cur=G.streak.current,lon=G.streak.longest;
 card("sw2","serie",`<p ${R(0,"eb lime")}>${cur>=lon?S.streakCur:S.streakLong}</p><p ${R(1,"num lime")}>${S.days(lon)}</p><p ${R(2,"lab lime")}>${S.streakLab}</p>${cur>=lon?`<p ${R(3,"sub")}>${S.streakSub}</p>`:""}`);
 if(projs.length>=3){
  card("dark","rebours",`<h2 ${R(0,"t tl cor")}>${S.cdT(nf(G.commits))}</h2><p ${R(1,"sub")}>${S.cdS}</p>`,{dur:4500});
  [2,1].forEach(i=>card(i===1?"glowc":"dark","n"+(i+1),`<span ${R(0,"cv big")}>${cover(projs[i].name)}</span><p ${R(1,"eb")}>${S.no(i+1)}</p><h2 ${R(1,"t tl")}>${esc(projs[i].name)}</h2><p ${R(2,"sub")}>${S.nCommits(nf(projs[i].commits))}</p>`,{dur:4500}));
  card("sw1","n1",`<span ${R(0,"cv big")}>${cover(projs[0].name)}</span><p ${R(1,"eb")}>${S.favProj}</p><h2 ${R(1,"t tl lime")}>${esc(projs[0].name)}</h2><p ${R(2,"sub")}>${S.projShare(S.pct(Math.round(projs[0].commits/G.commits*100)))}</p>`);
  card("lv3","top-projets",`<h2 ${R(0,"eb")}>${S.topProj}</h2><ol ${R(1,"list covlist")}>${projs.slice(0,5).map((p,i)=>`<li><span class="i">${i+1}</span><span class="cv">${cover(p.name)}</span><div><strong>${esc(p.name)}</strong><small>${esc(p.desc)}</small></div></li>`).join("")}</ol>`);
 }
}
if(peakH!=null){
 card("portal","portail",`<h2 ${R(0,"t lime portal-t")}>${S.portalT}</h2><p ${R(1,"sub portal-t")}>${S.portalS}</p>`,{dur:4500});
 card("teal","espace",`<div class="dream">${illu(CHR)}${illu(CHR)}</div><div><p ${R(0,"eb lime","font-size:3.6cqw;margin-bottom:2cqw")}>${S.spaceEb}</p><h2 ${R(0,"t lime")}>${PLACE}</h2></div><p ${R(2,"sub")}>${FLAVOR}</p>`,{share:true,cls:"sc"})}
const ml=models.length?models.map(m=>({name:m.name,v:m.tokens})):[];
if(ml.length){const tot=U.total_tokens||ml.reduce((a,b)=>a+b.v,0);const n=U?.model_count||ml.length;const pc=v=>Math.max(1,Math.min(100,Math.round(v/tot*100)));
 card("purple","nmodeles",`<h2 ${R(0,"t tl lav")}>${S.nModels(n)}</h2><p ${R(1,"sub")}>${S.nModelsS}</p>`,{dur:3500});
 card("lv3","pack",`<div ${R(0,"bwrap")}><div class="booster"><span class="pk" style="--n:0"></span><span class="pk" style="--n:1"></span><span class="pk" style="--n:2"></span><div class="bb foil" style="clip-path:${zig("b")}"><h3>${S.topModels}</h3><div style="flex:1"></div><p>${S.collect}</p><span class="v">WRAPPED ${Y}</span><span class="no">${S.no("1–"+Math.min(5,ml.length))}</span></div><div class="bt foil" style="clip-path:${zig("t")}"></div></div></div><p ${R(1,"sub")} style="margin-top:4cqw">${S.opening}</p>`,{dur:6500});
 const holo=(m,i)=>`<div class="holo"><div class="art">${cover(m.name)}</div><h3>${esc(m.name)}</h3><div class="st"><div>${S.share}<b>${S.pct(pc(m.v))}</b></div><div>${S.rank}<b>${i+1} / ${n}</b></div></div><span class="v">WRAPPED ${Y}</span><span class="no">${S.no(i+1)}</span></div>`;
 [2,1].forEach(i=>{if(ml[i])card("stars","m"+(i+1),`<p ${R(0,"eb")}>${S.no(i+1)}</p><div ${R(1,"fan")}><span class="ghost"></span>${holo(ml[i],i)}</div>`,{dur:4500})});
 card("stars","modele",`${sparkles(16)}<p ${R(0,"eb lav")}>${S.model1}</p><div ${R(1,"fan")}><span class="ghost"></span>${holo(ml[0],0)}</div>`,{share:true});
 card("swirl","top-modeles",`<h2 ${R(0,"eb lav")}>${S.topModels}</h2><ol ${R(1,"list")}>${ml.slice(0,5).map((m,i)=>`<li><span class="i">${i+1}</span><div><strong>${esc(m.name)}</strong></div><em>${S.pct(pc(m.v))}</em></li>`).join("")}</ol>`)}
if(G?.first){card("warp","encore",`<h2 ${R(0,"t tl lav")}>${S.oneMore}</h2><p ${R(1,"sub")}>${S.oneMoreS}</p>`,{dur:4000});
 card("lv4","depart",`${sparkles(10)}<p ${R(0,"eb lav")}>${S.depEb}</p><p ${R(1,"num lav","font-size:19cqw")}>${esc(G.first.date)}</p><p ${R(2,"lab")}>${S.depLab(esc(G.first.time),esc(G.first.repo))}</p><p ${R(3,"sub")}>${S.depSub}</p>`)}
card("ripple","fin",`<p ${R(0,"y26")}>${Y}</p>`,{dur:3000});
card("ripple","wow",`<h2 ${R(0,"t tl lav")}>${S.wow}</h2><p ${R(1,"sub")}>${S.wowS}</p>`,{dur:4000});
const kp=[];if(TOK)kp.push([S.kTok,shortU(TOK)]);if(VAL)kp.push([S.kVal,S.usd(nf(VAL))]);if(PR)kp.push([S.kPr,nf(PR.prompts)]);else if(U?.sessions)kp.push([S.kSess,nf(U.sessions)]);if(T?.work_streak)kp.push([S.kRec,T.work_streak.time]);else if(T?.run_hours)kp.push([S.kRun,nf(T.run_hours)+" h"]);if(kp.length<4&&G)kp.push([S.kCom,nf(G.commits)]);
const col=(t,a)=>a.length?`<div><h4>${t}</h4><ol>${a.slice(0,5).map((x,i)=>`<li><span>${i+1}</span>${esc(x)}</li>`).join("")}</ol></div>`:"";
const banner=(()=>{let o="";for(let i=8;i>=0;i--)o+=`<ellipse cx="50" cy="54" rx="${10+i*9.5}" ry="${5+i*5.4}" fill="none" stroke="${[P.cor,P.lime,P.vio,P.cy,P.lime,P.blu][i%6]}" stroke-width="4.4"/>`;return `<svg viewBox="0 0 100 48" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><filter id="bl" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.5"/></filter></defs><rect width="100" height="48" fill="#1e1e1e"/><g filter="url(#bl)">${o}</g><text x="50" y="29" text-anchor="middle" font-family="Anybody" font-weight="900" font-stretch="150%" font-size="13" fill="#fff">${esc(W0.name)}</text></svg>`})();
card("none","recap",`<div ${R(0,"recap")}><div class="art">${banner}</div><div class="two">${col(S.topP,projs.map(p=>p.name))}${col(S.topM,ml.map(m=>m.name))}${kp.slice(0,4).map(([a,b])=>`<div><h4>${a}</h4><div class="k">${esc(b)}</div></div>`).join("")}</div>${ST?`<div><h4>${S.status}</h4><div class="k kw">${esc(ST.title)}</div></div>`:""}<div class="ft"><span>${esc(TTL.toUpperCase())} ${Y}</span><span>${S.recapFt}</span></div></div>`,{recap:true,share:true,dur:9000});

$("hdt").textContent=TTL+" "+Y;
/* vidéo : #reel=id:secondes,id:secondes… ne garde que ces cartes, dans cet ordre */
const RL=(location.hash.match(/^#reel=([a-z0-9:.,-]+)$/)||[])[1];
if(RL){const L=RL.split(",").map(x=>x.split(":")).map(([k,sec])=>{const c=C.find(z=>z.k===k);return c?{...c,dur:+sec*1000}:null}).filter(Boolean);C.splice(0,C.length,...L)}
/* séquences : la carte suivante garde le fond et seul le texte change */
const TXT={tokens:["riche","zoom"],livres:["pic","up"],prompts:["sessions","up"],actions:["prompts","up"],seance:["runs","blur"],minuit:["question","zoom"],serie:["commits","left"]};
for(let i=1;i<C.length;i++){const q=TXT[C[i].k];if(q&&C[i-1].k===q[0])C[i].tx=q[1]}
for(let i=0;i<C.length;){let j=i;while(j+1<C.length&&C[j+1].tx)j++;if(j>i){const g=C[i+1].g;for(let k=i;k<=j;k++)C[k].g=g}i=j+1}
$("cards").innerHTML=C.map(c=>`<section class="card" data-g="${c.g}" data-k="${c.k}"${c.tx?` data-tx="${c.tx}"`:""}><div data-y="${Y}" class="c${c.cls?" "+c.cls:""}">${c.html.replace(/\.\.(?!\.)/g,".")}</div></section>`).join("");
const docs=document.getElementById("docs");if(docs){let o=`<defs><linearGradient id="ir" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffb3ec"/><stop offset=".35" stop-color="#9ee9ff"/><stop offset=".65" stop-color="#d7ff7a"/><stop offset="1" stop-color="#9d8cff"/></linearGradient><linearGradient id="sd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff7a5c"/><stop offset="1" stop-color="#5a45e8"/></linearGradient></defs>`;for(let k=2;k>=0;k--){const y=60+k*24-24;o+=`<path d="M100 ${y} L170 ${y+30} L170 ${y+44} L100 ${y+74} L30 ${y+44} L30 ${y+30}Z" fill="url(#sd)" opacity="${.75+k*.08}"/><path d="M100 ${y} L170 ${y+30} L100 ${y+60} L30 ${y+30}Z" fill="url(#ir)"/>`}for(let j=0;j<4;j++)o+=`<path d="M${66+j*8} ${36+j*4} L${118+j*8} ${58+j*4}" stroke="#5a45e8" stroke-width="3" stroke-linecap="round" opacity=".55"/>`;docs.innerHTML=o}

