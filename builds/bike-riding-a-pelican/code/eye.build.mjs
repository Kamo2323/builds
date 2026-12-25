// Eye build: writes build/eye.json {defs, under, over}. Runtime is eye.rt.js
import {rng,lerp,clamp,f,P,cr,crAt,sample,mix,ramp,feather,D,mixP,circ} from './lib.mjs';import fs from 'fs';
const r=rng(77);let defs='',o='',gid=0;
const C=[960,548];const pol=(a,R,c=C)=>[c[0]+Math.cos(a*D)*R,c[1]+Math.sin(a*D)*R];
const RP=226,RC=262,RI=418,RT=462,RL=486; // pupil, chain, iris rim, tire, lid
const rg=(id,st,a='')=>defs+=`<radialGradient id="${id}" ${a}>${st.map(([p,c,op])=>`<stop offset="${p}" stop-color="${c}"${op!=null?` stop-opacity="${op}"`:''}/>`).join('')}</radialGradient>`;
const lg=(id,st,a='x1="0" y1="0" x2="0" y2="1"')=>defs+=`<linearGradient id="${id}" ${a}>${st.map(([p,c,op])=>`<stop offset="${p}" stop-color="${c}"${op!=null?` stop-opacity="${op}"`:''}/>`).join('')}</linearGradient>`;
for(const[i,b]of[['Xe2',2],['Xe5',5],['Xe12',12],['Xe28',28]])defs+=`<filter id="${i}" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="${b}"/></filter>`;

// ---------- feathers outside, radiating, large to small toward the eye
for(let k=0;k<6;k++){lg('Xef'+k,[[0,ramp(['#fffaf2','#c3d0d8'],k/5)],[.5,ramp(['#f8f2ea','#9db2c0'],k/5)],[1,ramp(['#e6eaea','#6d8899'],k/5)]],'x1="0" y1="0" x2="1" y2="0"')}
let fe='';const rows=[[1240,300,120,44],[1150,280,110,48],[1060,250,98,54],[975,225,86,60],[900,195,72,68],[835,165,58,78],[780,135,46,92],[735,105,34,112],[700,78,25,136]];
rows.forEach(([R,L,W,n],ri)=>{let s='';for(let i=0;i<n;i++){const a=(i+(ri%2)*.5+(r()-.5)*.3)*360/n;const p=pol(a,R-L*.55);if(p[0]<-260||p[0]>2180||p[1]<-260||p[1]>1340)continue;const l=L*(1+(r()-.5)*.2);const F=feather(l,W*(1+(r()-.5)*.2),{bend:(r()-.5)*.16,tip:.85,r,barb:Math.round(l/4.2)});const lit=clamp(.5+.5*Math.sin((a+40)*D)+ (r()-.5)*.3);s+=`<g class="Xfe" data-p="${f(p[0])} ${f(p[1])} ${f(a+(r()-.5)*12)} ${ri} ${f(a)}" transform="translate(${f(p[0])} ${f(p[1])})"><path d="${F.d}" fill="#14202c" opacity=".34" transform="translate(3 6) scale(1.03 1.08)"/><path d="${F.d}" fill="url(#Xef${Math.round(lit*5)})"/><path d="${F.barbs}" stroke="#4a6070" stroke-opacity=".34" stroke-width="1.100" fill="none"/><path d="${F.barbs}" stroke="#fff" stroke-opacity=".4" stroke-width=".7" fill="none" transform="translate(.8 -1.200)"/><path d="${F.rachis}" stroke="#fffdf6" stroke-width="2.200" fill="none" opacity=".8"/></g>`}
 fe+=`<g id="Xrow${ri}">`+(ri<3?`<g filter="url(#Xe5)">${s}</g>`:ri<5?`<g filter="url(#Xe2)">${s}</g>`:s)+'</g>'});
