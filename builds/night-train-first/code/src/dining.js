// The dining car. Built in metres. x runs along the car, z across it, y up from the carpet.
import * as THREE from 'three'
import {Kit,V,M,PI,TAU,mix,clamp,smooth,rng,rbox,lathe,tube,cyl,torus,ball,shape,rrect,extrude,mould,param,seam} from './kit.js'
import {bake,WALNUT,MARQ,CARPET,VELVET,DAMASK,CEILING,METAL,LACE} from './tex.js'
import {uber,glass,BAY,NB,LAMP,DOME} from './uber.js'
export const OPENBAY=6
export const WIN={w:1.46,h:1.12,y:1.42,rt:.26,rb:.07}, WALL=1.6, LEN=BAY*NB
const swap=g=>{const u=g.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getY(i),u.getX(i));return g}
const shiftUV=(g,a,b)=>{const u=g.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,u.getX(i)+a,u.getY(i)+b);return g}

export function materials(R){
  const T={walnut:bake(R,[1.5,.75],[2048,1024],WALNUT),marq:bake(R,[.46,.96],[1024,2048],MARQ),carpet:bake(R,[BAY*2/3,1.24],[2048,2048],CARPET),velvet:bake(R,[.8,.8],[1024,1024],VELVET),
    damask:bake(R,[.36,.36],[1024,1024],DAMASK),ceil:bake(R,[BAY*2,3.66],[4096,3072],CEILING),metal:bake(R,[.5,.5],[1024,1024],METAL),lace:bake(R,[.2,.2],[512,512],LACE)}
  const shadeGlow=`float h=(vO.y+.07)/.14;float pl=.75+.25*cos(atan(vO.z,vO.x)*52.);float hot=exp(-pow((h-.42)/.42,2.));em=vec3(1.,.52,.2)*(1.1+4.2*hot)*pl*(.55+.6*pow(sat(dot(N,V)),.7))*uLampI;`
  return {
    walnut:uber({tex:T.walnut,r:1.,bump:1,f0:.05}),walnutD:uber({tex:T.walnut,col:[.5,.46,.44],r:1.15,f0:.05}),marq:uber({tex:T.marq,col:[.62,.56,.5],r:1.,bump:1,f0:.05}),
    carpet:uber({tex:T.carpet,col:[2.6,2.3,2.2],r:1,sheen:[.07,.04,.03],bump:1}),
    velvet:uber({tex:T.velvet,col:[.007,.072,.046],r:1,sheen:[.05,.3,.2],bump:1,f0:.025}),
    drape:uber({tex:T.velvet,col:[.007,.066,.042],r:1,sheen:[.05,.28,.19],double:true,f0:.025,tr:.03}),
    linen:uber({tex:T.damask,r:1,tr:.25,double:true,f0:.035}),napkin:uber({tex:T.damask,col:[1,.97,.92],r:1.1,double:true,tr:.2}),
    ceiling:uber({tex:T.ceil,r:1,double:true,f0:.05}),
    brass:uber({tex:T.metal,col:[1.,.66,.26],r:.24,m:1,bump:.7}),brassD:uber({tex:T.metal,col:[.72,.43,.16],r:.4,m:1,bump:1}),gold:uber({col:[1.,.7,.28],r:.22,m:1}),silver:uber({tex:T.metal,col:[.95,.93,.88],r:.15,m:1,bump:.5}),
    braid:uber({tex:T.lace,col:[.82,.5,.15],r:.75,m:.35,bump:2,double:true}),
    china:uber({double:true,col:[.86,.83,.76],r:.12,f0:.05,tr:.1}),cobalt:uber({col:[.006,.02,.1],r:.1,f0:.06}),
    shade:uber({col:[.75,.55,.36],r:.9,layer:1,double:true,hook:shadeGlow}),
    sshade:uber({col:[.75,.55,.36],r:.9,layer:1,double:true,hook:`float h=(vO.y-1.74)/.09;float hot=exp(-pow((h-.35)/.5,2.));em=vec3(1.,.5,.19)*(1.+3.4*hot)*uLampI;`}),
    bulb:uber({em:[46,26,10],layer:1,hook:`em*=uLampI;`}),
    dome:uber({col:[.8,.7,.55],r:.25,layer:1,hook:`float q=sat(dot(N,V));em=vec3(1.,.66,.36)*(1.4+4.2*q*q)*uLampI;`}),
    rose:uber({col:[.36,.008,.016],r:.6,sheen:[.22,.03,.03],double:true,tr:.35,hook:`col*=.55+.9*vUv.y*vUv.y;col*=.8+.5*vId;`}),cream:uber({col:[.75,.55,.36],r:.6,double:true,tr:.45,hook:`col*=.6+.5*vUv.y;`}),
    leaf:uber({col:[.02,.07,.018],r:.42,double:true,tr:.4}),black:uber({col:[.012,.011,.011],r:.32}),paper:uber({col:[.8,.74,.6],r:.8,double:true,hook:`float ln=step(.5,fract(vUv.y*90.))*step(.15,fract(vUv.y*9.))*step(abs(vUv.x),.035+.012*h11(floor(vUv.y*90.)));col*=1.-.6*ln*step(abs(vUv.y),.07);`}),
    tea:uber({double:true,col:[.12,.03,.006],r:.05,f0:.04}),cake:uber({col:[.1,.035,.018],r:.5}),berry:uber({col:[.4,.01,.02],r:.18,f0:.05}),bread:uber({col:[.45,.23,.08],r:.7,bump:0,hook:`col*=.5+1.*fbm2(vO.xz*60.+vO.y*30.);`}),
    etched:uber({col:[.3,.34,.36],r:.3,f0:.06,layer:1,hook:`vec2 q=vUv;float a=atan(q.x,q.y+.1),l=length(q+vec2(0,.1));float d=abs(l-.2-.02*cos(a*16.))-.004;d=min(d,abs(l-.11*(.6+.4*cos(a*8.)))-.003);for(int i=0;i<3;i++){vec2 e=abs(q)-vec2(.25-.02*float(i),.48-.02*float(i));d=min(d,abs(max(e.x,e.y))-.0016);}d=min(d,max(abs(sin(a*12.))*l-.003,max(.215-l,l-.36)));float et=smoothstep(.0015,-.0015,d);em=mix(vec3(1.,.56,.24)*.34,vec3(1.,.74,.45)*1.1,et)*(.7+.5*fbm2(q*4.))*uLampI;rough=mix(.12,.7,et);`}),
    candle:uber({col:[.85,.75,.58],r:.5,tr:.5}),
    crystal:glass({refract:.035,layer:4}),wine:glass({refract:.02,tint:[.28,.006,.02],layer:4,order:-1}),champ:glass({refract:.03,tint:[1.,.72,.3],layer:4,order:-1}),bottle:uber({col:[.006,.016,.008],r:.07,f0:.06}),label:uber({col:[.7,.62,.45],r:.7}),
    pane:glass({layer:2,code:`
     vec2 w=vec2(vP.x,vP.y);vec3 g=N;g.xy+=(vec2(fbm2(w*3.1),fbm2(w*3.1+9.))-.5)*.006;g=normalize(g);
     vec3 R=reflect(-V,g);float nv2=sat(abs(dot(V,g)));float Fr=.045+.95*pow(1.-nv2,5.);Fr=Fr*1.75;
     vec2 q=vec2(mod(vP.x+BAY*4.,BAY)-BAY*.5,vP.y-${WIN.y});vec2 e=vec2(${WIN.w/2},${WIN.h/2})-abs(q);float ed=min(e.x,e.y+.03*step(0.,q.y));float cn=length(max(vec2(.42)-e,0.));
     float n=fbm2(vP.xy*9.+sign(vP.z)*7.);float fr=smoothstep(.10,-.03,ed-.10*n+.03-.55*cn*cn*(q.y<0.?1.:.35));
     // frost ferns
     float fern=0.;{vec2 p=vP.xy*5.;for(int i=0;i<4;i++){p=rot(1.1)*p*1.7+3.1;float v=fbm2(p);fern=max(fern,(1.-smoothstep(0.,.07,abs(v-.5)))*(1.-.18*float(i)));}}
     fr*=.35+.65*fern;fr=sat(fr);
     vec3 back=textureLod(tBack,suv+(vec2(n,fern)-.5)*fr*.02,0.).rgb;vec3 env=textureLod(tEnv,box(vP,R),0.).rgb;
     vec3 ice=giE(vP-vec3(0,0,sign(vP.z)*.15),vec3(0,0,-sign(vP.z)))*.5+vec3(.05,.09,.17)*1.1;
     c=back*(1.-Fr)*.96+env*Fr;c=mix(c,ice*(.5+.8*fern),fr*.72);`})
  }
}
const pleat=(r0,r1,h,n,amp)=>param((u,v)=>{const a=u*TAU,r=mix(r0,r1,v)*(1+.04*Math.sin(v*PI))+amp*Math.cos(a*n);return[Math.cos(a)*r,(v-.5)*h,Math.sin(a)*r]},n*4,8)
function roseHead(k,mat,m,seed){
  const r=rng(seed);for(let i=0;i<15;i++){const t=i/14,a=i*2.4+r()*.3,w=mix(.010,.031,t),h=mix(.030,.034,t),open=mix(.02,.95,t*t);
    const g=param((u,v)=>{const x=(u-.5)*2,c=x*1.15*(1-.15*v),rad=mix(.004,.013,t)+Math.sin(v*PI*.5)*w*open*.8+Math.pow(v,4)*.010*t,y=v*h*(1-.22*x*x)-Math.pow(v,5)*.009*t;const ph=c*mix(1.5,.72,t);return[Math.cos(ph)*rad,y,Math.sin(ph)*rad]},8,7,(u,v)=>[u,v])
    k.add(mat,g,m.clone().multiply(M(0,0,0,0,a,0)))}
}
export function lampKit(){
  const k=new Kit()
  k.add('brass',lathe([[0,0],[.062,0],[.064,.006],[.058,.012],[.04,.016],[.03,.026],[.034,.034],[.022,.044],[.010,.07],[.009,.12],[.016,.135],[.019,.15],[.014,.165],[.007,.18],[.006,.3],[.011,.306],[.011,.335],[.004,.34]],48),M(0,0,0))
  k.add('shade',pleat(.122,.07,.14,52,.0018),M(0,.425,0));k.add('braid',lathe([[.119,0],[.1245,0],[.1245,.009],[.119,.009]],64),M(0,.349,0));k.add('braid',lathe([[.068,0],[.0735,0],[.0735,.006],[.068,.006]],48),M(0,.491,0))
  const bead=cyl(.0014,.02,5);for(let i=0;i<110;i++){const a=i/110*TAU;k.add('braid',bead,M(Math.cos(a)*.1215,.339,Math.sin(a)*.1215))}
  k.add('bulb',ball(.019,14,10),M(0,.4,0));k.add('brass',ball(.008,12,8),M(0,.505,0));return k
}
const plate=(R,mat,rim=true)=>{const k=new Kit();k.add(mat,lathe([[0,.006],[R*.62,.006],[R*.68,.009],[R*.97,.019],[R,.02],[R,.0185],[R*.7,.002],[R*.6,0],[0,0]],72));if(rim){k.add('gold',torus(R*.985,.0011,6,96),M(0,.0198,0,PI/2));k.add('gold',torus(R*.7,.0007,5,80),M(0,.0105,0,PI/2))}return k}
const goblet=(h,r,bowl)=>lathe([[0,.002],[.030,.002],[.031,.0035],[.012,.007],[.0035,.014],[.003,h-bowl-.012],[.006,h-bowl],[r*.72,h-bowl*.82],[r,h-bowl*.45],[r*.86,h],[r*.85,h+.0008],[r*.835,h],[r*.97,h-bowl*.45],[r*.69,h-bowl*.79],[.001,h-bowl+.006]],40)
const liquid=(h,r,bowl,f)=>lathe([[0,h-bowl+.007],[r*.67,h-bowl*.78],[mix(r*.67,r*.955,clamp((f-.2)/.35)),h-bowl*(1-f)],[0,h-bowl*(1-f)+.0002]],40)
const knife=()=>{const k=new Kit();k.add('silver',rbox(.085,.007,.0095,.003,2));const s=new THREE.Shape();s.moveTo(0,-.006);s.lineTo(.1,-.0085);s.quadraticCurveTo(.128,-.006,.13,.007);s.lineTo(0,.005);const g=extrude(s,.0014,.0004,8,1);g.rotateX(-PI/2);k.add('silver',g,M(.042,-.0005,0));return k}
const fork=()=>{const k=new Kit();const b=x=>.004+.010*smooth(.05,.11,x)-.016*smooth(.11,.16,x);k.add('silver',param((u,v)=>{const x=mix(-.075,.135,u),a=v*TAU,w=mix(.0055,.0027,smooth(-.07,.02,x))+.0085*smooth(.06,.1,x);return[x,b(x)+Math.sin(a)*.0013,Math.cos(a)*w]},40,10));for(let i=0;i<4;i++)k.add('silver',tube([[.13,b(.13),-.0095+i*.00633],[.15,b(.15),-.0093+i*.0062],[.178,b(.178)+.002,-.0087+i*.0058]],.0012,8,5));return k}
const spoon=()=>{const k=new Kit();k.add('silver',param((u,v)=>{const x=mix(-.07,.08,u),a=v*TAU;return[x,.004+.004*smooth(.02,.08,x)+Math.sin(a)*.0013,Math.cos(a)*mix(.0052,.0024,smooth(-.06,.03,x))]},24,8));k.add('silver',param((u,v)=>{const a=u*TAU,r=v;return[.103+Math.cos(a)*r*.026,.008-.008*(1-r*r),Math.sin(a)*r*.017]},28,8));return k}
const cup=()=>{const k=new Kit();k.add('china',lathe([[0,.004],[.02,.003],[.022,0],[.024,.004],[.036,.02],[.044,.05],[.0455,.056],[.0435,.0555],[.034,.02],[.02,.008],[0,.007]],40));k.add('gold',torus(.0447,.001,5,56),M(0,.0558,0,PI/2));k.add('tea',lathe([[0,.044],[.0415,.044]],32));k.add('china',tube([[.04,.046,0],[.06,.05,0],[.066,.034,0],[.052,.018,0],[.036,.02,0]],.003,20,8));return k}
function tableBase(){
  const k=new Kit(),a=.40,b=.46,rc=.05,H=.745,drop=.40
  // Cloth. A flat top that falls into folds, deepest at the corners.
  const per=u=>{const L=[2*a-2*rc,2*b-2*rc],arc=rc*PI/2,P=2*(L[0]+L[1])+4*arc;let s=((u%1)+1)%1*P;const C=[[a-rc,-b+rc,-PI/2],[a-rc,b-rc,0],[-a+rc,b-rc,PI/2],[-a+rc,-b+rc,PI]],S=[[ -a+rc,-b,1,0,L[0]],[a,-b+rc,0,1,L[1]],[a-rc,b,-1,0,L[0]],[-a,b-rc,0,-1,L[1]]]
    for(let i=0;i<4;i++){if(s<S[i][4])return[S[i][0]+S[i][2]*s,S[i][1]+S[i][3]*s,S[i][3],-S[i][2],0];s-=S[i][4];if(s<arc){const t=s/arc,an=C[i][2]+t*PI/2;return[C[i][0]+Math.cos(an)*rc,C[i][1]+Math.sin(an)*rc,Math.cos(an),Math.sin(an),Math.sin(t*PI)]}s-=arc}return[S[0][0],S[0][1],0,-1,0]}
  const nu=320,nv=18,cornerAt=u=>{let m=0;for(let d=-6;d<=6;d++)m+=per(u+d*.0042)[4]*(1-Math.abs(d)/7);return Math.min(1,m/2.2)}
  const sk=param((u,v)=>{const p=per(u),c=cornerAt(u),d=v*drop,f=smooth(.02,1,v),w=Math.sin(u*TAU*19+Math.sin(u*TAU*3)*1.4),w2=Math.sin(u*TAU*43+1.7);let o=.004+.012*Math.sin(Math.min(1,v*4)*PI/2)+f*(.022*w+.006*w2)+c*f*.075+.02*v;const q=Math.min(1,v/.04);const y=H-d*(1-.0*c)-.004*(1-Math.sqrt(1-(1-q)*(1-q)))*0+.006*f*w;return[p[0]+p[2]*o,v<.001?H:y,p[1]+p[3]*o]},nu,nv,(u,v,p)=>[u*3.36,v*drop])
  k.add('linen',seam(sk,nu,nv));
  k.add('linen',param((u,v)=>{const p=per(u);const r=v;return[p[0]*r+p[2]*.004*r,H+.0004*Math.sin(p[0]*r*31)*Math.cos(p[1]*r*27)*0,p[1]*r+p[3]*.004*r]},160,10,(u,v,p)=>[p[0],p[2]],true))
  k.add('braid',param((u,v)=>{const p=per(u),c=cornerAt(u),w=Math.sin(u*TAU*19+Math.sin(u*TAU*3)*1.4),w2=Math.sin(u*TAU*43+1.7),o=.018+.022*w+.006*w2+c*.075+.02;return[p[0]+p[2]*(o+.001),H-drop+.006*w+.008-v*.012,p[1]+p[3]*(o+.001)]},nu,1,(u,v)=>[u*3.4,v*.012]))
  k.add('brassD',cyl(.04,.7,20),M(0,.36,0));k.add('brassD',cyl(.2,.03,32,.17),M(0,.015,0))
  return {k,H}
}
// Local table frame. +z is the window side.
export function tableKits(){
  const {k:base,H}=tableBase(),out=[]
  const setting=(k,x,s,kind)=>{const z=-.09;
    const P=(g,dx,dz,ry=0,dy=0)=>k.kit(g,M(x-s*dx*0+dx*s,H+.001+dy,z+dz*s,0,s>0?PI/2+ry:-PI/2+ry,0))
    const put=(g,fx,fz,ry=0,dy=0)=>k.kit(g,M(x+fx*s,H+.001+dy,z+fz*s,0,(s>0?0:PI)+ry,0))
    if(kind!=='tea'){put(plate(.148,'cobalt'),0,0);put(plate(.122,'china'),0,0,0,.008)
      put(fork(),0,.176,PI,.001);put(fork(),-.004,.198,PI,.001);put(knife(),0,-.172,PI,.0045);put(spoon(),0,-.196,PI,.001)
      const g1=new Kit();g1.add('crystal',goblet(.205,.044,.105));g1.add('wine',liquid(.205,.044,.105,.4));put(g1,-.15,-.135)
      const g2=new Kit();g2.add('crystal',goblet(.172,.034,.085));put(g2,-.185,-.055)
      const g3=new Kit();g3.add('crystal',goblet(.228,.024,.142));g3.add('champ',liquid(.228,.024,.142,.74));put(g3,-.13,-.215)
    }else{put(plate(.085,'china'),0,0);const c=cup();c.kit(spoon(),M(.012,.0035,.052,0,.5,.03,.62));put(c,0,0,.7,.011);put(plate(.1,'china'),-.02,.2);const m=new Kit();m.add('cake',lathe([[0,0],[.033,0],[.035,.004],[.034,.034],[.03,.038],[0,.039]],28));for(let i=0;i<5;i++)m.add('berry',ball(.0085,12,8),M(Math.cos(i*1.26)*.015,.044,Math.sin(i*1.26)*.015));m.add('berry',ball(.009,12,8),M(0,.05,0));put(m,-.02,.2,0,.008)}
    if(kind==='dinner'){ // folded napkin fan
      const n=param((u,v)=>{const a=mix(-1.15,1.15,u),r=.02+v*.105,p=Math.abs(((u*11)%1)*2-1);return[Math.sin(a)*r,.012+Math.cos(a)*r*.93,(p-.5)*.026*v+.004]},110,6,(u,v)=>[u*.3,v*.1]);k.add('napkin',n,M(x,H+.017,z,0,PI/2*s,0));k.add('gold',torus(.013,.0035,10,28),M(x,H+.031,z,0,0,0))
    }
    if(kind==='fine'){k.add('silver',lathe([[.108,0],[.111,.004],[.107,.012],[.1,.045],[.078,.078],[.045,.096],[.012,.103],[.007,.108],[.014,.118],[.013,.13],[0,.136]],64),M(x,H+.02,z))}
  }
  for(const kind of['dinner','tea','fine']){
    const k=new Kit();k.kit(base);const lz=LAMP[1]-1.12;k.kit(lampKit(),M(0,H,lz))
    setting(k,.225,1,kind);setting(k,-.225,-1,kind)
    const vx=kind==='tea'?-.2:.2,vm=M(vx,H,lz+.05);k.add('silver',lathe([[0,0],[.028,0],[.03,.004],[.014,.012],[.012,.03],[.026,.06],[.029,.085],[.02,.112],[.024,.122],[.0225,.1225],[.018,.112]],36),vm)
    const r=rng(kind.length*7+3);for(let i=0;i<7;i++){const a=i*2.4,t=i?1:0,d=.042*t*(.8+.4*r()),y=.165+.03*(1-t)+r()*.016;const tip=V(Math.cos(a)*d,y,Math.sin(a)*d);k.add('leaf',tube([[0,.09,0],[tip.x*.4,y*.7,tip.z*.4],[tip.x,y,tip.z]],.0017,6,5),vm);roseHead(k,kind==='fine'&&i%2?'cream':'rose',vm.clone().multiply(M(tip.x,tip.y,tip.z,Math.sin(a)*.75*t,0,-Math.cos(a)*.75*t,1.05)),i*13+5)}
    const lf=param((u,v)=>{const w=Math.sin(Math.pow(u,.8)*PI)*.017;return[u*.06,.018*Math.sin(u*2.4)-Math.abs(v-.5)*.012,(v-.5)*2*w]},10,4);for(let i=0;i<11;i++){const a=i*1.9+.4;k.add('leaf',lf,vm.clone().multiply(M(Math.cos(a)*.012,.118+.03*r(),-Math.sin(a)*.012,0,a,.55-r()*.7)))}
    if(kind==='tea'){const t=new Kit();t.add('silver',lathe([[0,0],[.04,0],[.043,.006],[.036,.012],[.058,.035],[.068,.062],[.06,.09],[.034,.108],[.034,.112],[.03,.118],[.012,.13],[.006,.134],[.012,.142],[.01,.152],[0,.156]],56));t.add('silver',tube([[.06,.045,0],[.092,.056,0],[.102,.088,0],[.126,.108,0]],.0082,20,12));t.add('black',tube([[-.05,.098,0],[-.088,.112,0],[-.108,.08,0],[-.088,.044,0],[-.058,.04,0]],.0058,24,10));k.kit(t,M(.16,H,-.0,0,2.5,0));const j=new Kit();j.add('silver',lathe([[0,0],[.028,0],[.024,.008],[.038,.03],[.034,.055],[.026,.068],[.032,.08],[.03,.08],[.024,.066]],40));j.add('silver',tube([[-.03,.062,0],[-.056,.066,0],[-.055,.034,0],[-.036,.026,0]],.0035,16,8));k.kit(j,M(.03,H,.06,0,.6,0))}
    if(kind==='fine'){const b=new Kit();b.add('silver',lathe([[0,0],[.06,0],[.064,.006],[.06,.012],[.078,.08],[.09,.165],[.096,.172],[.0945,.176],[.087,.17],[.072,.05],[0,.04]],64));for(const s of[-1,1])b.add('silver',tube([[s*.086,.13,-.022],[s*.108,.125,-.014],[s*.108,.125,.014],[s*.086,.13,.022]],.0036,16,8));const bt=M(.012,.06,0,0,0,-.32);b.add('bottle',lathe([[0,0],[.041,.002],[.043,.02],[.043,.13],[.036,.165],[.017,.2],[.0145,.215],[.0145,.27]],40),bt);b.add('gold',lathe([[.0152,.205],[.0158,.21],[.0155,.272],[.017,.28],[.012,.292],[0,.294]],28),bt);b.add('label',lathe([[.0434,.04],[.0434,.112]],40),bt);const q=rng(9);for(let i=0;i<26;i++){const a=q()*TAU,d=.02+q()*.052;b.add('crystal',rbox(.026,.024,.026,.005,1),M(Math.cos(a)*d,.145+q()*.02,Math.sin(a)*d,q()*3,q()*3,q()*3))}k.kit(b,M(-.21,H,lz+.0))}
    if(kind==='dinner'){const c=param((u,v)=>[(u-.5)*.1,v*.155,Math.abs(u-.5)*.05],2,1,(u,v)=>[(u-.5)*.1,(v-.5)*.155]);k.add('paper',c,M(-.23,H,lz+.02,-.1,PI+.35,0));const b=new Kit();b.add('silver',lathe([[0,.003],[.06,.004],[.088,.022],[.094,.034],[.092,.0345],[.058,.008],[0,.007]],48));for(let i=0;i<4;i++)b.add('bread',ball(.03,16,12),M(Math.cos(i*1.6)*.032,.027+(i==3?.022:0),Math.sin(i*1.6)*.032,0,i,0,[1.25,.72,.9]));k.kit(b,M(0,H,-.02))}
    out.push(k)}
  return out
}
export function chairKit(){
  const k=new Kit(),W=.30
  const tuft=(z,y)=>{const a=z/.118+y/.134,b=z/.118-y/.134;return Math.pow(Math.abs(Math.sin(PI*a)*Math.sin(PI*b)),.38)}
  const top=u=>1.13+.055*Math.cos(u*PI*.5)-.05*Math.pow(Math.abs(u),5)
  const body=(u,v,off,t)=>{const x=u,hw=W*(1+.05*Math.sin(v*PI)),y=mix(.40,top(x),v),z=x*hw,bx=-.21-.13*v*v-.02*v+.105*Math.pow(Math.abs(x),3.2)*smooth(.0,.35,v);const edge=Math.min(1,(1-Math.abs(x))*7)*Math.min(1,(1-v)*8)*Math.min(1,v*6+.2);return[bx+off+(t?t*(tuft(z,y-.43)-.35)*edge:0)-(t?(1-Math.sqrt(edge))*.028:0),y,z]}
  k.add('velvet',param((u,v)=>body(u*2-1,v,.045,.030),96,104,(u,v,p)=>[p[2],p[1]],true));k.add('walnut',param((u,v)=>body(u*2-1,v,-.032,0),28,24,(u,v,p)=>[p[1],p[2]]))
  const rim=[];for(let i=0;i<=24;i++)rim.push(body(-1,i/24,.0,0));for(let i=1;i<24;i++)rim.push(body(-1+i/12,1,.0,0));for(let i=24;i>=0;i--)rim.push(body(1,i/24,.0,0));k.add('walnut',tube(rim.map(p=>V(p[0],p[1]+.004,p[2]*1.012)),.0235,150,12))
  k.add('brass',tube(rim.map(p=>V(p[0]+.0225,p[1]-.006,p[2]*.985)),.0032,150,6))
  for(let i=-3;i<=3;i++)for(let j=-1;j<7;j++){if((i+j)%2)continue;const z=i*.059,y=.43+j*.067*1;const a=z/.118+(y-.43)/.134,b=z/.118-(y-.43)/.134;if(Math.abs(a-Math.round(a))>.01||Math.abs(b-Math.round(b))>.01||y<.5)continue;const u=z/W,v=(y-.4)/(top(u)-.4);if(v>.93||Math.abs(u)>.9)continue;const p=body(u,v,.045,.030);k.add('gold',ball(.0075,10,8),M(p[0]+.002,p[1],p[2],0,0,0,[.6,1,1]))}
  // carved crest
  {const p=body(0,1,0,0);k.add('gold',lathe([[0,-.004],[.03,-.004],[.034,0],[.03,.008],[.016,.012],[0,.014]],32),M(p[0]+.012,p[1]+.012,0,0,0,-PI/2));for(const s of[-1,1])k.add('gold',tube([[0,0,0],[.002,.018,s*.05],[0,.004,s*.085],[0,-.01,s*.065],[0,-.002,s*.05]],.005,20,8),M(p[0]+.014,p[1]+.012,0))}
  const cush=rbox(.5,.15,.53,.055,5);{const p=cush.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i)/.25,z=p.getZ(i)/.265;if(p.getY(i)>0)p.setY(i,p.getY(i)+.026*(1-x*x)*(1-z*z))}cush.computeVertexNormals()}k.add('velvet',cush,M(.055,.425,0))
  k.add('velvet',rbox(.53,.13,.56,.02,2),M(.04,.31,0));k.add('brass',rbox(.534,.005,.565,.002,1),M(.04,.262,0));k.add('brass',tube([[.305,.352,-.262],[.312,.352,0],[.305,.352,.262]],.0045,12,8));
  for(let i=0;i<22;i++)k.add('brass',ball(.006,8,6),M(.306,.275,-.262+i*.025,0,0,0,[.5,1,1]))
  for(const s of[-1,1]){
    k.add('velvet',rbox(.42,.085,.085,.04,5),M(.03,.655,s*.305));k.add('velvet',rbox(.40,.3,.05,.02,2),M(.03,.5,s*.302));k.add('walnut',cyl(.047,.014,28),M(.246,.655,s*.305,0,0,PI/2));k.add('brass',cyl(.017,.02,18),M(.247,.655,s*.305,0,0,PI/2));k.add('walnut',rbox(.024,.3,.05,.008,2,'y'),M(.243,.47,s*.304))
    for(const x of[-.18,.255]){k.add('walnut',lathe([[0,0],[.014,.0],[.016,.03],[.012,.05],[.022,.1],[.028,.17],[.03,.245],[0,.246]],20),M(x,.005,s*.245));k.add('brass',lathe([[0,0],[.0175,0],[.0178,.034],[.0155,.036]],18),M(x,.004,s*.245))}
  }
  return k
}
export function wallKit(open){ // one bay of the +z side, window centred on x=0
  const k=new Kit(),z=WALL,H=2.2
  const s=shape([[-BAY/2,0],[BAY/2,0],[BAY/2,H],[-BAY/2,H]]);s.holes.push(rrect(WIN.w,WIN.h,WIN.rt,WIN.rb,0,WIN.y,THREE.Path));k.add('walnut',swap(extrude(s,.07,0,20)),M(0,0,z))
  const ring=(o,i,d,b,m,zz)=>{const a=rrect(WIN.w+2*o,WIN.h+2*o,WIN.rt+o,WIN.rb+o,0,WIN.y);a.holes.push(rrect(WIN.w-2*i,WIN.h-2*i,WIN.rt-i,Math.max(.01,WIN.rb-i),0,WIN.y,THREE.Path));k.add(m,extrude(a,d,b,24,3),M(0,0,zz))}
  ring(.052,0,.026,.008,'walnutD',z-.026);ring(.0,.016,.03,.004,'brass',z+.012);ring(.062,-.05,.012,.003,'brass',z-.011)
  if(!open){k.add('brass',rbox(WIN.w-.04,.018,.014,.005,2),M(0,1.70,z+.03));k.add('brass',rbox(.014,.28,.014,.005,2),M(0,1.84,z+.03))}
  k.add('walnutD',rbox(WIN.w+.16,.03,.09,.01,3),M(0,WIN.y-WIN.h/2-.03,z-.03))
  // skirting, dado
  k.add('walnutD',mould([[z,0],[z-.035,0],[z-.035,.11],[z-.02,.135],[z-.008,.14],[z,.15]].map(p=>[p[0],p[1]]),BAY));k.add('brass',rbox(BAY,.006,.006,.002,1),M(0,.118,z-.032))
  for(const sx of[-1,1]){const g=rbox(.6,.48,.02,.008,2,'y');k.add('walnutD',g,M(sx*.36,.47,z-.006));k.add('brass',extrude((()=>{const a=rrect(.62,.5,.01);a.holes.push(rrect(.606,.486,.006,.006,0,0,THREE.Path));return a})(),.005,0),M(sx*.36,.47,z-.018))}
  // pillar with flower inlay
  for(const sx of[-1,1]){const px=sx*BAY/2;const w=.46,h=.96,y0=1.42;const a=sx<0?[0,w/2]:[-w/2,0];
    const g=new THREE.PlaneGeometry(w/2,h);g.rotateY(PI);const u=g.attributes.uv,p=g.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,-(p.getX(i)-sx*w/4)+0+(sx<0?w/2:w/2)+(0),p.getY(i)+h/2);
    for(let i=0;i<u.count;i++){const gx=p.getX(i)+(a[0]+a[1])/2;u.setXY(i,w/2-gx,p.getY(i)+h/2)}
    k.add('marq',g,M(px+(a[0]+a[1])/2,y0,z-.0015))}
  // cornice and frieze
  k.add('walnut',mould([[z,2.02],[z-.03,2.03],[z-.034,2.07],[z-.06,2.1],[z-.075,2.135],[z-.11,2.15],[z-.115,2.185],[z-.1,2.2],[z-.1,2.235],[z,2.24]],BAY));k.add('brass',mould([[z-.11,2.152],[z-.119,2.156],[z-.119,2.166],[z-.11,2.17]],BAY));k.add('gold',mould([[z-.032,2.034],[z-.038,2.038],[z-.037,2.046],[z-.032,2.05]],BAY))
  for(let i=0;i<36;i++)k.add('gold',rbox(.028,.022,.016,.004,1),M(-BAY/2+(i+.5)*BAY/36,2.118,z-.072))
  // valance
  const vw=.83;k.add('drape',param((u,v)=>{const x=mix(-vw,vw,u),n=5,sw=Math.abs(Math.sin(u*PI*n)),d=.14+.065*sw,f=Math.sin(u*PI*n*2*4)*.007*v;return[x,2.075-v*d,z-.115-.018*Math.sin(v*PI)*sw-f+.02*Math.pow(Math.abs(u*2-1),8)]},220,12,(u,v)=>[u*1.7,v*.2]))
  k.add('braid',param((u,v)=>{const x=mix(-vw,vw,u),n=5,sw=Math.abs(Math.sin(u*PI*n)),d=.14+.065*sw,f=Math.sin(u*PI*n*8)*.007;return[x,2.075-d-v*.03+.004,z-.117-f+.02*Math.pow(Math.abs(u*2-1),8)]},700,1,(u,v)=>[u*1.7,v*.03]))
  for(let i=0;i<=5;i++){const x=mix(-vw,vw,i/5);k.add('gold',ball(.011,12,8),M(x,1.925,z-.122));k.add('braid',lathe([[0,0],[.010,.001],[.008,.04],[.006,.05],[0,.052]],14),M(x,1.866,z-.122))}
  k.add('brass',tube([[-.86,2.07,z-.11],[.86,2.07,z-.11]],.011,2,12));for(const sx of[-1,1])k.add('brass',ball(.02,16,12),M(sx*.872,2.07,z-.11))
  // drapes, tied back
  for(const sx of[-1,1]){
    const w=v=>v<.6?mix(.33,.075,Math.pow(smooth(0,.6,v),1.25)):mix(.075,.15,smooth(.6,1,v)),sag=(u,v)=>v<.6?.07*Math.sin(v/.6*PI)*(1-u)*0:0
    k.add('drape',param((u,v)=>{const W=w(v),y=mix(2.05,.80,v)-.05*u*smooth(.15,.6,v)*(1-smooth(.6,.75,v)),x=sx*(.835-W*u),f=Math.cos(u*PI*12)*mix(.016,.011,smooth(.3,.6,v))*(1+.3*Math.sin(v*6+u*9));return[x,y,z-.06-f-.02*Math.sin(v/.6*PI*.5)*(v<.6?1:.6)]},110,60,(u,v)=>[u*.75,v*1.25]))
    k.add('braid',param((u,v)=>{const W=w(v)+.004,y=mix(2.05,.80,v)-.05*smooth(.15,.6,v)*(1-smooth(.6,.75,v));return[sx*(.835-W-(u-.5)*.018),y,z-.078-.02*Math.sin(v/.6*PI*.5)*(v<.6?1:.6)]},1,60,(u,v)=>[v*1.3,u*.02]))
    k.add('braid',tube([[sx*.85,1.31,z-.03],[sx*.80,1.285,z-.105],[sx*.75,1.27,z-.09],[sx*.742,1.275,z-.04]],.0085,24,8));k.add('braid',lathe([[0,0],[.013,.001],[.016,.01],[.010,.062],[.014,.072],[.009,.085],[0,.088]],16),M(sx*.80,1.175,z-.108));k.add('braid',tube([[sx*.8,1.262,z-.108],[sx*.8,1.285,z-.105]],.004,3,6))
  }
  // sconce on the right hand pillar
  {const x=BAY/2;k.add('brass',lathe([[0,0],[.045,0],[.047,.006],[.034,.012],[.018,.018],[0,.022]],32),M(x,1.66,z,-PI/2,0,0));k.add('brass',lathe([[0,0],[.012,.0],[.02,.02],[.012,.04],[0,.05]],20),M(x,1.6,z-.02));
   for(const s of[-1,1]){k.add('brass',tube([[x,1.655,z-.02],[x+s*.03,1.635,z-.07],[x+s*.075,1.64,z-.115],[x+s*.085,1.69,z-.125],[x+s*.085,1.715,z-.125]],.0055,24,8));k.add('brass',lathe([[0,0],[.018,.002],[.02,.006],[.007,.01],[.007,.03]],20),M(x+s*.085,1.705,z-.125));k.add('sshade',param((u,v)=>{const a=u*TAU,r=mix(.05,.03,v)+.0012*Math.cos(a*30);return[Math.cos(a)*r+x+s*.085,1.74+v*.085,Math.sin(a)*r+z-.125]},90,5));k.add('bulb',ball(.011,10,8),M(x+s*.085,1.765,z-.125))}}
  if(!open)k.add('pane',(()=>{const g=new THREE.ShapeGeometry(rrect(WIN.w,WIN.h,WIN.rt,WIN.rb,0,WIN.y),20);return g})(),M(0,0,z+.034))
  return k
}
export function ceilingKit(){const k=new Kit(),Y=2.2,R=1.62,A=.5
  const g=param((u,v)=>{const a=v*PI;return[(u-.5)*BAY*2,Y+A*Math.sin(a),Math.cos(a)*R]},4,72,null,true);let acc=0,py=Y,pz=R;const arc=[0];for(let i=1;i<=72;i++){const a=i/72*PI,y=Y+A*Math.sin(a),z=Math.cos(a)*R;acc+=Math.hypot(y-py,z-pz);py=y;pz=z;arc.push(acc)}const u=g.attributes.uv;for(let j=0;j<=72;j++)for(let i=0;i<=4;i++)u.setXY(j*5+i,i/4*BAY*2,arc[j]/acc*3.66);k.add('ceiling',g)
  for(const x of[-BAY,0]){const rib=(w,d,m)=>param((u,v)=>{const a=v*PI,q=u*PI,o=d*Math.sin(q);return[x+Math.cos(q)*w,Y+(A-o)*Math.sin(a),Math.cos(a)*(R-o)]},10,72,(u,v)=>[v*3.66,u*w*2],true);k.add('walnut',rib(.055,.03,0));for(const s of[-1,1])k.add('brass',tube(Array.from({length:37},(_,i)=>{const a=i/36*PI;return V(x+s*.058,Y+(A-.006)*Math.sin(a),Math.cos(a)*(R-.006))}),.006,90,8));k.add('gold',lathe([[0,0],[.07,0],[.074,.008],[.05,.016],[.03,.03],[.018,.034],[.0,.05]],40),M(x,Y+A-.03,0,PI,0,0))
    const b=x+BAY/2;k.add('brass',lathe([[.0,0],[.205,0],[.215,-.008],[.21,-.022],[.18,-.03],[.168,-.04],[.16,-.04]],72),M(b,Y+A-.002,0));k.add('dome',lathe([[.163,-.036],[.16,-.06],[.135,-.1],[.09,-.128],[.04,-.14],[0,-.142]],56),M(b,Y+A,0));k.add('brass',lathe([[0,-.172],[.006,-.168],[.011,-.158],[.006,-.148],[.02,-.14],[0,-.136]],20),M(b,Y+A,0));for(let i=0;i<12;i++){const a=i/12*TAU;k.add('gold',tube([[Math.cos(a)*.165,-.04,Math.sin(a)*.165],[Math.cos(a)*.14,-.1,Math.sin(a)*.14],[Math.cos(a)*.06,-.14,Math.sin(a)*.06],[0,-.146,0]],.0022,14,6),M(b,Y+A,0))}}
  return k
}
export function floorKit(){const k=new Kit();const g=new THREE.PlaneGeometry(BAY*2,1.24);g.rotateX(-PI/2);const u=g.attributes.uv,p=g.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,p.getX(i),.62-p.getZ(i));k.add('carpet',g,M(0,.004,0));
  for(const s of[-1,1]){const f=new THREE.PlaneGeometry(BAY*2,1.05);f.rotateX(-PI/2);const q=f.attributes.uv,w=f.attributes.position;for(let i=0;i<q.count;i++)q.setXY(i,w.getX(i),w.getZ(i));k.add('walnutD',f,M(0,0,s*1.12));k.add('brass',rbox(BAY*2,.005,.016,.002,1),M(0,.004,s*.626))}return k}
