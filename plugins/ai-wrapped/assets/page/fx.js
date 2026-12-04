/* halos dessinés en basse résolution puis floutés */
const LUTS={cor:[[0,30,30,30,0],[.14,80,32,34,.7],[.27,236,104,92,1],[.4,62,196,112,1],[.53,70,118,236,1],[.67,128,212,255,1],[.84,198,190,255,1],[1,255,255,255,1]],
 lime:[[0,30,30,30,0],[.14,52,72,28,.8],[.28,104,150,46,1],[.42,236,104,92,1],[.56,138,124,255,1],[.72,150,228,240,1],[1,255,255,255,1]],
 lav:[[0,30,30,30,0],[.14,44,36,112,.8],[.28,90,69,232,1],[.43,82,140,255,1],[.58,140,212,112,1],[.76,255,210,122,1],[1,255,250,235,1]]};
/* champ thermique : taches et anneaux déformés, colorés par bandes */
const lava=(cv,pal,spec,seed,f=6)=>{const W=cv.clientWidth,H=cv.clientHeight;if(!W||!H)return;w=Math.ceil(W/f),h=Math.ceil(H/f);cv.width=w;cv.height=h;const x=cv.getContext("2d"),im=x.createImageData(w,h),L=LUTS[pal],A=H/W;
 for(let j=0;j<h;j++)for(let i=0;i<w;i++){let u=i/w,v=j/h*A;const uu=u+.05*Math.sin(5.3*v+seed)+.025*Math.sin(13*v+2*seed),vv=v+.05*Math.sin(4.7*u+1.7*seed)+.02*Math.sin(15*u+seed);let s=0;
  for(const b of spec){if(b.r!==undefined){const dx=(uu-b.x)/(b.sx||1),dy=(vv-b.y),d=Math.sqrt(dx*dx+dy*dy);s+=b.a*Math.exp(-(((d-b.r)/b.w)**2))}else{const c=Math.cos(b.t||0),sn=Math.sin(b.t||0),dx=uu-b.x,dy=vv-b.y,px=(dx*c+dy*sn)/b.rx,py=(-dx*sn+dy*c)/b.ry;s+=b.a*Math.exp(-(px*px+py*py))}}
  s=Math.min(1,s);let k=1;while(k<L.length-1&&L[k][0]<s)k++;const a=L[k-1],b=L[k],t=Math.max(0,Math.min(1,(s-a[0])/((b[0]-a[0])||1)));const o=(j*w+i)*4;
  im.data[o]=a[1]+(b[1]-a[1])*t;im.data[o+1]=a[2]+(b[2]-a[2])*t;im.data[o+2]=a[3]+(b[3]-a[3])*t;im.data[o+3]=255*(a[4]+(b[4]-a[4])*t)}
 x.putImageData(im,0,0)};
const LV={lv1:["cor",[{x:.12,y:.05,rx:.5,ry:.15,a:.95,t:-.2},{x:.62,y:-.02,rx:.35,ry:.07,a:.7},{x:1,y:1.75,rx:.3,ry:.12,a:.4}]],
 lv2:["lime",[{x:.9,y:.06,rx:.45,ry:.14,a:.95,t:.45},{x:.3,y:-.03,rx:.3,ry:.06,a:.6},{x:0,y:1.7,rx:.4,ry:.16,a:.6,t:.3}]],
 lv3:["lav",[{x:.5,y:.3,rx:.9,ry:.08,a:.85,t:.45},{x:.15,y:.05,rx:.3,ry:.07,a:.7},{x:.9,y:1.6,rx:.4,ry:.1,a:.5,t:.4}]],
 lv4:["cor",[{x:.9,y:1.72,rx:.6,ry:.16,a:.95,t:-.3},{x:.05,y:.1,rx:.25,ry:.1,a:.6}]],
 swirl:["lime",[{x:.75,y:.25,r:.22,w:.05,a:.85,sx:1.4},{x:.75,y:.25,r:.4,w:.05,a:.75,sx:1.4},{x:.75,y:.25,r:.58,w:.045,a:.55,sx:1.4},{x:.75,y:.25,rx:.06,ry:.04,a:.8}]],
 planet:["lav",[{x:.5,y:2.3,r:.85,w:.06,a:.72},{x:.5,y:2.3,rx:.75,ry:.75,a:.32},{x:.1,y:.02,rx:.3,ry:.06,a:.5}]]};
