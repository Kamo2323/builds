// Ride world: builds build/ride.json {defs, layers:[{id,D,svg}]}. Ids start with R..
import {rng,lerp,clamp,f,P,cr,crAt,mix,ramp,feather,wing,D,B} from './lib.mjs';
import {tube,ln,wheel} from './bike.mjs';import {pal} from './t.mjs';import fs from 'fs';
const r=rng(7);let defs='';
const stops=st=>st.map(([p,c,op])=>`<stop offset="${p}" stop-color="${c}"${op!=null?` stop-opacity="${op}"`:''}/>`).join('');
const lg=(id,st,a='x1="0" y1="0" x2="0" y2="1"')=>defs+=`<linearGradient id="R${id}" ${a}>${stops(st)}</linearGradient>`;
const rg=(id,st,a='')=>defs+=`<radialGradient id="R${id}" ${a}>${stops(st)}</radialGradient>`;
const pol=(a,R,c=[0,0])=>[c[0]+Math.cos(a*D)*R,c[1]+Math.sin(a*D)*R];
const P2=a=>a.map(p=>p[0].toFixed(2)+' '+p[1].toFixed(2)).join('L');
const SUN=[812,372];const layers=[];
for(const[i,b]of[['b1',.9],['b2',2],['b6',6],['b14',14],['b30',30]])defs+=`<filter id="R${i}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="${b}"/></filter>`;

// =================================================== sky
rg('glow',[[0,'#fffbe6',1],[.2,'#fff0c0',.95],[.34,'#ffe0a0',.62],[.6,'#ffc98a',.2],[1,'#ffc98a',0]]);
{let d='',n='';
 lg('zsky',[[0,'#032832'],[.2,'#0a4a55'],[.38,'#2a8483'],[.52,'#8fc0a0'],[.64,'#f6dc9c'],[.76,'#ffb866'],[.9,'#ff8f5c'],[1,'#f9705a']]);
 rg('zsun',[[0,'#fffef6'],[.8,'#fff8dc'],[1,'#ffefb4']]);
 d+=`<rect x="-300" y="-300" width="2520" height="301" fill="#032832"/><rect x="-300" y="1079" width="2520" height="300" fill="#f9705a"/><rect x="-300" y="0" width="2520" height="1080" fill="url(#Rzsky)"/><circle cx="${SUN[0]}" cy="${SUN[1]}" r="900" fill="url(#Rglow)"/>`;
 const q=rng(91);for(let i=0;i<150;i++){const y=q()**2*330;d+=`<circle cx="${f(q()*1920)}" cy="${f(y)}" r="${f(.5+q()*1.3)}" fill="#fff" opacity="${f((1-y/330)*.9)}"/>`}
 defs+=`<filter id="Rcir" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".0016 .016" numOctaves="5" seed="21"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 .93  0 0 0 0 .78  2.6 1.2 0 0 -1.75"/></filter>`;
 lg('zcm',[[0,'#fff',.15],[.5,'#fff',1],[.8,'#fff',0]]);defs+=`<mask id="Rcmask" maskUnits="userSpaceOnUse" x="-300" y="0" width="2520" height="1080"><rect x="-300" width="2520" height="1080" fill="url(#Rzcm)"/></mask>`;
 d+=`<g mask="url(#Rcmask)"><rect x="-300" width="2520" height="1080" filter="url(#Rcir)" opacity=".75"/></g>`;
 d+=`<circle cx="${SUN[0]}" cy="${SUN[1]}" r="262" fill="url(#Rzsun)"/><circle cx="${SUN[0]}" cy="${SUN[1]}" r="420" fill="url(#Rglow)" opacity=".55"/>`;
 const rays=(s,k)=>{const q=rng(s);let o='';for(let i=0;i<k;i++){const a=i/k*360+q()*9,w=1+q()*3.4;o+=`M${SUN}L${P([pol(a-w,1600,SUN)])}L${P([pol(a+w,1600,SUN)])}Z`}return o};
 rg('zray',[[0,'#fff0b8',.55],[.5,'#ffc38a',.14],[1,'#ffc38a',0]],`gradientUnits="userSpaceOnUse" cx="${SUN[0]}" cy="${SUN[1]}" r="1150"`);
 d+=`<g style="mix-blend-mode:screen"><path class="Rrays" d="${rays(5,22)}" fill="url(#Rzray)" filter="url(#Rb6)"/></g>`;
 // ---- night
 lg('zns',[[0,'#040a24'],[.28,'#0a1c4a'],[.5,'#12406a'],[.68,'#1f7288'],[.82,'#4aa3a6'],[1,'#7cc0b8']]);
 n+=`<rect x="-300" y="-300" width="2520" height="301" fill="#040a24"/><rect x="-300" y="1079" width="2520" height="300" fill="#7cc0b8"/><rect x="-300" y="0" width="2520" height="1080" fill="url(#Rzns)"/>`;
 defs+=`<filter id="Rmw" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".004 .009" numOctaves="6" seed="14"/><feColorMatrix values=".5 .3 0 0 .18  .2 .7 0 0 .22  0 .3 .6 0 .50  1.9 1.5 0 0 -1.42"/></filter>`;
 rg('zmw',[[0,'#fff',1],[.6,'#fff',.5],[1,'#fff',0]]);defs+=`<mask id="Rmwm" maskUnits="userSpaceOnUse" x="-400" y="-400" width="2800" height="1500"><ellipse cx="1260" cy="230" rx="1250" ry="250" fill="url(#Rzmw)"/></mask>`;
 n+=`<g transform="rotate(-24 1260 230)"><g mask="url(#Rmwm)"><rect x="-100" y="-160" width="2600" height="800" filter="url(#Rmw)" opacity=".3"/></g></g>`;
 const s=rng(33);let g0='',tw='';
 for(let i=0;i<900;i++){const x=-250+s()*2420,y=s()**1.35*680,m=s(),big=m>.965;const R=big?1.7+s()*1.2:.4+m*1.05;const c=['#fff','#cfe4ff','#fff0d0','#bfe9ff'][Math.floor(s()*4)];
  const el=`<circle cx="${f(x)}" cy="${f(y)}" r="${f(R)}" fill="${c}" opacity="${((1-y/760)*(.45+.55*s())).toFixed(2)}"/>`;
  if(big){const L=7+s()*13;tw+=`<g class="Rtw" data-w="${4+Math.floor(s()*14)},${f(s()*6.3)}">${el}<path d="M${f(x-L)} ${f(y)}H${f(x+L)}M${f(x)} ${f(y-L)}V${f(y+L)}" stroke="${c}" stroke-width=".9" opacity=".75"/></g>`}else g0+=el}
 for(let i=0;i<700;i++){const u=(s()-.5)*2300,v=(s()+s()+s()-1.5)*150,a=-24*D;g0+=`<circle cx="${f(1260+u*Math.cos(a)-v*Math.sin(a))}" cy="${f(230+u*Math.sin(a)+v*Math.cos(a))}" r="${f(.35+s()*.6)}" fill="#dff0ff" opacity="${(.3+s()*.6).toFixed(2)}"/>`}
 n+=g0+tw;
 // moon
 const M=SUN,MR=286;rg('zmo',[[0,'#ffffff'],[.45,'#f2f7ff'],[.82,'#cfdff2'],[1,'#9fb8d8']],'cx=".42" cy=".38" r=".66"');rg('zmg',[[0,'#e8f4ff',.95],[.30,'#bfe0ff',.62],[.52,'#7fb8e8',.24],[1,'#5aa0d8',0]]);
 defs+=`<clipPath id="Rmc"><circle cx="${M[0]}" cy="${M[1]}" r="${MR}"/></clipPath><filter id="Rmt" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency=".019" numOctaves="6" seed="31" result="n"/><feDiffuseLighting in="n" surfaceScale="7" diffuseConstant="1.18" lighting-color="#fff"><feDistantLight azimuth="215" elevation="58"/></feDiffuseLighting></filter><filter id="Rma" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves="4" seed="6" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="70" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="5"/></filter>`;
 n+=`<circle cx="${M[0]}" cy="${M[1]}" r="860" fill="url(#Rzmg)"/><circle cx="${M[0]}" cy="${M[1]}" r="${MR+5}" fill="#f4faff" opacity=".7" filter="url(#Rb6)"/><g clip-path="url(#Rmc)"><circle cx="${M[0]}" cy="${M[1]}" r="${MR}" fill="url(#Rzmo)"/>`;
 let ma='';for(const[x,y,a,b,t]of[[-110,-95,92,64,-20],[-20,-130,60,40,10],[60,-60,74,58,20],[120,-10,52,66,0],[-150,20,66,90,10],[-70,60,70,46,-30],[40,60,44,34,0],[170,-110,34,26,0],[-30,-30,50,36,0]])ma+=`<ellipse cx="${M[0]+x}" cy="${M[1]+y}" rx="${a}" ry="${b}" transform="rotate(${t} ${M[0]+x} ${M[1]+y})"/>`;
 n+=`<g fill="#6f8eb8" opacity=".72" filter="url(#Rma)">${ma}</g>`;
 let cra='';const q2=rng(8);for(let i=0;i<260;i++){const a=q2()*360,R=Math.sqrt(q2())*MR*.97,c=pol(a,R,M),z=1.6+q2()**5*25,sq=Math.max(.3,Math.sqrt(Math.max(.06,1-(R/MR)**2)));
  cra+=`<g transform="translate(${f(c[0])} ${f(c[1])}) rotate(${f(a)}) scale(${sq.toFixed(2)} 1) rotate(${f(-a)})"><circle r="${f(z)}" fill="#7f9cc4" opacity=".30"/><path d="M${P([pol(130,z)])}A${f(z)} ${f(z)} 0 0 1 ${P([pol(310,z)])}" stroke="#5d7aa3" stroke-width="${f(z*.24)}" opacity=".30" fill="none"/><path d="M${P([pol(-50,z)])}A${f(z)} ${f(z)} 0 0 1 ${P([pol(130,z)])}" stroke="#fff" stroke-width="${f(z*.20)}" opacity=".44" fill="none"/></g>`}
 for(const c of[[60,170],[-150,130]]){let ry='';const o=[M[0]+c[0],M[1]+c[1]];for(let i=0;i<22;i++){const a=i*16.4+q2()*9;ry+=`M${P([pol(a,16,o),pol(a+(q2()-.5)*4,50+q2()*130,o)])}`}cra+=`<path d="${ry}" stroke="#fff" stroke-width="2.4" opacity=".32"/>`}
 n+=`<g filter="url(#Rb1)">${cra}</g><g style="mix-blend-mode:multiply" opacity=".42"><rect x="${M[0]-MR}" y="${M[1]-MR}" width="${2*MR}" height="${2*MR}" filter="url(#Rmt)"/></g><circle cx="${M[0]}" cy="${M[1]}" r="${MR}" fill="none" stroke="#fff" stroke-width="5" opacity=".8" filter="url(#Rb2)"/></g>`;
 rg('znr',[[0,'#dff0ff',.34],[.5,'#9fd0f0',.10],[1,'#9fd0f0',0]],`gradientUnits="userSpaceOnUse" cx="${SUN[0]}" cy="${SUN[1]}" r="1250"`);
 n+=`<g style="mix-blend-mode:screen"><path class="Rrays" d="${rays(17,18)}" fill="url(#Rznr)" filter="url(#Rb6)"/></g>`;
 lg('zss',[[0,'#fff',1],[1,'#fff',0]],'x1="0" y1="0" x2="1" y2="0"');
 for(let i=0;i<4;i++)n+=`<g class="Rss"><path d="M0 -1.6L300 0L0 1.6Z" fill="url(#Rzss)"/><circle r="2.8" fill="#fff"/></g>`;
 layers.push({id:'sky',D:1e6,svg:`<g id="Rday">${d}</g><g id="Rnight" display="none">${n}</g>`});}