o+=`<g id="Xfeath"><rect id="Xfbg" x="-400" y="-400" width="2720" height="1880" fill="#5d7382"/>${fe}</g><g id="Xskin">`;
// ---------- pebbled skin
rg('Xskinb',[[0,'#7a1220'],[.70,'#8e1a22'],[.80,'#d8482a'],[.92,'#f08038'],[1,'#f7a860']],`gradientUnits="userSpaceOnUse" cx="${C[0]}" cy="${C[1]}" r="700"`);
{const ed=[];for(let i=0;i<120;i++){const a=i*3;ed.push(pol(a,668))}o+=`<path d="${cr(ed,true)}" fill="#2a0a14" opacity=".55" filter="url(#Xe12)"/><path d="${cr(ed,true)}" fill="url(#Xskinb)"/>`}
const pk=6;for(let t=0;t<pk;t++)for(let l=0;l<4;l++){const b=ramp(['#a01c26','#d23a28','#ee6a30','#f99444','#ffb768','#ffd09a'],t/(pk-1)),b2=ramp(['#ffb0a0','#ffd0a0','#ffe4b8','#fff0d0','#fff8e6','#fffaf0'],t/(pk-1));rg(`Xk${t}_${l}`,[[0,mix(b,b2,[.2,.45,.75,1][l])],[.35,mix(b,b2,[0,.1,.2,.35][l])],[.8,mix(b,'#3a0414',.28)],[1,mix(b,'#2a0210',.66)]],'cx=".36" cy=".28" r=".78"')}
let sk='';for(let q=0,R=RL+6;R<684;q++){const sz=lerp(5.2,11.5,((R-RL)/200)**.8);const n=Math.floor(2*Math.PI*R/(sz*1.82));for(let i=0;i<n;i++){const a=(i+(q%2)*.5)/n*360+(r()-.5)*.8;const wr=Math.sin(a*D*22+R*.05)*2;const p=pol(a,R+wr+(r()-.5)*3);const t=clamp((R-RL)/190+(r()-.5)*.22);const light=clamp(.5-.5*Math.cos((a-50)*D)+(r()-.5)*.35);const s=sz*1.04*(.86+r()*.3);sk+=`<ellipse cx="${f(p[0])}" cy="${f(p[1])}" rx="${f(s*.98)}" ry="${f(s*1.1)}" transform="rotate(${f(a)} ${f(p[0])} ${f(p[1])})" fill="url(#Xk${Math.round(t*5)}_${Math.round(light*3)})"/>`}R+=sz*1.62}
o+=sk;
// wrinkle rings + form shading
for(const[R,w,op]of[[520,16,.4],[572,20,.28],[632,22,.22]])o+=`<circle cx="${C[0]}" cy="${C[1]}" r="${R}" fill="none" stroke="#3a0414" stroke-width="${w}" opacity="${op}" filter="url(#Xe5)"/>`;
lg('Xform',[[0,'#fff0c8',.42],[.4,'#ff9a50',0],[1,'#2a0418',.62]],'x1=".15" y1="0" x2=".8" y2="1"');o+=`<circle cx="${C[0]}" cy="${C[1]}" r="690" fill="url(#Xform)" style="mix-blend-mode:soft-light"/>`;
o+='</g>';
const under0=o;o='';
const cc=(R,x)=>`<circle cx="${C[0]}" cy="${C[1]}" r="${R}" ${x}/>`;
const conic=(R,w,cols,n=180)=>{let s='';for(let i=0;i<n;i++){const a=i*360/n,t=(Math.sin((a-30)*D*2)*.5+.5)*.6+(Math.sin((a+70)*D*5)*.5+.5)*.25+(Math.sin(a*D)*.5+.5)*.15;const p=pol(a-.15,R),q=pol(a+360/n+.15,R);s+=`<path d="M${P([p])}A${R} ${R} 0 0 1 ${P([q])}" stroke="${ramp(cols,1-t)}" stroke-width="${w}" fill="none"/>`}return s};
const gold=['#4a2406','#a8641a','#f0b03a','#ffe08a','#fffbe0'],steel=['#1c1a26','#5c5868','#a8a4b4','#e8e6f0','#ffffff'];
// ---------- eyeball: tire (tread turns, light does not)
o+=`<g id="Xball">`+cc(RL+6,'fill="#12020a"');
rg('Xtire',[[0,'#0a0a10'],[.905,'#0a0a10'],[.93,'#2c2c38'],[.955,'#4a4a5a'],[.975,'#1c1c26'],[1,'#050508']],`gradientUnits="userSpaceOnUse" cx="${C[0]}" cy="${C[1]}" r="${RL-5}"`);
o+=cc(RL-5,'fill="url(#Xtire)"');
{let tr='',tr2='';for(let i=0;i<180;i++){const a=i*2;tr+=`M${P([pol(a,RL-9),pol(a+.9,RL-19),pol(a,RL-29)])}`;tr2+=`M${P([pol(a+1,RL-30),pol(a+1,RL-36)])}`}
 let lt='';for(let k=0;k<2;k++){const s='AROUND AND AROUND · 700C · ';lt+=''}
 o+=`<g id="Xtread"><path d="${tr}" stroke="#050508" stroke-width="5" fill="none" stroke-linejoin="round"/><path d="${tr}" stroke="#7a7a90" stroke-width="1.200" fill="none" opacity=".7"/><path d="${tr2}" stroke="#000" stroke-width="3"/></g>`}
