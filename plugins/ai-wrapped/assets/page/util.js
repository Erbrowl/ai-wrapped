document.documentElement.lang=LG;
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const $=id=>document.getElementById(id);
const P={lime:"#c6f04d",vio:"#5a45e8",lav:"#9d97ff",cor:"#f6735f",cy:"#5fe0e6",blu:"#4f63ff"};
const nf=n=>Math.round(n).toLocaleString(LOC);
const short=n=>n>=1e9?(n/1e9).toLocaleString(LOC,{maximumFractionDigits:n>=1e10?1:2})+S.bn(n):n>=1e6?(n/1e6).toLocaleString(LOC,{maximumFractionDigits:1})+S.mn:nf(n);
const shortU=n=>n>=1e9?(n/1e9).toLocaleString(LOC,{maximumFractionDigits:1})+S.bU:n>=1e6?(n/1e6).toLocaleString(LOC,{maximumFractionDigits:0})+S.mU:n>=1e3?(n/1e3).toLocaleString(LOC,{maximumFractionDigits:0})+S.kU:nf(n);
const hash=s=>{let h=2166136261;for(const c of String(s))h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0};
let gid=0;