// =================================================== clouds: seamless tiles, width W
let pg=0;const W=2400;
function cloudGrad(id,cols,K){for(let k=0;k<K;k++)for(let s=0;s<3;s++){const t=k/(K-1),hi=ramp(cols.hi,t),lo=ramp(cols.lo,t);rg(`p${id}_${k}_${s}`,[[0,mix(hi,'#ffffff',.55*(1-t)),1],[.22,hi,1],[.5,mix(hi,lo,.5),1],[.74,lo,.75],[1,lo,0]],`cx="${[.3,.5,.7][s]}" cy=".2" r=".84"`)}
 lg(`p${id}b`,[[0,cols.lo[0]],[.35,cols.lo[1]],[1,cols.lo[2]]])}
function bank({y,amp,n,r0,r1,cols,fr,sc,fs,seed,gaps=0,blur=.7,rows=9}){const q=rng(seed),id='c'+(pg++),K=6;const w=2*Math.PI/W,ph=[q()*9,q()*9,q()*9];
 const prof=x=>y-amp*(.5+.5*Math.sin(x*w*2+ph[0]))*(.6+.4*Math.sin(x*w*4+ph[1]))-amp*.3*Math.sin(x*w*7+ph[2])+gaps*clamp(.5+.9*Math.sin(x*w*3+ph[1]));
 cloudGrad(id,cols,K);const X0=-300,X1=W+2220,Y0=y-amp*2-r1*2-60;
 defs+=`<filter id="R${id}f" filterUnits="userSpaceOnUse" x="${X0}" y="${Y0}" width="${X1-X0}" height="${1500-Y0}" color-interpolation-filters="sRGB"><feTurbulence x="0" y="${Y0}" width="${W}" height="${1500-Y0}" type="fractalNoise" baseFrequency="${fr}" numOctaves="4" seed="${fs}" stitchTiles="stitch" result="n"/><feTile in="n" result="t"/><feDisplacementMap in="SourceGraphic" in2="t" scale="${sc}" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="${blur}"/></filter>`;
 const top=[];for(let x=X0;x<=X1;x+=40)top.push([x,prof(x)+r1*.75]);
 let s=`<path d="M${X0} 1500L${P(top)}L${X1} 1500Z" fill="url(#Rp${id}b)"/>`;
 for(let R_=0;R_<rows;R_++){const d=R_/(rows-1),m=Math.round(n/rows);const L=[];for(let i=0;i<m;i++)L.push([W*(i+q())/m,q()]);L.sort(()=>q()-.5);
  for(const[x,u]of L){const R=lerp(r0,r1,u**1.5)*(1+.25*d),cy=prof(x)+d*(amp*1.7+120)+(q()-.5)*r0;let one='';
   const put=(X,Y,R,dk)=>one+=`<ellipse cx="${f(X)}" cy="${f(Y)}" rx="${f(R*1.14)}" ry="${f(R)}" fill="url(#Rp${id}_${clamp(Math.round((d+dk)*(K-1)),0,K-1)}_1)"/>`;
   const ch=R>r0*1.6?8:4;for(let c=0;c<ch;c++){const a=(195+150*(c+q()*.8)/ch)*D;put(x+Math.cos(a)*R*.86,cy+Math.sin(a)*R*.72,R*lerp(.26,.5,q()),-.06+q()*.1)}
   put(x,cy,R,q()*.12);for(let c=0;c<3;c++)put(x+(q()-.5)*R*1.1,cy-R*.1+q()*R*.4,R*lerp(.25,.45,q()),.05+q()*.1);
   for(const o of[-W,0,W]){if(x+o<X0-160||x+o>X1+160)continue;s+=o?`<g transform="translate(${o} 0)">${one}</g>`:one}}}
 return `<g filter="url(#R${id}f)">${s}</g>`}