// static sheen on rubber
o+=`<path d="M${P([pol(200,RL-24)])}A${RL-24} ${RL-24} 0 0 1 ${P([pol(262,RL-24)])}" stroke="#9ab0d0" stroke-width="12" fill="none" opacity=".35" stroke-linecap="round" filter="url(#Xe5)"/>`;
// ---------- iris
rg('Xiris_',[[0,'#1a0206'],[.50,'#4a0a0c'],[.60,'#c23410'],[.72,'#ff8a1e'],[.84,'#ffc23c'],[.93,'#d86a14'],[1,'#5a1408']],`gradientUnits="userSpaceOnUse" cx="${C[0]}" cy="${C[1]}" r="${RI+10}"`);
o+=cc(RI+8,'fill="url(#Xiris_)"');defs+=`<clipPath id="Xic">${cc(RI,'')}</clipPath>`;
const fib=(n,cols,w0,w1,op,r0,r1,wob)=>{const g={};for(let i=0;i<n;i++){const a0=r()*360,c=cols[Math.floor(r()*cols.length)],w=f(lerp(w0,w1,r()));const s=lerp(r0[0],r0[1],r()),e=lerp(r1[0],r1[1],r());const pts=[];const ph=r()*9;for(let k=0;k<=5;k++){const R=lerp(s,e,k/5);pts.push(pol(a0+Math.sin(k*1.3+ph)*wob+(r()-.5)*wob*.6,R))}const key=c+'|'+w[0];(g[key]??={c,w,d:''}).d+=cr(pts)}return`<g opacity="${op}">`+Object.values(g).map(q=>`<path d="${q.d}" stroke="${q.c}" stroke-width="${q.w}" fill="none" stroke-linecap="round"/>`).join('')+'</g>'};
o+=`<g clip-path="url(#Xic)"><g id="Xfib">`+fib(900,['#3a0408','#5a0c0a','#8a1c0a'],1,3.6,.55,[RP-20,RP+60],[330,RI+20],1.6)+fib(1100,['#ff9a24','#ffb53a','#ff7414','#ffd25a'],.8,2.6,.7,[RC-10,320],[340,RI+20],1.3)+fib(700,['#fff0a0','#ffe27a','#fff8d0'],.5,1.5,.75,[290,350],[350,405],1.1)+fib(260,['#1fb8a8','#5ae0c8'],.7,1.8,.55,[300,360],[370,RI+10],1);
{let cy='';for(let i=0;i<46;i++){const a=r()*360,R=lerp(310,385,r()),L=lerp(14,34,r()),w=lerp(2.5,6,r());const F=[pol(a,R-L),pol(a+w*.16,R),pol(a,R+L),pol(a-w*.16,R)];cy+=`M${P([F[0]])}Q${P([F[1]])} ${P([F[2]])}Q${P([F[3]])} ${P([F[0]])}Z`}o+=`<path d="${cy}" fill="#4a0a06" opacity=".55"/></g>`+cc(RI-6,'fill="none" stroke="#2a0406" stroke-width="30" opacity=".6" filter="url(#Xe12)"')+'</g>'}
// ---------- spokes + nipples + valve
{let sp='',ni='';for(let i=0;i<36;i++){const a=i*10,off=(i%2?1:-1)*38;sp+=`M${P([pol(a+off*.78,RC-22),pol(a,RI+4)])}`;ni+=`M${P([pol(a,RI-24),pol(a,RI+4)])}`}
 defs+=`<g id="Xspk"><path d="${sp}" stroke="#4a3038" stroke-width="5.400"/><path d="${sp}" stroke="#d8d4e0" stroke-width="3.600"/><path d="${sp}" stroke="#ffffff" stroke-width="1.500" transform="translate(-.8 -1)"/><path d="${ni}" stroke="#6a4208" stroke-width="10"/><path d="${ni}" stroke="#ffcf5a" stroke-width="6.500"/><path d="${ni}" stroke="#fff8d8" stroke-width="2" transform="translate(-1.500 -1.500)"/></g><path id="Xsps" d="${sp}" stroke="#2a0204" stroke-width="7"/>`;
 const v=`<g transform="translate(${C[0]} ${C[1]}) rotate(-95) translate(${RI+2} 0)"><path d="M0 -7H-34L-38 -4.500H-56V4.500H-38L-34 7H0Z" fill="#2a1a10"/><path d="M0 -5.500H-34L-38 -3H-55V3H-38L-34 5.500H0Z" fill="#e8c070"/><path d="M0 -3.500H-34M-40 -1H-54" stroke="#fffbe8" stroke-width="1.800"/><path d="M-6 -5V5M-11 -5V5M-16 -5V5M-21 -5V5M-26 -5V5" stroke="#7a4a14" stroke-width="1.600"/></g>`;
 let cp='';for(let k=0;k<8;k++)cp+=`<use href="#Xspk" transform="rotate(${k*2.5} ${C[0]} ${C[1]})" opacity=".19"/>`;
 o+=`<g transform="translate(5 9)"><g id="Xshad" opacity=".5"><use href="#Xsps"/></g></g><g id="Xspin"><g id="Xcrisp"><use href="#Xspk"/>${v}</g><g id="Xblur">${cp}</g></g>`}
