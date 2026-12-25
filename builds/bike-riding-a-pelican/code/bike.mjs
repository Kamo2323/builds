import {B,f,P,cr,circ,D,lerp,mix,rng} from './lib.mjs';
export function tube(d,w,cols,off=[-.1,-.14],cap='round'){return cols.map((c,i)=>{const k=1-i*(.78/cols.length)-(i?0.04:0);return`<path d="${d}" fill="none" stroke="${c}" stroke-width="${f(w*k)}" stroke-linecap="${cap}" stroke-linejoin="round" transform="translate(${f(off[0]*w*i*.55)} ${f(off[1]*w*i*.55)})"/>`}).join('')}
const ln=(a,b)=>`M${a[0]} ${a[1]}L${b[0]} ${b[1]}`;
export function wheel(c,o){const {rot=0,tire,rim,spoke,hub}=o;let s='';const R=100;
 s+=`<g transform="translate(${c[0]} ${c[1]}) rotate(${rot})">`;
 let sp='';for(let i=0;i<32;i++){const a=i/32*360*D,h=9,ha=a+(i%2?1:-1)*75*D;sp+=`M${f(Math.cos(ha)*h)} ${f(Math.sin(ha)*h)}L${f(Math.cos(a)*86)} ${f(Math.sin(a)*86)}`}
 s+=`<path d="${sp}" stroke="${spoke[0]}" stroke-width="1.5" fill="none"/><path d="${sp}" stroke="${spoke[1]}" stroke-width=".6" fill="none" transform="translate(-.4 -.5)"/>`;
 s+=`<circle r="94.5" fill="none" stroke="${tire[0]}" stroke-width="11"/><circle r="97" fill="none" stroke="${tire[1]}" stroke-width="2.6"/><circle r="91.5" fill="none" stroke="${tire[2]}" stroke-width="3"/>`;
 let tr='';for(let i=0;i<120;i++){const a=i*3*D;tr+=`M${f(Math.cos(a)*97.5)} ${f(Math.sin(a)*97.5)}L${f(Math.cos(a+.018)*100.4)} ${f(Math.sin(a+.018)*100.4)}`}s+=`<path d="${tr}" stroke="${tire[0]}" stroke-width="2" />`;
 s+=`<circle r="86.5" fill="none" stroke="${rim[0]}" stroke-width="7"/><circle r="87.5" fill="none" stroke="${rim[1]}" stroke-width="3.6"/><circle r="88.6" fill="none" stroke="${rim[2]}" stroke-width="1.2"/>`;
 let nip='';for(let i=0;i<32;i++){const a=i/32*360*D;nip+=`M${f(Math.cos(a)*81)} ${f(Math.sin(a)*81)}L${f(Math.cos(a)*85)} ${f(Math.sin(a)*85)}`}s+=`<path d="${nip}" stroke="${rim[2]}" stroke-width="2.4"/></g>`;
 // fixed light on the rim
 s+=`<g transform="translate(${c[0]} ${c[1]})"><path d="M-84 -22A87 87 0 0 1 -10 -86.5" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="2.2" stroke-linecap="round"/><path d="M-95 -30A99 99 0 0 1 10 -99" fill="none" stroke="${tire[3]||'#fff'}" stroke-opacity=".8" stroke-width="1.8" stroke-linecap="round"/><circle r="10" fill="${hub[0]}"/><circle r="7.5" fill="${hub[1]}"/><circle cx="-1.5" cy="-2" r="4" fill="${hub[2]}"/></g>`;
 return s}