const C1={hi:['#fff8dc','#ffe0ae','#ffc190'],lo:['#ffbe86','#f79670','#d97a6c']},C2={hi:['#fff3cf','#ffc792','#f08d70'],lo:['#f79a72','#b96a6c','#3f5f70']},C3={hi:['#ffd9a4','#e88a70','#7a6f78'],lo:['#c9706a','#3d6470','#0c3a48']};
layers.push({id:'far',D:4,svg:`<g class="Rscroll" data-w="1">${bank({y:800,amp:150,n:230,r0:16,r1:58,cols:C1,fr:.022,sc:26,fs:3,seed:4})}</g>`});
layers.push({id:'mid',D:2,svg:`<g class="Rscroll" data-w="2">${bank({y:945,amp:170,n:210,r0:26,r1:92,cols:C2,fr:.017,sc:36,fs:8,seed:15})}</g>`});

// =================================================== hero
function setG(name,c){for(let k=0;k<8;k++){const t=k/7;lg(`h${name}${k}`,[[0,ramp(c.base,t)],[.45,ramp(c.mid,t)],[1,ramp(c.end,t)]],'x1="0" y1="0" x2="1" y2="0"')}}
setG('nf',{base:['#fdf3e2','#9fb9b8','#3d6a74'],mid:['#e6e6da','#2f5c68','#0f3340'],end:['#b9cfca','#0f3642','#051c26']});
setG('nc',{base:['#fffdf4','#fbf3e4'],mid:['#fdf2e0','#dfe6dc'],end:['#d3ddd4','#8fb4b4']});
setG('ff',{base:['#ffe6b8','#f0b98c','#8a6a5e'],mid:['#ffd29a','#b98a70','#2a4a54'],end:['#ffb280','#4a6468','#0a2a36']});
setG('fc',{base:['#fff3d2','#ffe2b4'],mid:['#ffe4b4','#ffc894'],end:['#ffbf8e','#d99a80']});
setG('bd',{base:['#ffffff','#fdf3e2','#a9cbc8'],mid:['#fffcf2','#eeeadb','#7fb0b2'],end:['#f6ead6','#bcd2c9','#4f8a92']});
// feather markup in local coordinates; the wrapping <g> carries the transform
const inner=(L,WW,g,k,opt={})=>{const F=feather(L,WW,{bend:opt.bend??.08,tip:opt.tip??.5,r,splits:opt.splits||0,barb:opt.barb??0});let s='';
 if(opt.sh)s+=`<path d="${F.d}" fill="${opt.shc||'#0a2c36'}" opacity="${opt.sh}" transform="translate(${opt.shx||0} ${opt.shy??5}) scale(1.02 1.06)"/>`;
 s+=`<path d="${F.d}" fill="url(#Rh${g}${clamp(Math.round(k*7),0,7)})"${opt.rim?` stroke="${opt.rim}" stroke-width="${opt.rw||1.2}"`:''}/>`;
 if(opt.vs){const e=opt.vs>0?1:-1,n=10,pp=[],pb=[];for(let i=0;i<=n;i++){const x=i/n*L*.93;pp.push([x,F.cy(x)+e*WW*.10])}for(let i=n;i>=0;i--){const t=i/n,x=t*L*.93;pb.push([x,F.cy(x)+e*WW*(e>0?.56:.33)*Math.min(1,.5+t*4)*(t>.9?.7:1)])}s+=`<path d="M${P([...pp,...pb])}Z" fill="${opt.vc||'#04202a'}" opacity="${opt.vo||.26}"/>`}
 if(F.barbs)s+=`<path d="${F.barbs}" stroke="${opt.bc||'#fff'}" stroke-opacity="${opt.bo||.14}" stroke-width=".9" fill="none"/>`;
 if(opt.ra!==0)s+=`<path d="${F.rachis}" stroke="${opt.rc||'#fff4e0'}" stroke-opacity="${opt.ro||.55}" stroke-width="${opt.raw||1.8}" fill="none" stroke-linecap="round"/>`;return s};