rg('Xsg',[[.5,'#ffb040',0],[.72,'#ffd880',.55],[.9,'#fff2c0',.35],[1,'#ffb040',0]],`gradientUnits="userSpaceOnUse" cx="${C[0]}" cy="${C[1]}" r="${RI}"`);o+=`<g id="Xglow" style="mix-blend-mode:soft-light">${cc(RI,'fill="url(#Xsg)"')}</g>`;
{const wd=(a,w)=>`M${P([pol(a-w*.5,RC+6),pol(a-w,RI-2),pol(a+w,RI-2),pol(a+w*.5,RC+6)])}Z`;o+=`<g id="Xstkw" clip-path="url(#Xic)" style="mix-blend-mode:overlay"><g id="Xstk" filter="url(#Xe12)"><path d="${wd(20,7)}${wd(200,7)}" fill="#fff2c8" opacity=".85"/><path d="${wd(74,3.5)}${wd(254,3.5)}${wd(128,5)}${wd(308,5)}" fill="#ffd890" opacity=".6"/></g></g>`}
o+=conic(RI+14,26,steel)+cc(RI+1,'fill="none" stroke="#14101a" stroke-width="2.500"')+cc(RI+27,'fill="none" stroke="#08060c" stroke-width="3"')+cc(RI+19,'fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.500"');
// ---------- chainring + chain around the pupil
o+=`<g id="Xhub">`+cc(RC+6,'fill="none" stroke="#1a0206" stroke-width="44" opacity=".75" filter="url(#Xe5)"');
{let te='';for(let i=0;i<48;i++){const a=i*7.5;te+=`M${P([pol(a-2.5,RC-8),pol(a-1,RC+15),pol(a+1,RC+15),pol(a+2.5,RC-8)])}Z`}
 let s=`<path d="${te}" fill="#6a3c0c" stroke="#ffd87a" stroke-width="1"/>`;for(let i=0;i<48;i++){const a=i*7.5+3.75,p=pol(a,RC);const c=i%2?'#e0a040':'#b4b0c0';s+=`<g transform="translate(${f(p[0])} ${f(p[1])}) rotate(${f(a+90)})"><path d="M-24 0C-24 -13 -10 -13 0 -7.500C10 -13 24 -13 24 0C24 13 10 13 0 7.500C-10 13 -24 13 -24 0Z" fill="#0c0408" transform="translate(1 3) scale(1.04 1.1)" opacity=".8"/><path d="M-23 0C-23 -12 -10 -12 0 -7C10 -12 23 -12 23 0C23 12 10 12 0 7C-10 12 -23 12 -23 0Z" fill="${c}" stroke="#1a0a08" stroke-width="1.400"/><path d="M-19 5C-15 10 -8 8 0 4C8 8 15 10 19 5" stroke="#3a1c10" stroke-opacity=".5" stroke-width="2.400" fill="none"/><path d="M-19 -5C-15 -10 -8 -8 0 -4C8 -8 15 -10 19 -5" stroke="#fff" stroke-opacity=".85" stroke-width="1.800" fill="none"/></g>`}
 for(let i=0;i<48;i++){const p=pol(i*7.5,RC);s+=`<circle cx="${f(p[0])}" cy="${f(p[1])}" r="6.600" fill="#2a1208"/><circle cx="${f(p[0])}" cy="${f(p[1])}" r="5" fill="#c8c4d2"/><circle cx="${f(p[0])}" cy="${f(p[1])}" r="2.200" fill="#fff"/>`}
 // chain turns, the light on it stays
 defs+=`<g id="Xconl">${conic(RC,27,['#000000','#3a3a3a','#808080','#dcdcdc','#ffffff'],120)}</g>`;
 o+=`<g id="Xchain">${s}</g><g style="mix-blend-mode:soft-light" opacity=".85"><use href="#Xconl"/></g>`+conic(RC-16,26,gold)+cc(RC-28,'fill="#0a070c"')+[232,229,226].map(q=>cc(q,'fill="none" stroke="#8a6a30" stroke-width=".8" opacity=".8"')).join('')+cc(RC-29,'fill="none" stroke="#fff6d0" stroke-width="1.600" opacity=".7"')+'</g>'}