// full road bike; pal: frame[4 dark->light], metal[4], rubber[4], leather[4], gold[4]
export function bike(p,o={}){const {rh,fh,bb,sc,st,ht,hb,stem}=B;const {rot=12,crank=35,id=''}=o;let s='';
 const W={tire:p.rubber,rim:p.rim,spoke:p.spoke,hub:p.metal.slice(1)};
 const pedal=(ang,back)=>{const a=ang*D,e=[bb[0]+Math.cos(a)*48,bb[1]+Math.sin(a)*48];return tube(ln(bb,e),9,back?p.metal.slice(0,2):p.metal)+`<rect x="${f(e[0]-17)}" y="${f(e[1]-5)}" width="34" height="10" rx="4" fill="${p.rubber[0]}"/><rect x="${f(e[0]-15)}" y="${f(e[1]-4)}" width="30" height="3" rx="1.5" fill="${p.metal[2]}"/>`};
 s+=pedal(crank+180,true);
 s+=`<g class="${id}rw">${wheel(rh,{...W,rot})}</g><g class="${id}fw">${wheel(fh,{...W,rot:rot*1.7})}</g>`;
 // sprocket + chain
 const cr2=30,rr=13;s+=circle(rh,rr+2,p.metal[0])+circle(rh,rr-2,p.metal[1]);
 const chain=`M${rh[0]} ${rh[1]-rr}L${bb[0]} ${bb[1]-cr2}A${cr2} ${cr2} 0 1 1 ${bb[0]-4} ${bb[1]+cr2}L${rh[0]+8} ${rh[1]+rr+20}L${rh[0]-6} ${rh[1]+rr}`;
 s+=`<path d="${chain}" fill="none" stroke="${p.rubber[0]}" stroke-width="5"/><path d="${chain}" fill="none" stroke="${p.metal[2]}" stroke-width="3" stroke-dasharray="3.2 2.6"/>`;
 s+=`<circle cx="${rh[0]+8}" cy="${rh[1]+rr+14}" r="6.5" fill="${p.metal[1]}" stroke="${p.metal[3]}" stroke-width="1.5"/>`;
 // stays + fork
 const fork=`M${hb[0]} ${hb[1]}C${hb[0]+20} ${hb[1]+62} ${fh[0]-19} ${fh[1]-32} ${fh[0]} ${fh[1]}`;
 s+=tube(ln(rh,[bb[0]-4,bb[1]]),10,p.frame)+tube(ln(rh,[sc[0]-1,sc[1]+6]),8.5,p.frame)+tube(fork,11,p.chrome||p.frame);
 // main
 s+=tube(ln(st,sc),9.5,p.metal)+tube(ln(sc,bb),15.5,p.frame)+tube(ln([hb[0]-3,hb[1]-6],bb),17.5,p.frame)+tube(ln([sc[0]+2,sc[1]+5],[ht[0]+3,ht[1]+9]),14.5,p.frame)+tube(ln(ht,hb),19,p.frame);
 // lugs
 const lug=(a,b,w)=>tube(ln(a,b),w,p.gold,[-.1,-.14],'butt');
 s+=lug([ht[0]-1,ht[1]-2],[ht[0]+.6,ht[1]+3],22)+lug([hb[0]-1,hb[1]-2],[hb[0]+.4,hb[1]+2],22)+lug([sc[0]-1,sc[1]-3],[sc[0]+1,sc[1]+3],18);
 const bd=(u,a,b)=>[lerp(a[0],b[0],u),lerp(a[1],b[1],u)];
 s+=tube(ln(bd(.3,bb,hb),bd(.34,bb,hb)),18.5,p.gold,[-.1,-.14],'butt')+tube(ln(bd(.66,bb,hb),bd(.70,bb,hb)),18.5,p.gold,[-.1,-.14],'butt')+tube(ln(bd(.42,sc,bb),bd(.47,sc,bb)),16.5,p.gold,[-.1,-.14],'butt');
 s+=`<ellipse cx="242" cy="-128" rx="6" ry="9" fill="${p.gold[2]}" stroke="${p.gold[0]}" stroke-width="1.5" transform="rotate(-16 242 -128)"/>`;
 // brakes
 s+=tube('M240 -101C262 -108 280 -100 283 -84',6,p.metal)+tube('M70 -116C40 -126 14 -116 6 -104',6,p.metal);
 // crankset
 let teeth='';for(let i=0;i<36;i++){const a=i*10*D;teeth+=`M${f(bb[0]+Math.cos(a)*29)} ${f(bb[1]+Math.sin(a)*29)}L${f(bb[0]+Math.cos(a)*34)} ${f(bb[1]+Math.sin(a)*34)}`}
 s+=`<path d="${teeth}" stroke="${p.metal[1]}" stroke-width="2.6"/><circle cx="${bb[0]}" cy="${bb[1]}" r="28" fill="none" stroke="${p.metal[1]}" stroke-width="6"/><circle cx="${bb[0]}" cy="${bb[1]}" r="28.6" fill="none" stroke="${p.metal[3]}" stroke-width="1.6"/>`;
 for(let i=0;i<5;i++){const a=(i*72+crank)*D;s+=tube(ln(bb,[bb[0]+Math.cos(a)*25,bb[1]+Math.sin(a)*25]),6,p.metal.slice(0,3))}
 s+=pedal(crank,false)+circle(bb,8,p.metal[2])+circle(bb,4,p.metal[0]);
 // saddle
 s+=`<path d="M30 -176C52 -164 88 -164 112 -175" fill="none" stroke="${p.metal[2]}" stroke-width="3.5"/><path d="M16 -190C20 -202 44 -203 62 -196C84 -190 110 -192 128 -187C137 -184 136 -177 126 -177C104 -176 88 -172 72 -168C50 -163 18 -168 16 -190Z" fill="${p.leather[0]}"/><path d="M18 -191C24 -200 44 -201 62 -194.500C84 -188 110 -190 127 -186C131 -184 131 -181 125 -181C104 -181 84 -180 66 -177C44 -174 20 -178 18 -191Z" fill="${p.leather[1]}"/><path d="M24 -194C34 -200 48 -198 62 -193C82 -187 104 -188 120 -186" fill="none" stroke="${p.leather[3]}" stroke-width="2.6" stroke-linecap="round"/>`;
 [[28,-186],[38,-182],[50,-181]].forEach(q=>s+=circle(q,2.2,p.gold[2]));
 // stem, drop bar, hoods
 s+=tube(ln([ht[0]-2,ht[1]-6],[232,-170]),10,p.metal)+tube(ln([232,-170],[268,-176]),11,p.metal);
 const bar='M268 -176C290 -180 312 -180 318 -166C324 -148 316 -130 296 -127C288 -126 280 -127 272 -128';
 s+=tube(bar,12.5,p.tape);let tp='';for(let i=0;i<7;i++)tp+=`M${f(318-i*.4)} ${f(-160+i*4.6)}l-7 -2`;s+=`<path d="${tp}" stroke="${p.tape[0]}" stroke-width="1.2" opacity=".6"/>`;
 s+=`<path d="M300 -184C312 -198 326 -200 330 -190C333 -182 326 -172 317 -166Z" fill="${p.leather[0]}"/><path d="M304 -184C313 -195 324 -197 327 -190" fill="none" stroke="${p.leather[3]}" stroke-width="2.2"/>`+tube('M327 -186C340 -172 342 -150 332 -132',5,p.metal);
 return s}
const circle=(c,r,col)=>`<circle cx="${c[0]}" cy="${c[1]}" r="${r}" fill="${col}"/>`;
export {circle,ln};