const feat=(q,g,k,opt)=>`<g transform="translate(${f(q.x)} ${f(q.y)}) rotate(${f(q.a)})">${inner(q.L,q.W,g,k,opt)}</g>`;
// wing feather. data-w: wing, segment (0 arm, 1 hand), parameter on it, rest angle, x offset
const wf=(w,q,g,k,opt)=>`<g class="Rw" data-w="${w},${q.prim?1:0},${q.u.toFixed(4)},${q.a.toFixed(2)},${f(q.ox||0)}">${inner(q.L,q.W,g,k,opt)}</g>`;
const addU=row=>{const np=row.filter(q=>q.prim).length,ns=row.length-np;row.forEach(q=>q.u=(q.i+.5)/(q.prim?np:ns));return row};
const part=(id,s)=>`<g id="${id}">${s}</g>`;
// ---- far wing
const FW=wing({S:[1075,560],E:[1165,425],W:[1290,262],T:[1440,150],aBody:192,aWrist:212,aTip:313,lSec:190,lWrist:270,lPrim:330,nS:13,nP:10,wS:44,wP:38,r});
let s1='';for(const q of addU(FW.flight))s1+=wf(0,q,'ff',q.prim?lerp(.55,1,q.t):lerp(.05,.42,q.t*2),{bend:q.prim?-.07:-.05,vs:1,vo:.2,vc:'#5a2c20',splits:q.prim&&r()<.5?1:0,barb:26,bc:'#ffe0b0',bo:.2,rim:'#ffcf94',rw:1.1,tip:.4});
for(const[k,sh]of[['greater',.2],['median',.18],['lesser',.15]])for(const q of addU(FW[k]))s1+=wf(0,q,'fc',r()*.6+.4*q.t,{bend:-.05,sh,shy:-3,ra:k==='lesser'?0:1,ro:.4,rim:'#ffe3b8',rw:.8,tip:.7});
s1+=`<path class="Re0" fill="none" stroke="#f4cda2" stroke-width="17" stroke-linecap="round"/><path class="Re0" fill="none" stroke="#ffe0b4" stroke-width="10" stroke-linecap="round" transform="translate(4 1)"/><path class="Re0" fill="none" stroke="#fffbe8" stroke-width="3.5" stroke-linecap="round" transform="translate(9 3)"/>`;
// ---- tail, trailing feet, body
let tail='';for(let i=0;i<9;i++)tail+=`<g class="Rtail" data-w="${640+i*3},${668+i*5},${196-i*7}">${inner(215-Math.abs(i-4)*9,42,'nf',.25+.05*i,{vs:-1,vo:.25,rim:'#ffd8ae',rw:1,barb:18,bend:.03})}</g>`;
const foot=(x,y,a,k)=>`<g transform="translate(${x} ${y}) rotate(${a}) scale(${k})"><path d="M60 -9C20 -12 -20 -9 -50 -6L-50 7C-20 9 20 12 60 10Z" fill="#d9662a"/><path d="M56 -6C20 -9 -20 -6 -48 -4" stroke="#ffc07a" stroke-width="3" fill="none"/><path d="M-44 -8C-80 -26 -118 -30 -138 -24C-128 -14 -134 -8 -150 -2C-134 4 -130 12 -138 24C-112 28 -78 20 -44 8Z" fill="#f08a3c"/><path d="M-46 -3L-136 -22M-46 0L-148 -2M-46 3L-136 22" stroke="#a8441e" stroke-width="3.4" stroke-linecap="round"/><path d="M-48 -7C-80 -22 -112 -27 -134 -23" stroke="#ffd8a0" stroke-width="2.4" fill="none"/></g>`;
const feet=foot(690,772,-8,.78)+foot(735,786,-14,.84);
const bodyPts=[[560,668],[640,612],[760,580],[900,566],[1010,545],[1085,505],[1150,492],[1215,545],[1225,630],[1170,716],[1060,775],[920,792],[770,768],[640,722]];
lg('hbody',[[0,'#fff8e8'],[.35,'#f3ecdc'],[.7,'#94bcbc'],[1,'#34707c']]);defs+=`<clipPath id="Rbc"><path d="${cr(bodyPts,true)}"/></clipPath>`;
const bf=[];for(let i=0;i<460;i++)bf.push([lerp(590,1235,r()),lerp(500,800,r())]);bf.sort((a,b)=>a[0]-b[0]);let bs='';
for(const[x,y]of bf){const v=clamp((y-540)/240);const a=180+lerp(-12,16,v)+(x>1100?lerp(0,-38,clamp((x-1100)/130)):0)+(r()-.5)*14;bs+=feat({x,y,a,L:lerp(46,74,r()),W:lerp(20,30,r())},'bd',clamp(v*1.05+(r()-.5)*.2),{ra:0,sh:.10,shy:4,tip:.8,rim:'#fff8ef',rw:.6})}
const bodyS=`<path d="${cr(bodyPts,true)}" fill="url(#Rhbody)"/><g clip-path="url(#Rbc)">${bs}</g>`;
// ---- neck: feathers carry (t,v) and are placed along a live spine
lg('hneck',[[0,'#fffdf2'],[.45,'#fbf0dc'],[.8,'#a4c8c6'],[1,'#4f8e96']],'x1="0" y1=".1" x2="1" y2=".9"');
defs+=`<clipPath id="Rnk"><path id="Rnkp"/></clipPath>`;
let nf='';for(let i=0;i<40;i++){const t=i/39;let row='';for(let j=0;j<9;j++){const v=((j+(i%2)*.5)/8.5)*2-1;row+=`<g class="Rn" data-w="${t.toFixed(4)},${v.toFixed(3)},${f(v*16+(r()-.5)*12)},${f((r()-.5)*5)},${f((r()-.5)*5)}">${inner(lerp(62,34,t),lerp(24,13,t),'bd',clamp(.5+v*.5+(r()-.5)*.2),{ra:0,sh:.1,shy:3,tip:.9,rim:'#fffaf2',rw:.5})}</g>`}nf=row+nf}
// breast feathers that hide the join between neck and body
let jn='';{const L=[];for(let i=0;i<70;i++){const y=lerp(548,690,r());L.push([lerp(1090,1196-Math.max(0,y-640)*.9,r()),y])};L.sort((a,b)=>a[0]-b[0]);for(const[x,y]of L){const v=clamp((x-1090)/140);jn+=feat({x,y,a:lerp(176,140,v)+(r()-.5)*14,L:lerp(40,56,r()),W:lerp(18,24,r())},'bd',clamp(.12+v*.5+(y-540)/400+(r()-.5)*.2),{ra:0,sh:.09,shy:3,tip:.85,rim:'#fffaf2',rw:.5})}}
// ---- head group (rest coordinates of frame A)
let hd='';for(let i=0;i<13;i++)hd+=`<g class="Rcrest" data-w="${f(1324+r()*14-i*1.5)},${f(316+i*4.2)},${f(204-i*3.6+(r()-.5)*8)},${i}">${inner(lerp(150,70,Math.abs(i-3)/10)*(.85+r()*.3),11,'nc',r(),{bend:(r()-.3)*.28,sh:.2,tip:.95,rim:'#fff1d8',rw:.8,ro:.5,raw:1})}</g>`;
lg('hup',[[0,'#fff0b4'],[.3,'#ffc24d'],[.65,'#f08a2c'],[1,'#b04a2a']]);lg('hpo',[[0,'#ff9a3c'],[.35,'#ff7a3a'],[.75,'#e2475a'],[1,'#a32a4c']]);
const pouch=[[1362,372],[1440,380],[1560,392],[1690,410],[1752,424],[1700,448],[1610,492],[1510,520],[1425,506],[1372,456],[1346,404]];defs+=`<clipPath id="Rpc"><path d="${cr(pouch,true)}"/></clipPath>`;
let po=`<path d="${cr(pouch,true)}" fill="url(#Rhpo)"/><g clip-path="url(#Rpc)">`;
for(let i=0;i<15;i++){const t=i/14;po+=`<path d="M1350 ${f(392+t*20)}C1430 ${f(402+t*120)} 1540 ${f(404+t*128)} 1740 ${f(418+t*14)}" fill="none" stroke="${i%2?'#ffd08a':'#8e2450'}" stroke-opacity="${i%2?.5:.35}" stroke-width="${i%2?1.6:3}"/>`}
let vein='';for(let i=0;i<20;i++){let x=1380+r()*300,y=400;vein+=`M${f(x)} ${y}`;for(let k=0;k<6;k++){x+=(r()-.65)*26;y+=16+r()*10;vein+=`L${f(x)} ${f(y)}`}}
po+=`<path d="${vein}" fill="none" stroke="#a51f4e" stroke-opacity=".35" stroke-width="1.8" stroke-linejoin="round"/><path d="M1370 455C1425 520 1530 545 1700 450L1760 560L1340 560Z" fill="#7a1436" opacity=".4" filter="url(#Rb6)"/><path d="M1400 402C1480 420 1600 420 1700 420" stroke="#fff0c0" stroke-width="10" opacity=".5" fill="none" filter="url(#Rb2)"/></g><path d="M1372 456C1425 506 1510 528 1610 492C1660 470 1710 446 1752 424" fill="none" stroke="#ffcf8c" stroke-width="3" stroke-linecap="round"/>`;
hd+=`<g id="Rpouch">${po}</g>`;
const upper=[[1366,332],[1404,338],[1480,354],[1600,378],[1720,398],[1768,410],[1782,428],[1776,446],[1762,440],[1752,426],[1690,414],[1560,398],[1440,386],[1370,378]];
hd+=`<path d="${cr(upper,true)}" fill="url(#Rhup)" stroke="#7a2c24" stroke-width="1.5"/><path d="M1400 343C1490 361 1625 388 1752 410" fill="none" stroke="#fffbe0" stroke-width="5" stroke-linecap="round" opacity=".95"/><path d="M1400 367C1490 378 1605 397 1740 416" fill="none" stroke="#a8482a" stroke-width="3" opacity=".7"/><path d="M1752 408C1776 412 1786 430 1777 446C1768 444 1760 434 1754 424Z" fill="#e23d3a"/><path d="M1758 411C1772 415 1779 424 1777 436" stroke="#ffd0b0" stroke-width="2.4" fill="none" stroke-linecap="round"/>`;
const head=[[1290,366],[1296,320],[1330,294],[1374,300],[1404,328],[1402,366],[1366,394],[1318,396]];
lg('hhead',[[0,'#fffef6'],[.6,'#fbf0dc'],[1,'#a4c8c6']]);
hd+=`<path d="${cr(head,true)}" fill="url(#Rhhead)"/>`;defs+=`<clipPath id="Rhdc"><path d="${cr([[1250,300],[1300,280],[1374,292],[1409,328],[1407,368],[1370,399],[1310,402],[1250,400]],true)}"/></clipPath>`;hd+='<g clip-path="url(#Rhdc)">';
const EYE=[1350,339];
{const L=[];for(let i=0;i<270;i++){const a=r()*360,m=Math.sqrt(r());L.push([1360+Math.cos(a*D)*48*m,346+Math.sin(a*D)*(47-9*Math.max(0,Math.cos(a*D)))*m])}L.sort((a,b)=>b[0]-a[0]);
 for(const[x,y]of L)hd+=feat({x,y,a:198+(y-346)*-.5+(r()-.5)*16,L:22,W:8.5},'bd',clamp((y-316)/100),{ra:0,sh:.10,shy:2,rim:'#fff',rw:.35,tip:.9});
 hd+='</g>';
 // fine feathers radiating from the skin, as in the macro
 for(let q=0;q<3;q++){const R=[27,24,21][q],n=[40,44,48][q];for(let i=0;i<n;i++){const a=(i+(q%2)*.5)*360/n+(r()-.5)*5,p=pol(a,R-4.5,EYE);hd+=feat({x:p[0],y:p[1],a:a+(r()-.5)*10,L:10-q*1.6,W:3.9-q*.5},'bd',clamp(.15+.5*(p[1]-310)/60+(r()-.5)*.2),{ra:0,sh:.16,shy:1,rim:'#fff',rw:.18,tip:.9})}}}
