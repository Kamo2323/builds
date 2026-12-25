// Locomotive, tender and coaches. Local x points forward. y is measured from the rail for the engine, from the carpet for coaches.
import * as THREE from 'three'
import {Kit,V,M,PI,TAU,mix,clamp,smooth,rng,rbox,lathe,tube,cyl,torus,ball,shape,rrect,extrude,mould,param} from './kit.js'
import {BAY,NB} from './uber.js'
import {WIN} from './dining.js'
import {FLOORY} from './world.js'
export const CARS=6,CAR0=21.4,PITCH=19.9,HALF=9.5,carB=i=>CAR0+HALF+i*PITCH,TRAINLEN=CAR0+CARS*PITCH-.9
const ax=(g,m)=>{const q=g.clone();q.applyMatrix4(new THREE.Matrix4().makeRotationZ(-PI/2));return q} // lathe axis y -> +x
function lettering(){
  const c=document.createElement('canvas');c.width=4096;c.height=256;const g=c.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,4096,256);g.fillStyle='#fff';g.textAlign='center';g.textBaseline='middle';g.font='600 150px Didot, "Bodoni 72", "Times New Roman", serif';g.letterSpacing='74px';g.fillText('NUIT  BLANCHE  EXPRESS',2048+37,132);const t=new THREE.CanvasTexture(c);t.anisotropy=16;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;return t
}
export function trainMats(W,cube){
  const {X,metal}=W,frost=(k)=>`vec3 wq=(uWorld*vec4(vP,1.)).xyz;float fz=fbm2(vO.xy*5.+vO.z*4.),sn=smoothstep(.55,.95,N.y+(fz-.5)*.9)*${k};float rime=smoothstep(.50,.85,fz)*.16;col=mix(col,vec3(.75,.82,.93),max(sn,rime*${k}));rough=mix(rough,.7,max(sn,rime));`
  const txt={tT:{value:lettering()}}
  return{
    enamel:X({col:[.014,.0155,.02],r:.22,f0:.085,hook:frost('.45')+`rough+=.16*fbm2(vO.xz*3.+vO.y);`}),soot:X({col:[.014,.0135,.0135],r:.55,hook:frost('.8')}),
    ebrass:X({tex:metal,col:[1.,.63,.24],r:.26,m:1}),copper:X({tex:metal,col:[.85,.36,.17],r:.3,m:1}),steel:X({tex:metal,col:[.62,.63,.66],r:.27,m:1}),iron:X({col:[.02,.02,.022],r:.5,hook:frost('1.')}),
    crimson:X({col:[.20,.008,.010],r:.24,f0:.05,hook:frost('.5')}),white:X({col:[.7,.7,.66],r:.4}),coal:X({col:[.012,.012,.013],r:.35,f0:.06,hook:capped(W,'.5','.9','1.')}),
    lens:X({double:true,col:[.1,.1,.1],em:[170,132,84],layer:1}),lensS:X({double:true,col:[.1,.1,.1],em:[26,17,8],layer:1}),fire:X({em:[14,3.6,.5],layer:1,hook:`em*=.6+.8*fbm2(vO.zy*8.+uTime*3.);`}),
    cabin:X({double:true,em:[1.6,.62,.18],col:[.1,.06,.03],layer:1}),
    lacquer:X({col:[.0065,.016,.052],r:.15,f0:.055,hook:`float lo=smoothstep(.55,-.35,vO.y);${frost('.5')}col=mix(col,vec3(.62,.70,.82),lo*smoothstep(.42,.62,fbm2(vO.xy*vec2(1.6,6.)+3.))*.75);rough=mix(rough,.6,lo*.8);`}),
    letters:X({col:[.0065,.016,.052],r:.15,f0:.055,uniforms:{},hook:`float tx=texture(tT,vec2(vUv.x/12.+.5,vUv.y/.75+.5)).r;col=mix(col,vec3(.95,.62,.24),tx);mt=tx*.35;rough=mix(rough,.42,tx);em+=vec3(1.,.6,.22)*tx*.035;`,pre:''}),
    egold:X({col:[1.,.66,.25],m:1,r:.28}),roof:X({col:[.16,.18,.21],r:.6,hook:W.capSnow('.12','.42','.35')}),rubber:X({col:[.01,.01,.011],r:.8,hook:frost('.6')}),
    fake:X({col:[.01,.01,.012],r:.06,f0:.05,layer:1,hook:`vec3 vd=-V;mat3 iM=mat3(1.);vec3 lp=vO;vec3 ld=normalize(transpose(mat3(vM))*vd);vec3 lo=vec3(-8.6,0.,-1.6),hi=vec3(8.6,2.68,1.6);vec3 tt=max((hi-lp)/ld,(lo-lp)/ld);float kk=min(tt.x,min(tt.y,tt.z));vec3 hp=lp+ld*max(kk,0.);vec3 q0=hp-vec3(0.,1.35,0.);em=winT(min(textureLod(tCube,q0,0.).rgb,vec3(14.))*3.1*uLampI,uS-toTrack((uWorld*vec4(vP,1.)).xyz).x);float ed=min(${(WIN.w/2).toFixed(3)}-abs(mod(vO.x+${(BAY*4).toFixed(3)},BAY)-BAY*.5),${(WIN.h/2).toFixed(3)}-abs(vO.y-${WIN.y}));float fr=smoothstep(.12,-.02,ed-.12*fbm2(vO.xy*9.));em*=1.-.6*fr;col=mix(col,vec3(.5,.6,.7),fr*.6);rough=mix(rough,.6,fr);`,uniforms:{}}),
    ldrape:X({col:[.008,.07,.045],r:.9,double:true,layer:1,hook:`em+=vec3(1.,.5,.2)*col*.9*uLampI*(.25+.75*vUv.y)*carT(uS-toTrack((uWorld*vec4(vP,1.)).xyz).x);`}),lshade:X({em:[7.5,3.9,1.5],layer:1,double:true,hook:`em*=uLampI*carT(uS-toTrack((uWorld*vec4(vP,1.)).xyz).x);`}),ldark:X({col:[.02,.012,.008],em:[.02,.008,.003],r:.6,layer:1}),lcloth:X({col:[.8,.74,.62],em:[.5,.28,.12],r:.8,layer:1}),
    _u:{txt,cube}
  }
}
const capped=(W,a,b,c)=>W.capSnow(a,b,c)
export function finishMats(T,W){ // attach the extra samplers and the model matrix varying used by the coach windows
  const f=T.fake;f.uniforms.tCube={value:T._u.cube};f.vertexShader=f.vertexShader.replace('uniform float uFlag,uTime;','uniform float uFlag,uTime;out mat3 vM;').replace('vec4 w=modelMatrix*p;','vec4 w=modelMatrix*p;vM=mat3(modelMatrix);\n#ifdef USE_INSTANCING\nvM=mat3(modelMatrix)*mat3(instanceMatrix);\n#endif\n');f.fragmentShader=f.fragmentShader.replace('uniform vec2 uTile;','uniform vec2 uTile;in mat3 vM;uniform samplerCube tCube;')
  const l=T.letters;l.uniforms.tT=T._u.txt.tT;l.fragmentShader=l.fragmentShader.replace('uniform vec2 uTile;','uniform vec2 uTile;uniform sampler2D tT;');delete T._u
}
function driver(R,spokes,bal){const k=new Kit();k.add('crimson',lathe([[R-.13,-.05],[R-.1,-.065],[R-.06,-.065],[R-.055,.05],[R-.1,.055],[R-.13,.045],[R-.13,-.05]],64),M(0,0,0,PI/2,0,0));k.add('steel',lathe([[R-.058,-.075],[R+.028,-.075],[R+.03,-.062],[R+.004,-.045],[R,.068],[R-.058,.07],[R-.058,-.075]],72),M(0,0,0,PI/2,0,0));
  k.add('crimson',lathe([[0,-.10],[.15,-.10],[.165,-.08],[.165,.07],[0,.08]],32),M(0,0,0,PI/2,0,0));k.add('steel',lathe([[0,.14],[.07,.14],[.075,.12],[.075,0]],24),M(0,0,0,PI/2,0,0))
  for(let i=0;i<spokes;i++){const a=i/spokes*TAU;k.add('crimson',rbox(R-.22,.062,.05,.018,2),M(Math.cos(a)*(R+.02)*.5,Math.sin(a)*(R+.02)*.5,0,0,0,a))}
  if(bal){const s=new THREE.Shape();s.absarc(0,0,R-.1,PI*.68,PI*1.32,false);s.closePath();k.add('crimson',extrude(s,.07,.012,24),M(0,0,-.035));k.add('crimson',rbox(.42,.22,.09,.05,3),M(.2,0,.02));k.add('steel',cyl(.055,.2,20),M(.33,0,.1,PI/2,0,0))}return k}
