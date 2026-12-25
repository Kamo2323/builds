export const D=Math.PI/180;
export function rng(s){return()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
export const lerp=(a,b,t)=>a+(b-a)*t, clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
export const f=n=>(Math.round(n*10)/10).toString();
export const P=a=>a.map(p=>f(p[0])+' '+f(p[1])).join('L');
export const mixP=(a,b,t)=>[lerp(a[0],b[0],t),lerp(a[1],b[1],t)];
// catmull-rom -> bezier path
export function cr(pts,closed=false,k=1/6){const n=pts.length,g=i=>closed?pts[(i+n)%n]:pts[clamp(i,0,n-1)];
 let s='M'+f(pts[0][0])+' '+f(pts[0][1]);const m=closed?n:n-1;
 for(let i=0;i<m;i++){const a=g(i-1),b=g(i),c=g(i+1),d=g(i+2);
  s+=`C${f(b[0]+(c[0]-a[0])*k)} ${f(b[1]+(c[1]-a[1])*k)} ${f(c[0]-(d[0]-b[0])*k)} ${f(c[1]-(d[1]-b[1])*k)} ${f(c[0])} ${f(c[1])}`}
 return s+(closed?'Z':'')}
export function crAt(pts,u){const n=pts.length-1,x=clamp(u,0,1)*n,i=Math.min(n-1,Math.floor(x)),t=x-i,g=j=>pts[clamp(j,0,n)];
 const [a,b,c,d]=[g(i-1),g(i),g(i+1),g(i+2)],q=k=>.5*((2*b[k])+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t);return[q(0),q(1)]}
export function sample(pts,n){return Array.from({length:n+1},(_,i)=>crAt(pts,i/n))}
export function hex(c){const n=parseInt(c.slice(1),16);return[n>>16,n>>8&255,n&255]}
export function mix(a,b,t){const A=hex(a),B=hex(b);return'#'+A.map((v,i)=>Math.round(lerp(v,B[i],clamp(t))).toString(16).padStart(2,'0')).join('')}
export function ramp(cs,t){t=clamp(t)*(cs.length-1);const i=Math.min(cs.length-2,Math.floor(t));return mix(cs[i],cs[i+1],t-i)}
// feather in local coordinates pointing +x. returns {d, rachis, barbs}
export function feather(L,W,o={}){const {bend=0,tip=.5,r=Math.random,splits=0,asym=.38,barb=0}=o;
 const cy=x=>bend*L*(x/L)**2;const prof=t=>{const a=Math.min(1,Math.pow(t/.18,.6));const k=1-tip*.55;const b=t>k?Math.sqrt(Math.max(0,1-((t-k)/(1-k))**2)):1;return (.35+.65*a)*b*(1-.12*(1-t))};
 const N=14,up=[],dn=[];for(let i=0;i<=N;i++){const t=i/N,x=t*L;up.push([x,cy(x)-W*asym*prof(t)]);dn.push([x,cy(x)+W*(1-asym)*prof(t)])}
 const cut=(arr,s)=>{for(let k=0;k<splits;k++){const i=5+Math.floor(r()*(N-7)),q=arr[i];if(!q)continue;const x=q[0];arr.splice(i,1,[x-L*.012,q[1]],[x-L*.05,lerp(cy(x),q[1],.45+.3*r())],[x+L*.006,q[1]+s*.5])}};
 cut(dn,1);if(splits>1)cut(up,-1);
 const all=[...up,...dn.reverse()];const d=splits?'M'+P(all)+'Z':cr(all,true,.16);
 const ra=[];for(let i=0;i<=8;i++){const x=i/8*L*.97;ra.push([x,cy(x)])}
 let b='';for(let i=0;i<barb;i++){const t=.06+.9*i/barb,x=t*L,w=prof(Math.min(1,t+.07));const s=L*.07+W*.12;b+=`M${f(x)} ${f(cy(x))}L${f(Math.min(L*.995,x+s))} ${f(cy(x+s)-W*asym*w*.93)}M${f(x)} ${f(cy(x))}L${f(Math.min(L*.995,x+s*1.25))} ${f(cy(x+s*1.25)+W*(1-asym)*w*.93)}`}
 return{d,rachis:cr(ra),barbs:b,cy}}
// wing: returns rows of {x,y,a,L,W,t,kind,i}
export function wing(o){const {S,E,W,T,aBody,aWrist,aTip,lSec,lWrist,lPrim,nS=13,nP=10,wS=46,wP=40,r}=o;const arm=[S,E,W],hand=[W,mixP(W,T,.5),T];const out=[];
 const jit=k=>(r()-.5)*k;
 const row=(kind,lm,off,nMul,wm)=>{const a=[];const ns=Math.round(nS*nMul),np=Math.round(nP*nMul);
  for(let i=0;i<np;i++){const t=(i+.5)/np;const b=crAt(hand,t);const an=lerp(aWrist,aTip,Math.pow(t,.85))+jit(1.6);const L=lPrim*(1-.28*Math.pow(1-t,1.5)-.22*Math.pow(t,5))*lm;a.push({x:b[0],y:b[1],a:an,L:lerp(lWrist*lm,L,clamp(t*2.4)),W:wP*wm*lerp(1.08,.9,t),t:.5+.5*t,kind,prim:true,i})}
  a.reverse();
  for(let i=ns-1;i>=0;i--){const t=(i+.5)/ns;const b=crAt(arm,t);a.push({x:b[0],y:b[1],a:lerp(aBody,aWrist,Math.pow(t,1.3))+jit(1.6),L:lerp(lSec,lWrist,t)*lm*(1+jit(.05)),W:wS*wm,t:.5*t,kind,prim:false,i})}
  return a};
 return{flight:row('flight',1,0,1,1),greater:row('greater',.56,0,1.15,.92),median:row('median',.36,0,1.5,.74),lesser:row('lesser',.2,0,2.1,.56),arm,hand,edge:[S,E,W,mixP(W,T,.5),T]}}
// Bike geometry. R=100, rear hub 0,0, facing right
export const B={R:100,rh:[0,0],fh:[296,0],bb:[121,20],sc:[78,-136],st:[68,-168],ht:[235,-150],hb:[249,-108],stem:[262,-168],chain:26};
export const circ=(x,y,r)=>`M${f(x-r)} ${f(y)}a${f(r)} ${f(r)} 0 1 0 ${f(2*r)} 0a${f(r)} ${f(r)} 0 1 0 ${f(-2*r)} 0Z`;