// ---- eye: same build-up as the macro. 486 macro px = 14.5 units
{const k=14.5/486,c=(R,a)=>`<circle cx="${EYE[0]}" cy="${EYE[1]}" r="${(R*k).toFixed(2)}" ${a}/>`;let e='';
 rg('zsk',[[.7,'#b02a22'],[.82,'#e0542c'],[.93,'#f4904a'],[1,'#ffc080']],`gradientUnits="userSpaceOnUse" cx="${EYE[0]}" cy="${EYE[1]}" r="${690*k}"`);
 rg('zir',[[0,'#1a0206'],[.5,'#4a0a0c'],[.60,'#c23410'],[.72,'#ff8a1e'],[.84,'#ffc23c'],[.93,'#d86a14'],[1,'#5a1408']],`gradientUnits="userSpaceOnUse" cx="${EYE[0]}" cy="${EYE[1]}" r="${428*k}"`);
 e+=c(704,'fill="#3a0a14" opacity=".5"')+c(684,'fill="url(#Rzsk)"');
 for(let q=0,R=502;R<684;q++){const sz=lerp(9,17,(R-502)/190),n=Math.floor(2*Math.PI*R/(sz*1.9));for(let i=0;i<n;i++){const a=(i+(q%2)*.5)/n*360,p=pol(a,R*k,EYE),t=clamp((R-502)/180+(r()-.5)*.25),li=.5-.5*Math.cos((a-50)*D);e+=`<circle cx="${p[0].toFixed(2)}" cy="${p[1].toFixed(2)}" r="${(sz*k).toFixed(2)}" fill="${mix(ramp(['#a01c26','#d23a28','#ee6a30','#f99444','#ffb768','#ffd09a'],t),'#fff4dc',li*.28)}" stroke="#4a0814" stroke-opacity=".45" stroke-width=".13"/>`}R+=sz*1.75}
 e+=c(490,'fill="#12020a"')+c(486,'fill="none" stroke="#ff9a88" stroke-width=".26"')+c(478,'fill="#0b0b12"')+c(466,'fill="none" stroke="#4a4a5a" stroke-width=".3"')+c(432,'fill="none" stroke="#c9c6d4" stroke-width=".8"')+c(420,'fill="url(#Rzir)" stroke="#14101a" stroke-width=".1"');
 let fi='',fj='',sp='';for(let i=0;i<150;i++){const a=r()*360,t=`M${P2([pol(a,lerp(270,330,r())*k,EYE),pol(a+(r()-.5)*5,lerp(350,412,r())*k,EYE)])}`;if(i%3)fi+=t;else fj+=t}
 for(let i=0;i<36;i++)sp+=`M${P2([pol(i*10+(i%2?1:-1)*23.5,274*k,EYE),pol(i*10,422*k,EYE)])}`;
 e+=`<path d="${fi}" stroke="#ffc24a" stroke-width=".13" opacity=".8"/><path d="${fj}" stroke="#7a1a0a" stroke-width=".16" opacity=".6"/><g id="Rispk"><path d="${sp}" stroke="#f4f2fa" stroke-width=".11"/></g>`;
 e+=c(262,'fill="none" stroke="#2a1208" stroke-width="1.15"')+c(262,'fill="none" stroke="#ffd87a" stroke-width=".7" stroke-dasharray=".62 .4"')+c(244,'fill="none" stroke="#e0a034" stroke-width=".75"')+c(229,'fill="#04080c"');
 rg('zpu',[[0,'#2a6a6a',.8],[.6,'#0c3038',.6],[1,'#000',0]]);
 e+=c(200,'fill="url(#Rzpu)"')+`<path d="M${P2([pol(206,392*k,EYE)])}A${392*k} ${392*k} 0 0 1 ${P2([pol(243,392*k,EYE)])}L${P2([pol(244,300*k,EYE)])}A${300*k} ${300*k} 0 0 0 ${P2([pol(204,300*k,EYE)])}Z" fill="#fff" opacity=".85"/><path d="M${P2([pol(40,440*k,EYE)])}A${440*k} ${440*k} 0 0 1 ${P2([pol(84,440*k,EYE)])}" stroke="#fff" stroke-width=".22" fill="none" opacity=".8"/>`;
 hd+=`<g id="Reye">${e}</g>`}