export class Loco{
  constructor(mats,parent){
    const g=this.g=new THREE.Group();parent.add(g);const k=new Kit(),Y=2.82,R=.90,A=(g0,x,y=Y,z=0)=>[ax(g0),M(x,y,z)],add=(m,g0,x,y,z)=>k.add(m,...A(g0,x,y,z))
    const seg=80
    // boiler barrel, smokebox, firebox. Lathe y becomes +x.
    add('enamel',lathe([[0,-.0],[R+.02,0],[R+.02,1.62],[R+.035,1.63],[R+.035,1.70],[R+.0,1.71]],seg),-2.9+.0)
    add('enamel',lathe([[R-.02,0],[R,0],[R,6.9],[R-.02,6.9]],seg),-9.75)
    for(const x of[-2.95,-4.35,-5.75,-7.15,-8.55,-9.7])add('ebrass',lathe([[R+.003,-.045],[R+.017,-.042],[R+.017,.042],[R+.003,.045]],seg),x)
    // smokebox door
    const D=-1.2;add('enamel',lathe([[R+.03,0],[R+.03,.03],[R-.05,.055],[R-.09,.058],[R-.1,.05],[0,.05]],seg),D);add('soot',lathe([[R-.15,.05],[R-.155,.09],[R-.24,.13],[.5,.2],[.25,.235],[0,.245]],seg),D);add('steel',torus2(R-.15,.018),D+.085)
    for(let i=0;i<20;i++){const a=i/20*TAU;k.add('steel',ball(.02,8,6),M(D+.055,Y+Math.cos(a)*(R-.035),Math.sin(a)*(R-.035)))}
    for(let i=0;i<16;i++){const a=(i+.5)/16*TAU;k.add('enamel',rbox(.05,.10,.06,.014,2),M(D+.09,Y+Math.cos(a)*(R-.16),Math.sin(a)*(R-.16),a,0,0))}
    k.add('steel',cyl(.05,.12,20),M(D+.3,Y,0,0,0,PI/2));{const w=torus(.155,.014,10,48);k.add('ebrass',w,M(D+.35,Y,0,0,PI/2,0));for(let i=0;i<5;i++)k.add('steel',cyl(.010,.15,8),M(D+.35,Y+Math.cos(i*TAU/5)*.078,Math.sin(i*TAU/5)*.078,i*TAU/5,0,0))}for(const y of[.28,-.28]){k.add('soot',rbox(.03,.07,1.2,.012,2),M(D+.19,Y+y,-.22))}k.add('steel',cyl(.03,.8,12),M(D+.17,Y,-.83))
    k.add('ebrass',rbox(.02,.15,.62,.006,2),M(D+.24,Y+.47,0));k.add('crimson',rbox(.022,.125,.59,.005,2),M(D+.243,Y+.47,0))
    // chimney, domes, whistle
    k.add('enamel',lathe([[.44,0],[.36,.05],[.30,.12],[.275,.24],[.27,.62],[.275,.66]],56),M(-2.62,Y+R-.06,0));k.add('ebrass',lathe([[.275,.62],[.30,.65],[.335,.70],[.345,.735],[.33,.765],[.29,.77],[.235,.74],[.22,.5]],56),M(-2.62,Y+R-.06,0))
    k.add('ebrass',lathe([[.56,0],[.47,.05],[.42,.12],[.405,.3],[.385,.42],[.31,.53],[.2,.585],[0,.605]],56),M(-5.6,Y+R-.1,0));k.add('enamel',lathe([[.52,0],[.43,.06],[.39,.12],[.38,.3],[.35,.4],[.25,.48],[0,.52]],48),M(-7.55,Y+R-.1,0))
    for(const z of[-.15,.15]){k.add('ebrass',lathe([[.07,0],[.07,.12],[.05,.14],[.05,.26],[.075,.28],[.075,.33],[.02,.36],[0,.36]],24),M(-9.9,Y+R+.1,z))}k.add('ebrass',lathe([[.03,0],[.03,.1],[.055,.11],[.055,.28],[.03,.3],[.03,.33],[.012,.34],[0,.38]],20),M(-9.4,Y+R-.02,-.3))
    // Belpaire firebox
    {const s=new THREE.Shape(),w=.98,t=Y+R+.12,b=1.25,r=.3;s.moveTo(-w*.86,b);s.lineTo(w*.86,b);s.lineTo(w,2.2);s.lineTo(w,t-r);s.absarc(w-r,t-r,r,0,PI/2);s.lineTo(-w+r,t);s.absarc(-w+r,t-r,r,PI/2,PI);s.lineTo(-w,2.2);s.closePath();const f=extrude(s,2.2,.03,16);f.rotateY(-PI/2);k.add('enamel',f,M(-9.72,0,0));const f2=extrude(s,.06,.0,16);f2.rotateY(-PI/2);k.add('ebrass',f2,M(-9.70,0,0,0,0,0,[1,1.003,1.012]))}
    // cab
    {const z=1.36,s=shape([[-12.0,1.55],[-11.75,1.55],[-11.75,3.42],[-14.2,3.42],[-14.2,2.5],[-13.75,1.55]]);const h=new THREE.Path();h.moveTo(-12.95,2.45);h.lineTo(-12.1,2.45);h.lineTo(-12.1,3.15);h.lineTo(-12.95,3.15);h.closePath();s.holes.push(h);const h2=new THREE.Path();h2.moveTo(-13.95,2.6);h2.lineTo(-13.1,2.6);h2.lineTo(-13.1,3.15);h2.lineTo(-13.95,3.15);h2.closePath();s.holes.push(h2)
      for(const q of[-1,1]){k.add('enamel',extrude(s,.04,.006),M(0,0,q*z-.02));for(const[x0,x1,y0]of[[-12.95,-12.1,2.45],[-13.95,-13.1,2.6]]){const a=rrect(x1-x0+.07,3.15-y0+.07,.03,.03,(x0+x1)/2,(y0+3.15)/2);a.holes.push(rrect(x1-x0-.01,3.15-y0-.01,.02,.02,(x0+x1)/2,(y0+3.15)/2,THREE.Path));k.add('ebrass',extrude(a,.06,.006),M(0,0,q*z-.03))}
        const a=rrect(1.9,.62,.03,.03,-12.85,1.98);a.holes.push(rrect(1.87,.59,.02,.02,-12.85,1.98,THREE.Path));k.add('ebrass',extrude(a,.004),M(0,0,q*(z+.021)));k.add('ebrass',cyl(.022,1.4,12),M(-14.15,2.1,q*(z+.06)));k.add('ebrass',rbox(.62,.24,.015,.01,2),M(-12.85,1.98,q*(z+.026)))}
      k.add('enamel',param((u,v)=>{const a=mix(.0,PI,v);return[mix(-14.5,-11.6,u),3.40+.42*Math.sin(a),Math.cos(a)*1.46]},3,32,(u,v)=>[u*2.9,v*3.2]));k.add('roofi',param((u,v)=>{const a=mix(0,PI,v);return[mix(-14.5,-11.6,u),3.38+.42*Math.sin(a),Math.cos(a)*1.45]},3,32,null,true))
      k.add('enamel',rbox(.05,2.2,2.7,.01,1),M(-11.74,2.5,0,0,0,0));for(const q of[-1,1]){const a=torus(.19,.025,10,40);k.add('ebrass',a,M(-11.72,3.28,q*.82,0,PI/2,0));k.add('cabin',lathe([[0,0],[.18,0]],32),M(-11.725,3.28,q*.82,0,0,-PI/2))}
      k.add('cabin',rbox(.02,1.6,2.4,.005,1),M(-11.80,2.55,0));k.add('fire',rbox(.02,.34,.5,.05,2),M(-11.815,1.75,0));for(const[y,z0,r]of[[2.5,-.5,.1],[2.62,-.1,.13],[2.5,.35,.1],[2.85,.2,.08],[2.9,-.35,.08]]){k.add('ebrass',lathe([[0,0],[r,0],[r,.04],[r*.85,.045],[r*.82,.02],[0,.02]],28),M(-11.82,y,z0,0,0,PI/2));}for(let i=0;i<6;i++)k.add('copper',tube([[-11.84,1.9,-.9+i*.36],[-11.9,2.2,-.8+i*.33],[-11.84,2.5,-.7+i*.28]],.015,12,8));k.add('iron',rbox(2.7,.08,2.7,.02,1),M(-13.1,1.5,0))}
    // running board, splashers
    for(const q of[-1,1])for(let i=0;i<5;i++){const x=-(2.35+2.1*i);k.add('cabin',ball(.032,12,8),M(x,1.80,q*1.36));k.add('ebrass',lathe([[.012,.09],[.03,.08],[.055,.03],[.058,.0],[.05,.0],[.028,.06]],20),M(x,1.79,q*1.36));k.add('ebrass',rbox(.10,.035,.035,.01,2),M(x,1.955,q*1.39))}
    for(const q of[-1,1]){k.add('iron',rbox(10.9,.045,.62,.01,1),M(-6.4,1.92,q*1.13));k.add('crimson',rbox(10.9,.11,.02,.006,1),M(-6.4,1.87,q*1.435));k.add('ebrass',rbox(10.9,.012,.024,.004,1),M(-6.4,1.93,q*1.437));
      for(const x of[-5.4,-7.5,-9.6]){const s=new THREE.Shape();s.absarc(0,0,1.06,PI*.06,PI*.94,false);s.closePath();k.add('enamel',extrude(s,.04,.004,28),M(x,1.0,q*1.2-.02));k.add('ebrass',param((u,v)=>{const a=mix(PI*.06,PI*.94,u);return[x+Math.cos(a)*1.065,1.0+Math.sin(a)*1.065,q*(1.2+(v-.5)*.06)]},28,1),M())}
      // handrail and pipes along the boiler
      k.add('steel',tube([[-1.35,3.2,q*.98],[-6,3.2,q*1.0],[-9.7,3.2,q*1.0]],.018,20,10));for(const x of[-1.5,-3.4,-5.3,-7.2,-9.1])k.add('ebrass',ball(.034,10,8),M(x,3.2,q*.985));k.add('copper',tube([[-2.2,3.05,q*.95],[-4.2,2.98,q*.96],[-6.9,2.95,q*.96],[-9.7,2.6,q*1.0]],.022,24,10));k.add('copper',tube([[-5.5,3.4,q*.72],[-5.3,3.05,q*.94],[-4.9,2.4,q*.99],[-4.2,2.05,q*.99]],.028,24,10));k.add('enamel',tube([[-1.9,3.0,q*.8],[-2.2,2.5,q*1.02],[-2.5,1.9,q*1.12],[-2.7,1.4,q*1.12]],.12,20,16))
      k.add('enamel',cyl(.17,1.3,28),M(-6.3,2.12,q*1.16,0,0,PI/2));for(const x of[-.62,.62])k.add('ebrass',cyl(.176,.04,28),M(-6.3+x,2.12,q*1.16,0,0,PI/2));k.add('iron',rbox(.6,.4,.4,.04,2),M(-3.6,2.14,q*1.16));k.add('ebrass',cyl(.06,.3,16),M(-3.6,2.42,q*1.16))
      // smoke deflector
      {const s=shape([[-1.25,1.95],[-3.1,1.95],[-3.3,2.5],[-3.0,3.62],[-1.55,3.62],[-1.2,3.1]]);k.add('enamel',extrude(s,.025,.006),M(0,0,q*1.33));k.add('steel',tube([[-1.4,2.2,q*1.39],[-1.4,3.1,q*1.39]],.016,4,8));for(const x of[-1.7,-2.8])k.add('iron',tube([[x,3.2,q*1.33],[x,3.25,q*.85]],.015,3,6))}
      // cylinders and valve chest
      k.add('crimson',cyl(.36,1.15,48),M(-2.75,1.02,q*1.17,0,0,PI/2));k.add('steel',lathe([[0,.05],[.1,.05],[.14,.03],[.3,.02],[.345,0],[.36,-.02]],48),M(-2.17,1.02,q*1.17,0,0,-PI/2));for(const x of[-2.2,-3.3])k.add('ebrass',cyl(.372,.05,48),M(x,1.02,q*1.17,0,0,PI/2));k.add('crimson',cyl(.2,1.3,32),M(-2.75,1.52,q*1.14,0,0,PI/2));k.add('steel',cyl(.17,1.36,28),M(-2.75,1.52,q*1.14,0,0,PI/2))
      for(const y of[1.16,.88])k.add('steel',rbox(1.5,.05,.08,.01,1),M(-4.05,y,q*1.17));
      // frames, steps, sand pipes
      k.add('iron',rbox(12.6,.62,.05,.02,1),M(-7.6,1.28,q*.58));for(const y of[.45,.85,1.25])k.add('iron',rbox(.42,.04,.32,.01,1),M(-13.75,y,q*1.22));k.add('iron',rbox(.04,1.1,.3,.01,1),M(-13.95,.95,q*1.2))
    }
    // buffer beam
    k.add('crimson',rbox(.09,.46,2.55,.02,2),M(-.62,1.08,0));k.add('egold',extrude((()=>{const a=rrect(2.47,.38,.02);a.holes.push(rrect(2.44,.35,.015,.015,0,0,THREE.Path));return a})(),.003),M(-.574,1.08,0,0,PI/2,0))
    for(const q of[-1,1]){k.add('iron',lathe([[.13,0],[.125,.16],[.1,.2],[.1,.3]],28),M(-.58,1.06,q*.87,0,0,-PI/2));k.add('steel',lathe([[.07,.28],[.07,.42],[.08,.44],[.225,.45],[.23,.465],[.22,.485],[.12,.505],[0,.51]],40),M(-.58,1.06,q*.87,0,0,-PI/2));for(let i=0;i<4;i++)k.add('steel',ball(.018,8,6),M(-.57,1.06+(i<2?.13:-.13),q*.87+(i%2?.13:-.13)))
      // marker lamps
      k.add('ebrass',lathe([[.11,0],[.12,.02],[.12,.2],[.14,.22],[.14,.25],[.125,.26],[.11,.25]],28),M(-.72,1.50,q*.87,0,0,-PI/2));k.add('lensS',lathe([[0,0],[.108,0]],24),M(-.49,1.50,q*.87,0,0,-PI/2));k.add('ebrass',lathe([[.05,0],[.05,.04],[.07,.05],[.02,.1],[0,.1]],16),M(-.6,1.61,q*.87))}
    k.add('iron',tube([[-.55,1.02,0],[-.4,.98,0],[-.36,.82,0],[-.42,.66,0],[-.5,.72,0]],.035,16,10));for(const q of[-.42,.42])k.add('rubber',tube([[-.56,1.2,q],[-.42,1.2,q],[-.38,.95,q],[-.44,.6,q]],.035,14,10))
    // big headlamp on the smokebox top
    {const hx=-1.35,hy=3.98;k.add('ebrass',lathe([[0,-.22],[.12,-.21],[.2,-.14],[.235,-.02],[.24,.14],[.265,.15],[.27,.19],[.25,.205],[.225,.19],[.2,.06],[0,-.08]],56),M(hx,hy,0,0,0,-PI/2));k.add('lens',lathe([[0,.02],[.12,.014],[.222,0]],40),M(hx+.175,hy,0,0,0,-PI/2));k.add('iron',rbox(.3,.2,.16,.02,1),M(hx,hy-.28,0));k.add('ebrass',lathe([[.07,0],[.07,.05],[.1,.06],[.03,.12],[0,.13]],20),M(hx,hy+.22,0));for(let i=-1;i<=1;i++)k.add('ebrass',cyl(.006,.46,6),M(hx+.2,hy,i*.09,0,0,0))}
    // snow plough
    for(const q of[-1,1])k.add('iron',param((u,v)=>{const z=u*1.35,w=1-u;return[-.1-.75*u-.22*Math.sin(v*PI*.5)*(1-.2*u)+(v)*-.05,.12+v*.62,q*z]},16,10,(u,v)=>[u,v],q<0));k.add('steel',tube([[-.06,.1,0],[-.24,.45,0],[-.36,.76,0]],.02,10,8));
    // ash pan and pony truck detail
    k.add('iron',rbox(2.0,.5,1.0,.04,1),M(-10.9,1.0,0));k.add('fire',rbox(1.7,.03,.7,.01,1),M(-10.9,.735,0))
    const roofi=k.parts.get('roofi');k.parts.delete('roofi');k.parts.set('iron',[...k.parts.get('iron'),...roofi]);k.mesh(mats,g);this.tri=k.tris()
    // tender
    {const t=new Kit(),c=-18.15,L=5.9;t.add('enamel',rbox(L,1.65,2.72,.08,3),M(c,2.28,0));t.add('enamel',rbox(L,.5,2.5,.06,2),M(c,3.2,0,0,0,0));for(const q of[-1,1]){const a=rrect(L-.3,1.3,.1,.1);a.holes.push(rrect(L-.34,1.26,.08,.08,0,0,THREE.Path));t.add('ebrass',extrude(a,.005),M(c,2.28,q*1.362-.0025));t.add('crimson',rbox(L+.1,.12,.03,.01,1),M(c,1.42,q*1.35))}
      t.add('coal',param((u,v)=>{const x=mix(-L/2+.3,L/2-.1,u),z=mix(-1.1,1.1,v),r=Math.sin(u*37+v*91)*Math.cos(u*71-v*53);return[c+x,3.3+.42*Math.pow(Math.sin(u*PI),.5)*Math.sin(v*PI)+.07*r,z]},60,36,null,true));t.add('iron',rbox(L+.4,.2,2.4,.02,1),M(c,1.32,0));for(const x of[-2.0,0,2.0])for(const q of[-1,1]){t.add('iron',rbox(.5,.42,.16,.03,2),M(c+x,.78,q*1.08));t.add('iron',rbox(1.1,.08,.1,.02,1),M(c+x,1.08,q*1.08))}t.mesh(mats,g)}
    // wheels
    this.W=[];const wheel=(kit,list,r)=>{const o={list,r,m:[]};for(const[mat,geo]of kit.merged()){const I=new THREE.InstancedMesh(geo,mats[mat],list.length);I.frustumCulled=false;I.layers.set(3);g.add(I);o.m.push(I)}this.W.push(o)}
    const pr=(xs,r,z)=>xs.flatMap(x=>[[x,r,z,0],[x,r,-z,PI/2]]);wheel(driver(.97,18,true),pr([-5.4,-7.5,-9.6],.97,.80),.97);wheel(driver(.49,10,false),pr([-1.75,-3.75,-11.9,-16.15,-18.15,-20.15],.49,.80),.49)
    // rods
    this.rods=[];for(const q of[-1,1]){const c=new Kit();c.add('steel',rbox(4.2,.12,.05,.02,2),M(-2.1,0,0));for(const x of[0,-2.1,-4.2])c.add('steel',cyl(.12,.07,24),M(x,0,0,PI/2,0,0));const G=new THREE.Group();c.mesh(mats,G);g.add(G);const m=new Kit();m.add('steel',rbox(2.75,.14,.055,.02,2),M(1.375,0,0));for(const x of[0,2.75])m.add('steel',cyl(.13,.08,24),M(x,0,0,PI/2,0,0));const H=new THREE.Group();m.mesh(mats,H);g.add(H);const p=new Kit();p.add('steel',rbox(.36,.24,.12,.03,2),M(0,0,0));p.add('steel',cyl(.035,1.4,16),M(.75,0,0,0,0,PI/2));const K=new THREE.Group();p.mesh(mats,K);g.add(K);this.rods.push([q,G,H,K])}
  }
  spin(dist){const m=new THREE.Matrix4();for(const o of this.W){o.list.forEach((w,i)=>{const s=Math.sign(w[2]);m.copy(M(w[0],w[1],w[2],0,s<0?PI:0,0)).multiply(new THREE.Matrix4().makeRotationZ((s<0?1:-1)*(dist/o.r)+w[3]*(s<0?-1:1)));o.m.forEach(I=>{I.setMatrixAt(i,m);I.instanceMatrix.needsUpdate=true})})}
    for(const[q,G,H,K]of this.rods){const a=-(dist/.97)+(q<0?PI/2:0),r=.33,px=Math.cos(a)*r,py=Math.sin(a)*r;G.position.set(-5.4+px,.97+py,q*.99);const dy=1.02-(.97+py),L=2.75,dx=Math.sqrt(L*L-dy*dy);H.position.set(-7.5+px,.97+py,q*1.08);H.rotation.z=Math.atan2(dy,dx);K.position.set(-7.5+px+dx,1.02,q*1.17)}}
}
const torus2=(R,r)=>{const g=torus(R,r,10,80);g.rotateX(PI/2);return g}
export function coachKit(real){ // outside of a coach, in carpet coordinates
  const k=new Kit(),Z=1.70,y0=-.12,y1=2.2,L=HALF*2
  for(const q of[-1,1]){const T=q>0?M():M(0,0,0,0,PI,0);const s=shape([[-HALF,y0],[HALF,y0],[HALF,y1],[-HALF,y1]]);for(let b=0;b<NB;b++)s.holes.push(rrect(WIN.w+.02,WIN.h+.02,WIN.rt,WIN.rb,(b+.5-NB/2)*BAY,WIN.y,THREE.Path));k.add('lacquer',extrude(s,.02,0,14),M(0,0,Z-.02).premultiply(T))
    for(let b=0;b<NB;b++){const x=(b+.5-NB/2)*BAY,a=rrect(WIN.w+.12,WIN.h+.12,WIN.rt+.04,WIN.rb+.04,x,WIN.y);a.holes.push(rrect(WIN.w-.02,WIN.h-.02,WIN.rt-.01,WIN.rb-.01,x,WIN.y,THREE.Path));k.add('ebrass',extrude(a,.028,.008,14),M(0,0,Z-.01).premultiply(T));k.add('ebrass',rbox(WIN.w,.022,.02,.005,1),T.clone().multiply(M(x,1.70,Z-.03)))
      const p=rrect(1.9,.62,.06,.06,x,.36);p.holes.push(rrect(1.872,.592,.05,.05,x,.36,THREE.Path));k.add('egold',extrude(p,.004),M(0,0,Z).premultiply(T));const p2=rrect(1.82,.54,.04,.04,x,.36);p2.holes.push(rrect(1.81,.53,.036,.036,x,.36,THREE.Path));k.add('egold',extrude(p2,.003),M(0,0,Z).premultiply(T))}
    k.add('egold',rbox(L,.016,.02,.005,1),T.clone().multiply(M(0,.76,Z+.004)));k.add('egold',rbox(L,.010,.014,.004,1),T.clone().multiply(M(0,2.03,Z+.002)));k.add('lacquer',rbox(L,.05,.05,.02,2),T.clone().multiply(M(0,2.2,Z+.01)));k.add('egold',rbox(L,.012,.05,.005,1),T.clone().multiply(M(0,2.17,Z+.015)));k.add('iron',rbox(L,.08,.06,.02,1),T.clone().multiply(M(0,-.14,Z-.01)))
    const g=new THREE.PlaneGeometry(12,.145),u=g.attributes.uv;for(let i=0;i<u.count;i++)u.setXY(i,g.attributes.position.getX(i),g.attributes.position.getY(i)*(.75/.75));k.add('letters',g,T.clone().multiply(M(0,2.098,Z+.0025)))
    for(const x of[-9.08,9.08]){const a=rrect(.70,2.14,.12,.03,x,.98);a.holes.push(rrect(.676,2.116,.11,.02,x,.98,THREE.Path));k.add('egold',extrude(a,.006),M(0,0,Z).premultiply(T));const w=rrect(.4,.86,.14,.05,x,1.5);k.add('cabin',extrude(w,.004,0,12),M(0,0,Z+.001).premultiply(T));const f=rrect(.46,.92,.16,.07,x,1.5);f.holes.push(rrect(.39,.85,.135,.045,x,1.5,THREE.Path));k.add('ebrass',extrude(f,.016,.005,12),M(0,0,Z).premultiply(T));k.add('ebrass',tube([[x-.42,.75,Z+.0],[x-.42,.78,Z+.07],[x-.42,1.6,Z+.07],[x-.42,1.63,Z]],.013,16,8),T);for(const y of[-.42,-.72])k.add('iron',rbox(.7,.035,.24,.01,1),T.clone().multiply(M(x,y,Z-.02)));k.add('iron',rbox(.03,.66,.2,.01,1),T.clone().multiply(M(x-.34,-.45,Z-.04)))}
    // trusses and boxes below the floor
    k.add('iron',rbox(L-1,.2,.1,.02,1),T.clone().multiply(M(0,-.3,1.2)));k.add('iron',tube([[-5,-.35,1.2],[-2,-.75,1.2],[2,-.75,1.2],[5,-.35,1.2]],.03,12,8),T);for(const x of[-1.6,1.4])k.add('iron',rbox(1.6,.46,.7,.04,2),T.clone().multiply(M(x,-.5,1.0)))
    k.add('iron',rbox(L-.6,.06,.09,.02,1),T.clone().multiply(M(0,2.32,1.66)))}
  // roof with snow
  const R=1.71,A=.66;k.add('roof',param((u,v)=>{const a=v*PI,x=mix(-HALF-.05,HALF+.05,u);return[x,y1+A*Math.pow(Math.sin(a),.86)+(Math.sin(a)>.25?.035*Math.sin(x*1.9+a*3)*Math.sin(a):0),Math.cos(a)*R]},50,36,(u,v)=>[u*L,v*4]));for(let i=0;i<6;i++)k.add('roof',lathe([[.16,0],[.15,.14],[.2,.16],[.19,.22],[.05,.28],[0,.28]],20),M(-7.5+i*3,y1+A-.02,i%2?.35:-.35))
  // ends and gangway
  for(const q of[-1,1]){const s=new THREE.Shape();s.moveTo(-1.69,y0);s.lineTo(1.69,y0);s.lineTo(1.69,y1);for(let i=0;i<=24;i++){const a=i/24*PI;s.lineTo(Math.cos(a)*1.69,y1+A*Math.pow(Math.sin(a),.86))}s.closePath();s.holes.push(rrect(1.34,2.36,.2,.02,0,1.16,THREE.Path));const g=extrude(s,.04);g.rotateY(PI/2);k.add('lacquer',g,M(q*HALF-(q>0?.04:0),0,0));for(let i=0;i<5;i++){const f=rrect(1.62-(i%2)*.1,2.62-(i%2)*.1,.25,.05,0,1.16);f.holes.push(rrect(1.34,2.36,.2,.03,0,1.16,THREE.Path));const h=extrude(f,.09,.01,8);h.rotateY(PI/2);k.add('rubber',h,M(q*(HALF+.04+i*.085)-(q<0?.09:0),0,0))}
    // bogie
    const bx=q*6.6;for(const z of[-1,1]){k.add('iron',rbox(3.2,.2,.14,.04,2),M(bx,-.66,z*1.06));for(const w of[-1.15,1.15]){k.add('iron',rbox(.36,.4,.2,.05,2),M(bx+w,-.80,z*1.08));k.add('steel',lathe([[.36,-.06],[.48,-.07],[.5,-.05],[.46,.06],[.2,.05],[.1,.1],[0,.1]],40),M(bx+w,-FLOORY+.46,z*.78,z>0?PI/2:-PI/2,0,0))}for(let i=0;i<3;i++)k.add('iron',torus(.11,.025,8,20),M(bx,-.5-i*.07,z*1.06,PI/2,0,0))}k.add('iron',rbox(.5,.3,2.1,.05,2),M(bx,-.58,0))}
  return k
}
export function liteKit(){ // cheap interior seen only from outside
  const k=new Kit(),z=1.56;for(let b=0;b<NB;b++)for(const q of[-1,1]){const x=(b+.5-NB/2)*BAY,T=q>0?M(x,0,0):M(x,0,0,0,PI,0)
    for(const s of[-1,1])k.add('ldrape',param((u,v)=>{const w=v<.6?mix(.33,.08,Math.pow(smooth(0,.6,v),1.25)):mix(.08,.15,smooth(.6,1,v));return[s*(.82-w*u),mix(2.05,.82,v),z-.02-.014*Math.cos(u*PI*8)]},16,10,(u,v)=>[u,.35+.5*u]),T);k.add('ldrape',param((u,v)=>{const sw=Math.abs(Math.sin(u*PI*5));return[mix(-.8,.8,u),2.05-v*(.14+.06*sw),z-.05]},50,2,(u,v)=>[u,.6]),T)
    k.add('lshade',lathe([[.122,1.10],[.07,1.24]],20),T.clone().multiply(M(0,0,1.36)));k.add('lcloth',rbox(.8,.03,.92,.01,1),T.clone().multiply(M(0,.735,1.12)));k.add('ldark',cyl(.012,.35,8),T.clone().multiply(M(0,.92,1.36)));for(const s of[-1,1])k.add('ldark',rbox(.08,.75,.6,.04,2),T.clone().multiply(M(s*.98,.8,1.1)));
    const g=new THREE.ShapeGeometry(rrect(WIN.w,WIN.h,WIN.rt,WIN.rb,0,WIN.y),10);k.add('fake',g,T.clone().multiply(M(0,0,1.50)))}
  return k
}