// ---------- hub barrel: nested rings, each deeper. radii are set at runtime
const tick=(n,r0,r1,w,c,op=1)=>{let d='';for(let i=0;i<n;i++)d+=`M${P([pol(i*360/n,r0),pol(i*360/n,r1)])}`;return`<path d="${d}" stroke="${c}" stroke-width="${w}" opacity="${op}" fill="none"/>`};
const wedge=cols=>{const n=240,g=q=>(Math.round(q*100)/100);let s='';for(let i=0;i<n;i++){const a=i*360/n,t=(Math.sin((a-30)*D*2)*.5+.5)*.6+(Math.sin((a+70)*D*5)*.5+.5)*.25+(Math.sin(a*D)*.5+.5)*.15,b=Math.min(360.4,a+360/n+.4),q=[pol(a,RP*.28),pol(a,RP),pol(b,RP),pol(b,RP*.28)];s+=`<path d="M${q.map(p=>g(p[0])+' '+g(p[1])).join('L')}Z" fill="${ramp(cols,1-t)}"/>`}return s};
const ring=(R,w,c,op=1)=>cc(R,`fill="none" stroke="${c}" stroke-width="${w}" opacity="${op}"`);
const bolts=(n,R,c)=>{let t='';for(let i=0;i<n;i++){const p=pol(i*360/n+6,R);t+=`<g transform="translate(${f(p[0])} ${f(p[1])}) rotate(${i*47})"><circle r="6.400" fill="#08060a" opacity=".7" cx=".8" cy="1.400"/><circle r="5.600" fill="${c}"/><circle r="5.600" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width=".7"/><path d="M-3.600 0H3.600" stroke="#120a0a" stroke-width="1.700"/></g>`}return t};
defs+=`<path id="Xtp" d="M${C[0]-RP*.875} ${C[1]}A${RP*.875} ${RP*.875} 0 1 1 ${C[0]+RP*.875} ${C[1]}A${RP*.875} ${RP*.875} 0 1 1 ${C[0]-RP*.875} ${C[1]}"/>`;
const deco=[
 ()=>tick(180,RP*.93,RP*.985,1.1,'#2a1404',.8)+ring(RP*.92,1.2,'#fff3c0',.8)+ring(RP*.86,.8,'#3a1e08',.7)+bolts(12,RP*.80,'#ffd87a'),
 ()=>[.97,.94,.91,.88,.85,.82,.79,.76].map(k=>ring(RP*k,1.5,'#08060c',.75)+ring(RP*k-1,.6,'#fff',.45)).join(''),
 ()=>ring(RP*.97,2,'#8a86a0',.5),
 ()=>tick(90,RP*.90,RP*.97,2.2,'#0c0a12',.65)+tick(90,RP*.90,RP*.97,.7,'#fff',.6)+ring(RP*.88,1.2,'#fff',.7),
 ()=>[.96,.92,.88,.84].map(k=>ring(RP*k,1.6,'#3a1c06',.7)+ring(RP*k-1.100,.7,'#fff6d0',.7)).join(''),
 ()=>tick(120,RP*.84,RP*.96,1.4,'#8a86a0',.45)+ring(RP*.97,1,'#fff',.5),
 ()=>ring(RP*.955,1.2,'#ffd87a',.95)+ring(RP*.835,1.2,'#ffd87a',.95)+`<text font-family="Georgia" font-weight="700" font-size="16.500" fill="#ffe39a" stroke="#4a0610" stroke-width=".5"><textPath href="#Xtp" textLength="${f(2*Math.PI*RP*.875-8)}">THE BIKE RIDES THE PELICAN · THE BIKE RIDES THE PELICAN · THE BIKE RIDES THE PELICAN · </textPath></text>`,
 ()=>ring(RP*.96,1.4,'#fff',.7)+tick(60,RP*.90,RP*.95,1.6,'#0c0a12',.6)];