// bridle: nose band and a cheek strap that runs below the eye
hd+=`<g fill="none" stroke-linecap="round"><path d="M1440 352C1404 374 1346 388 1298 378" stroke="#3a160c" stroke-width="8"/><path d="M1440 352C1404 374 1346 388 1298 378" stroke="#c9763a" stroke-width="4.4"/><path d="M1438 351C1402 372 1346 386 1300 376" stroke="#ffd09a" stroke-width="1.2" opacity=".8"/><path d="M1440 344C1452 366 1450 386 1438 398" stroke="#3a160c" stroke-width="9"/><path d="M1440 344C1452 366 1450 386 1438 398" stroke="#c9763a" stroke-width="5"/></g>`;
const bit=`<circle cx="1448" cy="386" r="9" fill="none" stroke="#7a4a10" stroke-width="6"/><circle cx="1448" cy="386" r="9" fill="none" stroke="#ffe08a" stroke-width="3"/>`;
// ---- blanket
const bl=[[690,604],[780,578],[900,562],[985,548],[1004,604],[1000,668],[900,690],[780,694],[702,676]];lg('hbl',[[0,'#c22a36'],[.5,'#98182c'],[1,'#5e0e24']]);defs+=`<clipPath id="Rblc"><path d="${cr(bl,true,.12)}"/></clipPath>`;
let bk=`<path d="${cr(bl,true,.12)}" fill="#0a2c36" opacity=".4" transform="translate(-4 10)" filter="url(#Rb6)"/><path d="${cr(bl,true,.12)}" fill="url(#Rhbl)"/><g clip-path="url(#Rblc)">`;for(let i=0;i<26;i++){const x=690+i*13;bk+=`<path d="M${x} ${f(664-i*.2)}l6.5 -9l6.5 9l-6.5 9z" fill="${i%2?'#ffd27a':'#1d7a80'}"/>`}
bk+=`<path d="M680 642L1010 628M680 684L1010 672" stroke="#ffd27a" stroke-width="3"/></g><path d="${cr(bl,true,.12)}" fill="none" stroke="#ffd98c" stroke-width="4"/>`;
for(let i=0;i<24;i++){const p=crAt([[704,678],[780,694],[900,690],[1000,668]],i/23);bk+=`<path class="Rfr" data-w="${f(p[0])},${f(p[1])},${i}" d="M0 0l${f(-3+r()*3)} 18" stroke="${i%2?'#ffd27a':'#ff8a5c'}" stroke-width="3.4" stroke-linecap="round"/>`}
// ---- bike, rebuilt from bike.mjs with the moving parts split out
function bikeS(p){const {rh,fh,bb,sc,st,ht,hb}=B;let s='';const Wp={tire:p.rubber,rim:p.rim,spoke:p.spoke,hub:p.metal.slice(1)};
 const lug=(a,b,w)=>tube(ln(a,b),w,p.gold,[-.1,-.14],'butt'),bd=(u,a,b)=>[lerp(a[0],b[0],u),lerp(a[1],b[1],u)];
 const arm=(id,back)=>`<g id="${id}a">${tube(ln([0,0],[48,0]),9,back?p.metal.slice(0,2):p.metal)}</g>`,ped=id=>`<g id="${id}p"><rect x="-17" y="-5" width="34" height="10" rx="4" fill="${p.rubber[0]}"/><rect x="-15" y="-4" width="30" height="3" rx="1.5" fill="${p.metal[2]}"/></g>`;
 const ci=(c,R,col)=>`<circle cx="${c[0]}" cy="${c[1]}" r="${R}" fill="${col}"/>`;
 s+=`<g transform="translate(${bb})">${arm('Rcb',1)}</g>${ped('Rcb')}`;
 s+=`<g id="Rwr">${wheel(rh,{...Wp,rot:0})}</g><g id="Rwf">${wheel(fh,{...Wp,rot:0})}</g>`;
 const cr2=30,rr=13;s+=ci(rh,rr+2,p.metal[0])+ci(rh,rr-2,p.metal[1]);const chain=`M${rh[0]} ${rh[1]-rr}L${bb[0]} ${bb[1]-cr2}A${cr2} ${cr2} 0 1 1 ${bb[0]-4} ${bb[1]+cr2}L${rh[0]+8} ${rh[1]+rr+20}L${rh[0]-6} ${rh[1]+rr}`;
 s+=`<path d="${chain}" fill="none" stroke="${p.rubber[0]}" stroke-width="5"/><path id="Rchain" d="${chain}" fill="none" stroke="${p.metal[2]}" stroke-width="3" stroke-dasharray="3.2 2.8"/><circle cx="${rh[0]+8}" cy="${rh[1]+rr+14}" r="6.5" fill="${p.metal[1]}" stroke="${p.metal[3]}" stroke-width="1.5"/>`;
 const fork=`M${hb[0]} ${hb[1]}C${hb[0]+20} ${hb[1]+62} ${fh[0]-19} ${fh[1]-32} ${fh[0]} ${fh[1]}`;
 s+=tube(ln(rh,[bb[0]-4,bb[1]]),10,p.frame)+tube(ln(rh,[sc[0]-1,sc[1]+6]),8.5,p.frame)+tube(fork,11,p.frame)+tube(ln(st,sc),9.5,p.metal)+tube(ln(sc,bb),15.5,p.frame)+tube(ln([hb[0]-3,hb[1]-6],bb),17.5,p.frame)+tube(ln([sc[0]+2,sc[1]+5],[ht[0]+3,ht[1]+9]),14.5,p.frame)+tube(ln(ht,hb),19,p.frame);
 s+=lug([ht[0]-1,ht[1]-2],[ht[0]+.6,ht[1]+3],22)+lug([hb[0]-1,hb[1]-2],[hb[0]+.4,hb[1]+2],22)+lug([sc[0]-1,sc[1]-3],[sc[0]+1,sc[1]+3],18)+lug(bd(.3,bb,hb),bd(.34,bb,hb),18.5)+lug(bd(.66,bb,hb),bd(.70,bb,hb),18.5)+lug(bd(.42,sc,bb),bd(.47,sc,bb),16.5);
 s+=`<ellipse cx="242" cy="-128" rx="6" ry="9" fill="${p.gold[2]}" stroke="${p.gold[0]}" stroke-width="1.5" transform="rotate(-16 242 -128)"/>`+tube('M240 -101C262 -108 280 -100 283 -84',6,p.metal)+tube('M70 -116C40 -126 14 -116 6 -104',6,p.metal);
 let te='';for(let i=0;i<36;i++)te+=`M${P([pol(i*10,29),pol(i*10,34)])}`;let ring=`<path d="${te}" stroke="${p.metal[1]}" stroke-width="2.6"/>`;for(let i=0;i<5;i++)ring+=tube(ln([0,0],pol(i*72,25)),6,p.metal.slice(0,3));
 s+=`<g transform="translate(${bb})"><g id="Rring">${ring}</g><circle r="28" fill="none" stroke="${p.metal[1]}" stroke-width="6"/><circle r="28.6" fill="none" stroke="${p.metal[3]}" stroke-width="1.6"/>${arm('Rcf')}</g>${ped('Rcf')}`+ci(bb,8,p.metal[2])+ci(bb,4,p.metal[0]);
 s+=`<path d="M30 -176C52 -164 88 -164 112 -175" fill="none" stroke="${p.metal[2]}" stroke-width="3.5"/><path d="M16 -190C20 -202 44 -203 62 -196C84 -190 110 -192 128 -187C137 -184 136 -177 126 -177C104 -176 88 -172 72 -168C50 -163 18 -168 16 -190Z" fill="${p.leather[0]}"/><path d="M18 -191C24 -200 44 -201 62 -194.5C84 -188 110 -190 127 -186C131 -184 131 -181 125 -181C104 -181 84 -180 66 -177C44 -174 20 -178 18 -191Z" fill="${p.leather[1]}"/><path d="M24 -194C34 -200 48 -198 62 -193C82 -187 104 -188 120 -186" fill="none" stroke="${p.leather[3]}" stroke-width="2.6" stroke-linecap="round"/>`;
 [[28,-186],[38,-182],[50,-181]].forEach(q=>s+=ci(q,2.2,p.gold[2]));
 s+=tube(ln([ht[0]-2,ht[1]-6],[232,-170]),10,p.metal)+tube(ln([232,-170],[268,-176]),11,p.metal)+tube('M268 -176C290 -180 312 -180 318 -166C324 -148 316 -130 296 -127C288 -126 280 -127 272 -128',12.5,p.tape);
 let tp='';for(let i=0;i<7;i++)tp+=`M${f(318-i*.4)} ${f(-160+i*4.6)}l-7 -2`;s+=`<path d="${tp}" stroke="${p.tape[0]}" stroke-width="1.2" opacity=".6"/><path d="M300 -184C312 -198 326 -200 330 -190C333 -182 326 -172 317 -166Z" fill="${p.leather[0]}"/><path d="M304 -184C313 -195 324 -197 327 -190" fill="none" stroke="${p.leather[3]}" stroke-width="2.2"/>`+tube('M327 -186C340 -172 342 -150 332 -132',5,p.metal);return s}