const glow=(cv,v)=>{const W=cv.clientWidth,H=cv.clientHeight;if(!W||!H)return;
 if(LV[v]){const [pal,spec]=LV[v];lava(cv,pal,spec,hash(v)%7,Math.max(1.6,4/(window.devicePixelRatio||1)));cv.style.filter="blur(1.1cqw)";return}
 const f=Math.max(1.2,4/(window.devicePixelRatio||1));cv.width=Math.ceil(W/f);cv.height=Math.ceil(H/f);const x=cv.getContext("2d");x.setTransform(1/f,0,0,1/f,0,0);x.clearRect(0,0,W,H);const blur=px=>{if("filter" in x)x.filter=`blur(${px/f}px)`};
 const dome=(cy,cols,n=7,a=1)=>{blur(H*.0065);for(let i=n-1;i>=0;i--){x.globalAlpha=a*Math.max(.3,1-i*.1);x.beginPath();x.ellipse(W/2,cy,W*(.15+.17*i),H*(.028+.041*i),0,0,6.283);x.lineWidth=H*.027;x.strokeStyle=cols[i%cols.length];x.stroke()}x.globalAlpha=1};
 const RC=["#8b97ff",P.lime,P.vio,P.lime,P.blu,P.lime,P.vio],RL=["#c9c4ff",P.lav,P.vio,P.lime,P.vio,P.blu,P.vio];
 const ribbon=(x0,y0,cx,cy,x1,y1,w,a=1)=>{blur(w*.13);x.lineCap="round";[[P.vio,1],[P.blu,.82],[P.cy,.62],[P.lime,.44],[P.cor,.24]].forEach(([c,k])=>{x.globalAlpha=a;x.beginPath();x.moveTo(x0,y0);x.quadraticCurveTo(cx,cy,x1,y1);x.lineWidth=w*k;x.strokeStyle=c;x.stroke()});x.globalAlpha=1};
 const fill=(cx,cy,r,stops)=>{x.filter="none";const g=x.createRadialGradient(cx,cy,0,cx,cy,r);stops.forEach(([o,c])=>g.addColorStop(o,c));x.fillStyle=g;x.fillRect(0,0,W,H)};
 if(v==="ripple"){dome(-H*.004,RC);dome(H*1.004,RC)}
 if(v==="ripple2"){dome(-H*.004,RL);dome(H*1.004,RL)}
 if(v==="rippleT")dome(-H*.004,RC,6,.85);
 if(v==="rippleB")dome(H*1.004,RL,7);
 if(v==="sw1"){ribbon(W*.3,-H*.06,W*.85,H*.16,W*1.25,H*.05,W*.2);ribbon(-W*.25,H*.95,W*.35,H*.76,W*1.15,H*1.04,W*.2)}
 if(v==="sw2"){ribbon(-W*.2,H*.06,W*.25,H*.2,W*.75,-H*.06,W*.2);ribbon(W*.15,H*1.06,W*.7,H*.8,W*1.25,H*.86,W*.2)}
 if(v==="sw3"){ribbon(-W*.1,H*.86,W*.5,H*.62,W*1.2,H*.78,W*.26);ribbon(W*.7,-H*.04,W*1.05,H*.12,W*1.3,H*.02,W*.14)}
 if(v==="dark"){fill(W*.5,H*.5,H*.7,[[0,"#2a1c1c"],[1,"#1e1e1e"]]);ribbon(W*.6,-H*.08,W*1.1,H*.1,W*1.3,-H*.02,W*.14,.45);ribbon(-W*.3,H*1.02,W*.2,H*.9,W*.5,H*1.08,W*.14,.45)}
 if(v==="purple"){fill(W*.5,H*.48,H*.62,[[0,"#7a5cff"],[.45,"#4a32b8"],[1,"#1e1e1e"]]);blur(W*.12);x.fillStyle="rgba(255,111,97,.28)";x.beginPath();x.arc(W*.85,H*.18,W*.3,0,6.283);x.fill()}
 if(v==="glowc"){fill(W*.5,H*.45,H*.6,[[0,"#5a2320"],[.5,"#331a1a"],[1,"#1e1e1e"]]);blur(W*.1);x.fillStyle="rgba(246,115,95,.25)";x.beginPath();x.arc(W*.2,H*.12,W*.28,0,6.283);x.fill()}
 if(v==="teal"){fill(W*.5,H*.55,H*.65,[[0,"#14463f"],[.55,"#16302c"],[1,"#1e1e1e"]]);blur(W*.1);x.fillStyle="rgba(198,240,77,.18)";x.beginPath();x.arc(W*.9,H*.9,W*.3,0,6.283);x.fill()}
 if(v==="stars"){fill(W*.5,H*.62,H*.62,[[0,"#5a45e8"],[.55,"#2c2170"],[1,"#1e1e1e"]])}
 if(v==="portal"){fill(W*.5,H*.5,H*.6,[[0,"#1e1e1e"],[1,"#2a1d33"]]);blur(W*.04);[[P.cor,.2],[P.lime,.1],[P.vio,.05]].forEach(([c,k])=>{x.beginPath();x.ellipse(W/2,H*.5,W*.38,H*.33,0,0,6.283);x.lineWidth=W*k;x.strokeStyle=c;x.stroke()})}
 if(v==="warp"){fill(W/2,H/2,H*.75,[[0,"#121212"],[.5,"#1e1e1e"],[1,"#3b2a9a"]]);blur(W*.012);let s=7;const rnd=()=>(s=s*16807%2147483647)/2147483647;x.lineCap="round";for(let i=0;i<46;i++){const a=rnd()*6.283,r0=H*(.08+rnd()*.3),r1=r0+H*(.06+rnd()*.28);const g=x.createLinearGradient(W/2+r0*Math.cos(a),H/2+r0*Math.sin(a),W/2+r1*Math.cos(a),H/2+r1*Math.sin(a));g.addColorStop(0,"rgba(157,151,255,0)");g.addColorStop(1,[P.lime,P.cy,P.lav][i%3]);x.beginPath();x.moveTo(W/2+r0*Math.cos(a),H/2+r0*Math.sin(a));x.lineTo(W/2+r1*Math.cos(a),H/2+r1*Math.sin(a));x.lineWidth=W*(.008+rnd()*.022);x.strokeStyle=g;x.stroke()}}
};