const bramp=[['#2a1206','#8a4e14','#d89a34','#ffdc80','#fff8dc'],['#0c0a12','#34303e','#8a8698','#d4d0de','#ffffff'],['#030206','#08070c','#14121a','#24222c','#3a3844'],['#14101a','#4a4656','#a8a4b4','#e8e6f0','#ffffff'],['#2a1206','#8a4e14','#d89a34','#ffdc80','#fff8dc'],['#050408','#14121a','#2c2a36','#5c5868','#a8a4b4'],['#2a0208','#6a0a18','#b01c30','#e0485a','#ffb0b0'],['#14101a','#4a4656','#a8a4b4','#e8e6f0','#ffffff']];
bramp.forEach((b,i)=>{o+=`<g id="Xt${i}"><g transform="rotate(${i*23} ${C[0]} ${C[1]})">${wedge(b)}</g>${deco[i]()}${ring(RP-1,2,'#000',.8)}${ring(RP-2.400,1,'#fff',.8)}</g>`});
rg('Xbb',[[0,'#ffffff'],[.25,'#e8e8f4'],[.6,'#7c7a90'],[.86,'#24222e'],[1,'#6a6880']],'cx=".36" cy=".3" r=".75"');
{let s='';for(let i=0;i<24;i++)s+=`<circle class="Xbl" r="1" fill="url(#Xbb)"/>`;o+=`<g id="Xballs">${s}</g>`}
o+=cc(RP-18,'id="Xdark" fill="#050308"')+'</g>';
const under=under0+o;o='';
// ================= over the portal
// pupil glass
defs+=`<clipPath id="Xpc2">${cc(RP+2,'')}</clipPath>`;rg('Xpv',[[0,'#000',0],[.6,'#02080c',.02],[.82,'#02060a',.42],[1,'#000',.97]]);
const win=(a0,a1,r0,r1)=>`M${P([pol(a0,r0)])}A${r0} ${r0} 0 0 1 ${P([pol(a1,r0)])}L${P([pol(a1+1.5,r1)])}A${r1} ${r1} 0 0 0 ${P([pol(a0-1.5,r1)])}Z`;
o+=`<g id="Xgaze"><g id="Xpup"><g clip-path="url(#Xpc2)">`+cc(RP,'id="Xwake" fill="#050308"')+cc(RP,'fill="url(#Xpv)"')+`<path d="${win(196,262,222,150)}" fill="#e8f8ff" opacity=".42" filter="url(#Xe12)" style="mix-blend-mode:screen"/><path d="M${P([pol(40,206)])}A206 206 0 0 1 ${P([pol(120,206)])}" stroke="#ffc890" stroke-width="9" fill="none" opacity=".6" filter="url(#Xe5)"/></g>`+cc(RP,'fill="none" stroke="#000" stroke-width="6"')+`</g></g>`;
// cornea, lid shadow, caustic
rg('Xcs',[[0,'#000',0],[.8,'#000',0],[1,'#0a0008',.6]]);o+=cc(RL,'fill="url(#Xcs)"');
defs+=`<clipPath id="Xec">${cc(RL-4,'')}</clipPath><clipPath id="Xec2">${cc(RL+3,'')}</clipPath>`;
o+=`<g clip-path="url(#Xec)"><path id="Xlsh" d="M${C[0]-RL-60} ${C[1]-RL-260}H${C[0]+RL+60}V${C[1]-250}C${C[0]+280} ${C[1]-440} ${C[0]-280} ${C[1]-440} ${C[0]-RL-60} ${C[1]-250}Z" fill="#14020c" opacity=".72" filter="url(#Xe28)"/><path d="M${P([pol(28,400)])}A400 400 0 0 1 ${P([pol(112,400)])}A520 520 0 0 0 ${P([pol(28,400)])}Z" fill="#ffd27a" opacity=".5" filter="url(#Xe28)" style="mix-blend-mode:screen"/></g>`;
lg('Xhl',[[0,'#ffffff',.95],[1,'#dff6ff',.25]]);
o+=`<g id="Xhi"><g filter="url(#Xe2)"><path d="${win(206,222,392,300)}" fill="url(#Xhl)"/><path d="${win(224.5,243,392,300)}" fill="url(#Xhl)"/></g><path d="${win(200,250,404,290)}" fill="#cfeeff" opacity=".28" filter="url(#Xe28)" style="mix-blend-mode:screen"/><path d="M${P([pol(35,438)])}A438 438 0 0 1 ${P([pol(84,438)])}" stroke="#fff" stroke-width="7" opacity=".75" fill="none" stroke-linecap="round" filter="url(#Xe2)"/><ellipse cx="${f(pol(20,352)[0])}" cy="${f(pol(20,352)[1])}" rx="13" ry="20" fill="#fff" opacity=".85" filter="url(#Xe2)" transform="rotate(20 ${f(pol(20,352)[0])} ${f(pol(20,352)[1])})"/></g>`;
{let s='';for(let i=0;i<380;i++)s+=`<g class="Xsp" display="none"><path stroke="#ff8a1e" stroke-opacity=".35" stroke-width="11" stroke-linecap="round"/><path stroke="#ffc04a" stroke-width="4.600" stroke-linecap="round"/><path stroke="#fffbe0" stroke-width="2" stroke-linecap="round"/></g>`;o+=`<g id="Xsparks" style="mix-blend-mode:screen">${s}</g>`}
// lid margin
o+=cc(RL,'fill="none" stroke="#e8584a" stroke-width="8"')+cc(RL+1,'fill="none" stroke="#ffc0a8" stroke-width="2" opacity=".7"');
o+=`<path d="M${P([pol(18,RL-1)])}A${RL-1} ${RL-1} 0 0 1 ${P([pol(162,RL-1)])}" stroke="#ffd8c8" stroke-width="7" opacity=".55" fill="none" stroke-linecap="round" filter="url(#Xe2)"/><path d="M${P([pol(48,RL)])}A${RL} ${RL} 0 0 1 ${P([pol(74,RL)])}M${P([pol(100,RL)])}A${RL} ${RL} 0 0 1 ${P([pol(128,RL)])}" stroke="#fff" stroke-width="4.500" opacity=".95" fill="none" stroke-linecap="round"/>`;
// ---------- eyelids, beaded like the skin. seam: y = 100 - 60 (x/R)^2
const seam=x=>100-60*(x/RL)**2;
const lidBeads=up=>{let s='';const rows=[];let d=-215;while(d<(up?640:470)){const sz=lerp(6,11.5,clamp(Math.abs(d)/260)**.8);rows.push([d,sz]);d+=sz*1.6}if(1)rows.reverse();
 for(const[dd,sz]of rows){const n=Math.ceil(2*RL/(sz*1.82));for(let i=-1;i<=n+1;i++){const x=-RL+(i+((Math.round(dd)%2)?.5:0))*sz*1.82+(r()-.5)*2,y=seam(x)*(1-dd/900)+(up?-1:1)*dd+Math.sin(x*.03+dd*.05)*2.2+(r()-.5)*2.5;if(Math.hypot(x,y)>RL+14)continue;const t=clamp(.04+.46*Math.sin(Math.PI*clamp(Math.abs(dd)/(up?520:380)))-.10*Math.max(0,Math.sin(dd*.075+Math.cos(x*.006)))+(r()-.5)*.22),li=clamp((up?.62:.34)-.5*(y/RL)-(x/RL)*.2-.22*Math.max(0,Math.sin(dd*.075+Math.cos(x*.006)))+(r()-.5)*.35);s+=`<ellipse cx="${f(C[0]+x)}" cy="${f(C[1]+y)}" rx="${f(sz*1.08)}" ry="${f(sz*(.86+r()*.2))}" fill="url(#Xk${Math.round(t*5)}_${Math.round(li*3)})"/>`}}return s};