lg('hscf',[[0,'#e8861c'],[.5,'#ffc03c'],[1,'#f08a24']],'x1="0" y1="0" x2="1" y2="0"');lg('hscf2',[[0,'#a84a18'],[.5,'#d97a20'],[1,'#8c3414']],'x1="0" y1="0" x2="1" y2="0"');
const rib=(id,fill)=>`<path id="${id}" fill="url(#${fill})"/>`+['#8c2a10','#ffe7a0','#ffd060'].map((c,i)=>`<path id="${id}${i}" fill="none" stroke="${c}" stroke-opacity=".7" stroke-width="${[4,2.4,5][i]}"/>`).join('');
let rider=rib('Rsb','Rhscf2')+bikeS(pal)+rib('Rsa','Rhscf');
rider+=`<path d="M216 -170C226 -184 250 -184 256 -168C258 -154 222 -150 216 -170Z" fill="#ffb733" stroke="#a84a18" stroke-width="2"/><path d="M222 -172C232 -164 244 -164 252 -170" stroke="#a84a18" stroke-width="2.4" fill="none"/>`;
rider+=tube('M262 -178L282 -206',6,pal.metal)+`<path d="M262 -232C286 -240 306 -236 312 -230L312 -190C304 -184 284 -182 264 -192C254 -204 254 -222 262 -232Z" fill="#7a4a10"/><path d="M264 -230C286 -237 304 -234 310 -229L310 -206C290 -206 270 -208 258 -212C257 -220 260 -227 264 -230Z" fill="#f4c658"/><path d="M268 -227C284 -232 298 -231 308 -227" stroke="#fff8d8" stroke-width="3" fill="none" stroke-linecap="round"/><ellipse cx="312" cy="-210" rx="9" ry="22" fill="#fffbe0" stroke="#c98a24" stroke-width="4"/>`;
// beam lives in bike coordinates and is drawn last
lg('zbm',[[0,'#fffbe0',.95],[.18,'#fff2c0',.56],[.42,'#dfe9e6',.26],[.7,'#a9cdea',.13],[1,'#8fbfe8',0]],'gradientUnits="userSpaceOnUse" x1="312" y1="0" x2="1500" y2="0"');rg('zfl',[[0,'#ffffff',1],[.16,'#fff6c8',.9],[.4,'#ffdf8a',.35],[1,'#ffcf6a',0]]);
defs+=`<filter id="Rbb" filterUnits="userSpaceOnUse" x="200" y="-700" width="1500" height="1100"><feGaussianBlur stdDeviation="9"/></filter>`;
const beam=`<g id="Rbeam" style="mix-blend-mode:screen" transform="rotate(15 312 -210)"><g filter="url(#Rbb)"><path d="M314 -228L1560 -470L1560 130L314 -192Z" fill="url(#Rzbm)" opacity=".75"/><path d="M314 -222L1560 -330L1560 -20L314 -198Z" fill="url(#Rzbm)"/></g><circle cx="318" cy="-210" r="150" fill="url(#Rzfl)"/><path d="M318 -330V-90M170 -210H520" stroke="#fffbe0" stroke-width="2.5" opacity=".7" filter="url(#Rb2)"/></g>`;
// ---- near wing
const NW=wing({S:[1108,628],E:[1084,742],W:[985,842],T:[800,925],aBody:184,aWrist:176,aTip:150,lSec:330,lWrist:440,lPrim:600,nS:14,nP:10,wS:60,wP:58,r});let s3='';
for(const q of addU(NW.flight))s3+=wf(1,q,'nf',q.prim?lerp(.6,1,q.t):lerp(.1,.62,q.t*2),{bend:.06,vs:-1,vo:.3,barb:44,bc:'#ffe6d0',bo:.16,rim:'#ffc890',rw:1.5,splits:q.prim?1:r()<.3?1:0,raw:2.6,tip:.4});
for(const[k,m]of[['greater',24],['median',14],['lesser',0]])for(const q of addU(NW[k]))s3+=wf(1,q,'nc',clamp(r()*.5+.5*q.t),{bend:.05,sh:.24,shy:7,shc:'#1b4a55',barb:m,bc:'#8fb4b4',bo:.4,ra:k==='lesser'?0:1,rc:'#a9c4c0',ro:.8,rim:'#fffaf0',rw:1,tip:.75});
for(let i=0;i<46;i++){const e=i/46,prim=e>=.5;s3+=wf(1,{prim,u:prim?(e-.5)*2:e*2,a:lerp(190,158,e)+(r()-.5)*14,ox:r()*8,L:62,W:30},'nc',r()*.5,{ra:0,sh:.2,shy:4,rim:'#fff',rw:.8,tip:.9})}
s3+=`<path class="Re1" fill="none" stroke="#fffaf0" stroke-width="17" stroke-linecap="round"/><path class="Re1" fill="none" stroke="#ffdca8" stroke-width="5" stroke-linecap="round" transform="translate(7 3)"/>`;
let tuft='';for(let i=0;i<26;i++)tuft+=feat({x:1098+r()*26-i*.5,y:590+i*2.6,a:190-i*1.6+(r()-.5)*16,L:44+r()*14,W:19},'nc',r()*.5,{ra:0,sh:.16,shy:4,rim:'#fff',rw:.8,tip:.9});
const reins=['#3a160c','#8a4a22','#d98a4a'].map((c,i)=>`<path class="Rrein" fill="none" stroke="${c}" stroke-width="${[7,5,2.2][i]}" stroke-linecap="round" stroke-linejoin="round"${i?` transform="translate(${f(-.4*i)} ${f(-.6*i)})"`:''}/>`).join('');
layers.push({id:'hero',D:1,svg:`<g id="Rhero">${part('Rb1',s1+feet+`<g>${tail}</g>`+bodyS)}<g><path id="Rnkf" fill="url(#Rhneck)"/><g clip-path="url(#Rnk)">${nf}</g></g>${part('Rjn',jn)}${part('Rhead',hd)}${part('Rb2',bk+`<g id="Rbike">${rider}</g>`)}${reins}${part('Rhead2',bit)}${part('Rb3',s3+tuft)}<g id="Rbeamw">${beam}</g></g>`});