export function endKit(){ // closes the +x end. Door with etched glass.
  const k=new Kit(),x=LEN/2-.004;for(const[r,o,m]of[[.026,0,'walnut'],[.008,.03,'brass']])k.add(m,tube(Array.from({length:41},(_,i)=>{const a=i/40*PI;return V(x-.012-o,2.2+(.5-.012-o*.3)*Math.sin(a),Math.cos(a)*(1.62-.012))}),r,90,10));const s=new THREE.Shape();s.moveTo(-1.62,0);s.lineTo(1.62,0);s.lineTo(1.62,2.2);for(let i=0;i<=40;i++){const a=i/40*PI;s.lineTo(Math.cos(a)*1.62,2.2+.5*Math.sin(a))}s.closePath();s.holes.push(rrect(.82,2.02,.18,.012,0,1.03,THREE.Path));const T=M(x,0,0,0,-PI/2,0);k.add('walnut',swap(extrude(s,.05)),M(x+.05,0,0,0,-PI/2,0))
  const fr=rrect(.96,2.14,.25,.012,0,1.05);fr.holes.push(rrect(.82,2.04,.18,.012,0,1.02,THREE.Path));k.add('walnutD',extrude(fr,.03,.008,20,3),T);const f2=rrect(.84,2.07,.19,.012,0,1.015);f2.holes.push(rrect(.81,2.03,.175,.012,0,1.015,THREE.Path));k.add('brass',extrude(f2,.02,.003,20),M(x-.02,0,0,0,-PI/2,0))
  // clock
  k.add('brass',lathe([[0,0],[.13,0],[.136,.01],[.128,.026],[.112,.03],[.108,.02],[0,.018]],64),M(x-.0,2.33,0,0,0,PI/2));k.add('china',lathe([[0,0],[.106,0]],48),M(x-.0205,2.33,0,0,0,PI/2));for(let i=0;i<12;i++){const a=i/12*TAU;k.add('black',rbox(.002,.018,i%3?.003:.007,.0008,1,'y'),M(x-.022,2.33+Math.cos(a)*.088,Math.sin(a)*.088,a,0,0))}k.add('black',rbox(.002,.07,.006,.001,1,'y'),M(x-.024,2.33+.02,.026,.92,0,0));k.add('black',rbox(.002,.09,.004,.001,1,'y'),M(x-.025,2.33+.04,0,0,0,0))
  for(const sz of[-1,1]){const p=new THREE.PlaneGeometry(.46,.96);const u=p.attributes.uv,q=p.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,q.getX(i)+.23,q.getY(i)+.48);k.add('marq',p,M(x-.002,1.42,sz*1.04,0,-PI/2,0));k.add('walnutD',mould([[0,0],[-.035,0],[-.035,.11],[-.008,.14],[0,.15]],1.1),M(x,0,sz*1.06,0,-PI/2,0))}
  return k
}
export function doorKit(){ // the sliding leaf, at the +x end of a car
  const k=new Kit(),x=LEN/2-.004
  const d=rrect(.80,2.02,.17,.012,0,1.01);d.holes.push(rrect(.56,1.02,.12,.04,0,1.36,THREE.Path));k.add('walnut',swap(extrude(d,.035,.004)),M(x+.045,0,0,0,-PI/2,0));const g=rrect(.585,1.045,.13,.05,0,1.36);g.holes.push(rrect(.55,1.01,.115,.035,0,1.36,THREE.Path));k.add('brass',extrude(g,.012,.003,16),M(x-.002,0,0,0,-PI/2,0))
  k.add('etched',(()=>{const g=new THREE.PlaneGeometry(.57,1.03);const u=g.attributes.uv,q=g.attributes.position;for(let i=0;i<u.count;i++)u.setXY(i,q.getX(i),q.getY(i));return g})(),M(x+.02,1.36,0,0,-PI/2,0));k.add('walnutD',rbox(.012,.5,.52,.005,2,'y'),M(x,.46,0));k.add('brass',rbox(.006,.22,.8,.002,1),M(x-.002,.14,0));
  k.add('brass',rbox(.012,.2,.045,.006,2),M(x-.008,1.0,-.335));k.add('brass',tube([[x-.01,1.02,-.335],[x-.06,1.02,-.335],[x-.066,1.015,-.31],[x-.062,1.01,-.22]],.0085,20,10))
  return k
}
export function buildDining(mats,parent){
  const g=new THREE.Group();parent.add(g);const tk=tableKits(),bays=[...Array(NB)].map((_,i)=>(i+.5-NB/2)*BAY)
  const seats=[],tabs=[[],[],[]],walls=[];let n=0
  bays.forEach((x,i)=>{for(const s of[1,-1]){const side=s>0?M():M(0,0,0,0,PI,0);const bx=s>0?x:-x;walls.push(side.clone().multiply(M(bx,0,0)));const v=[0,2,1,0,1,2][(i*2+(s>0?0:3))%6];tabs[v].push(side.clone().multiply(M(bx,0,1.12)));for(const c of[1,-1])seats.push(side.clone().multiply(M(bx-c*.735,0,1.1,0,c>0?0:PI,0)))}})
  tk.forEach((k,i)=>tabs[i].length&&k.instances(mats,g,tabs[i]));chairKit().instances(mats,g,seats);wallKit().instances(mats,g,walls.filter((_,i)=>i!==OPENBAY*2));wallKit(true).instances(mats,g,[walls[OPENBAY*2]])
  const pairs=bays.filter((_,i)=>i%2==0).map(x=>M(x+BAY/2,0,0));ceilingKit().instances(mats,g,pairs);floorKit().instances(mats,g,pairs);endKit().instances(mats,g,[M(),M(0,0,0,0,PI,0)]);doorKit().mesh(mats,g)
  return g
}