rg('Xlg',[[0,'#fff0c8',.5],[.45,'#ff9a50',0],[.8,'#3a0414',.35],[1,'#1a0208',.75]],`gradientUnits="userSpaceOnUse" cx="${C[0]-110}" cy="${C[1]-190}" r="640"`);
defs+=`<clipPath id="Xlu"><path id="Xlup" d="M0 0"/></clipPath><clipPath id="Xll"><path id="Xllp" d="M0 0"/></clipPath>`;
o+=`<g id="Xlids" clip-path="url(#Xec2)"><path id="Xlds" d="" fill="none" stroke="#100108" stroke-width="70" opacity=".6" filter="url(#Xe12)"/>
<g clip-path="url(#Xll)"><g id="Xllm">${cc(RL+400,'fill="#7a1220"')}${lidBeads(false)}</g></g><g clip-path="url(#Xlu)"><g id="Xlum">${cc(RL+700,'fill="#7a1220"')}${lidBeads(true)}</g></g>
<g clip-path="url(#Xlu)">${cc(RL+3,'fill="url(#Xlg)" style="mix-blend-mode:soft-light"')}</g><g clip-path="url(#Xll)">${cc(RL+3,'fill="url(#Xlg)" style="mix-blend-mode:soft-light"')}</g>
<path class="Xre" fill="none" stroke="#5a0814" stroke-width="22"/><path class="Xre" fill="none" stroke="#d8443c" stroke-width="15"/><path class="Xre" fill="none" stroke="#ff9a84" stroke-width="6"/><path class="Xre" fill="none" stroke="#fff" stroke-width="2.600" stroke-dasharray="120 60 40 90" opacity=".9"/></g>`;
rg('Xev',[[.5,'#0a0410',0],[1,'#0a0410',.72]],`gradientUnits="userSpaceOnUse" cx="930" cy="520" r="1120"`);
fs.mkdirSync('build',{recursive:true});fs.writeFileSync('build/eye.json',JSON.stringify({defs,under,over:o}));console.log('eye',(defs.length+under.length+o.length)/1e6|0,'MB');