// =================================================== foreground clouds
layers.push({id:'front',D:.6,svg:`<g class="Rscroll" data-w="6">${bank({y:1185,amp:95,n:108,r0:40,r1:140,cols:C3,fr:.012,sc:52,fs:12,seed:33,gaps:110,blur:1.6})}</g>`});
// cauliflower puff clusters, reused for passing wisps and the whiteout
function cluster(id,seed,cols,n=26,kids=4){const q=rng(seed);cloudGrad(id,cols,4);let s='';const L=[];for(let i=0;i<n;i++){const a=q()*360,m=Math.sqrt(q());L.push([Math.cos(a*D)*m*1.15,Math.sin(a*D)*m*.72,lerp(.62,.26,m)*(.8+q()*.4)])}L.sort((a,b)=>a[1]-b[1]);
 for(const[x,y,R]of L){const k=clamp(Math.round((y+.7)/1.4*3+q()*.6-.3),0,3);s+=`<circle cx="${f(x*100)}" cy="${f(y*100)}" r="${f(R*100)}" fill="url(#Rp${id}_${k}_${Math.floor(q()*3)})"/>`;for(let c=0;c<kids;c++){const a=(200+140*q())*D;s+=`<circle cx="${f(x*100+Math.cos(a)*R*78)}" cy="${f(y*100+Math.sin(a)*R*70)}" r="${f(R*lerp(26,46,q()))}" fill="url(#Rp${id}_${Math.max(0,k-(q()<.5?1:0))}_${Math.floor(q()*3)})"/>`}}
 defs+=`<g id="R${id}">${s}</g>`}
const CW={hi:['#fffdf2','#ffefcf','#ffd9b0'],lo:['#ffe2b8','#f9bd94','#dc9a86']};
cluster('k0',3,CW);cluster('k1',12,CW);cluster('k2',27,CW);
const CB={hi:['#fffef8','#fff3dc','#ffe6c6'],lo:['#ffefd4','#ffd9b4','#f5bf9c']};cluster('k3',41,CB,9,2);cluster('k4',52,CB,9,2);cluster('k5',63,CB,9,2);
let wi='';for(let i=0;i<5;i++)wi+=`<g class="Rwisp"><use href="#Rk${i%3}"/></g>`;
layers.push({id:'wisps',D:.4,svg:`<g filter="url(#Rb14)" opacity=".8">${wi}</g>`});

// =================================================== motes, streaks, loose feathers (screen space)
{const q=rng(52);let m='';rg('zmt',[[0,'#fffbe0',1],[.35,'#ffe9b0',.8],[1,'#ffe9b0',0]]);for(let i=0;i<60;i++)m+=`<circle class="Rmote" data-w="${f(q()*2100)},${f(q()*1080)},${1+Math.floor(q()*4)},${f(q()*6.3)}" r="${f(2+q()*6)}" fill="url(#Rzmt)" opacity="${f(.3+q()*.6)}"/>`;
 lg('zst',[[0,'#fff',0],[.12,'#fffbe8',.95],[1,'#fff',0]],'x1="0" y1="0" x2="1" y2="0"');let st='';for(let i=0;i<46;i++){const L=240+q()*620,h=.7+q()**3*4;st+=`<path class="Rst" data-w="${f(q()*3000)},${f(q()*1080)},${(.7+q()*.9).toFixed(2)},${f(L)}" d="M0 0Q${f(L*.1)} ${f(-h)} ${f(L)} 0Q${f(L*.1)} ${f(h)} 0 0Z" fill="url(#Rzst)"/>`}
 let lf='';for(let i=0;i<9;i++)lf+=`<g class="Rlf" data-w="${i},${q().toFixed(2)},${q().toFixed(2)}">${inner(64+q()*50,24,'nc',q()*.6,{rim:'#fff',rw:1,barb:14,bc:'#8fb4b4',bo:.5,bend:.25,tip:.8})}</g>`;
 layers.push({id:'fx',D:1e6,svg:`<circle id="Rscr" cx="${SUN[0]}" cy="${SUN[1]}" r="760" fill="url(#Rglow)" opacity=".12" style="mix-blend-mode:screen"/><g id="Rmotes">${m}</g><g id="Rsts" style="mix-blend-mode:screen">${st}</g><g id="Rlfs">${lf}</g>`});}

// =================================================== whiteout
{let a='',b='';for(let i=0;i<54;i++)a+=`<use class="Rin" href="#Rk${3+i%3}"/>`;for(let i=0;i<64;i++)b+=`<use class="Rout" href="#Rk${3+i%3}"/>`;
 defs+=`<filter id="Rbil" filterUnits="userSpaceOnUse" x="-120" y="-120" width="2160" height="1320" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency=".0075" numOctaves="4" seed="19" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="130" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="3.5"/></filter>`;
 rg('zwh',[[0,'#fffdf4'],[.6,'#fff0d4'],[1,'#ffdcb4']],'cx=".5" cy=".45" r=".75"');rg('zwn',[[0,'#f6fbff'],[.5,'#cfe2f2'],[1,'#8fb0cc']],'cx=".42" cy=".36" r=".8"');
 layers.push({id:'white',D:1e6,svg:`<g id="Rwin" display="none"><g filter="url(#Rbil)">${a}</g><rect id="Rwc" x="-300" y="-300" width="2520" height="1680" fill="url(#Rzwh)"/></g><g id="Rwout" display="none"><path id="Rwh" fill="url(#Rzwn)" fill-rule="evenodd" filter="url(#Rb30)"/><g filter="url(#Rbil)">${b}</g></g><rect id="Rfl" x="-300" y="-300" width="2520" height="1680" fill="#fbfaf6" display="none"/>`});}
rg('zvig',[[.6,'#021a22',0],[1,'#021a22',.6]],'cx=".47" cy=".45" r=".78"');layers.push({id:'vig',D:1e6,svg:`<rect id="Rvig" width="1920" height="1080" fill="url(#Rzvig)"/>`});
fs.writeFileSync('build/ride.json',JSON.stringify({defs,layers}));
console.log('ride.json',(fs.statSync('build/ride.json').size/1e6).toFixed(2),'MB');
