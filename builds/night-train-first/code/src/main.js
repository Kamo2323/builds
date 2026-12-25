import * as THREE from 'three'
import {Pipe} from './pipe.js'
import {U,GLASSU} from './uber.js'
import * as Din from './dining.js'
import * as Gre from './greenhouse.js'
import * as Oce from './ocean.js'
import * as Lib from './library.js'
import * as Obs from './observatory.js'
import * as Ves from './vestibule.js'
import {lampShadows,Moon,bakeGI,EnvCube} from './light.js'
import {Terrain,worldMats,forest,viaduct,rails,EXTU,onTrack,carM,FLOORY} from './world.js'
import {Sky,SKYGLSL,AIR,noise3,Volume,snowfall} from './air.js'
import {Loco,coachKit,liteKit,trainMats,finishMats,CARS,carB,TRAINLEN} from './train.js'
import {film,END,SPEED,L,DOOR} from './film.js'
const Q=new URLSearchParams(location.search),W=+(Q.get('w')||1280),H=+(Q.get('h')||720),ONLY=(Q.get('only')||'01234').split('').map(Number),EXT=Q.get('ext')!=='0'
const R=new THREE.WebGLRenderer({antialias:false,powerPreference:'high-performance',preserveDrawingBuffer:true});R.setPixelRatio(1);R.setSize(W,H);document.body.append(R.domElement);R.outputColorSpace=THREE.LinearSRGBColorSpace
for(const e of['EXT_color_buffer_float','EXT_float_blend','OES_texture_float_linear'])if(!R.getContext().getExtension(e))console.warn('missing',e)
const T0=performance.now(),log=(...a)=>console.log(((performance.now()-T0)/1000).toFixed(1)+'s',...a),V3=(...a)=>new THREE.Vector3(...a),C=(...a)=>new THREE.Color(...a)
const SMALL=['brass','brassD','gold','silver','braid','china','cobalt','rose','cream','leaf','black','paper','tea','cake','berry','bread','napkin','bottle','label','bulb']
const scene=new THREE.Scene(),MW0=AIR.uMoonW.value.clone(),MW1=V3(.93,.30,-.27).normalize()
const moonIn=new Moon(R,2048),moonOut=new Moon(R,4096)
// Everything that changes when the camera crosses into another carriage.
const Z=[
 {car:1,moonW:MW0,moonC:C(.36,.55,1).multiplyScalar(1.5),lo:V3(-8.65,0,-1.62),hi:V3(8.65,2.66,1.62),world:1,ao:.45,sm:[V3(0,1.3,0),14,60,.0012],dc:C(1.,.60,.30).multiplyScalar(1.0),pl:[.8,1.4],aur:1.25},
 {car:2,moonW:MW0,moonC:C(.40,.62,1).multiplyScalar(1.7),lo:V3(-8.6,0,-1.6),hi:V3(8.6,2.9,1.6),world:1,ao:.40,sm:[V3(0,1.3,0),9.4,20,.0006],dc:C(.40,.62,.55).multiplyScalar(.8),hum:.015,smoke:.35,pl:[.40,1],aur:1.9,hb:[V3(-8.6,0,-1.6),V3(8.6,2.95,1.6)],lan:1},
 {car:3,moonL:V3(.30,.92,.26).normalize(),moonC:C(.30,.92,1.05).multiplyScalar(2.6),lo:V3(-8.6,0,-1.6),hi:V3(8.6,2.6,1.6),world:0,ao:.60,sm:[V3(0,2,0),17,30,.0010],dc:C(.10,.50,.66).multiplyScalar(1.1),sea:1},
 {car:4,moonL:V3(-.905,.405,.095).normalize(),moonC:C(.60,.76,1.).multiplyScalar(5.2),lo:V3(-8.6,0,-2.58),hi:V3(8.6,12,2.58),world:0,ao:.85,sm:[V3(0,5.6,0),11.2,24,.0009],dc:C(1.,.56,.26).multiplyScalar(1.2),hum:.0062,hb:[V3(-8.6,0,-2.6),V3(8.6,12,2.6)],lan:0},
 {car:5,moonW:MW1,moonC:C(.40,.58,1).multiplyScalar(1.8),lo:V3(-8.6,0,-1.6),hi:V3(8.6,3.0,1.6),world:1,ao:.45,sm:[V3(-.6,1.3,0),10.4,30,.0006],dc:C(.62,.52,.60).multiplyScalar(.8),pl:[.42,1.9],aur:2.1,aurO:[-2.2,3.3]}]
const local=(z,s)=>{const D=carM(s-carB(z.car),6.6,FLOORY);if(z.moonL)AIR.uMoonW.value.copy(z.moonL).transformDirection(D);else AIR.uMoonW.value.copy(z.moonW);U.uWorld.value.copy(D);U.uMoon.value.copy(AIR.uMoonW.value).transformDirection(D.clone().invert());U.uMoonC.value.copy(z.moonC);return D}
const MOD=[{materials:Din.materials,build:Din.buildDining},Gre,Oce,Lib,Obs];let dMats
// ---- build and bake each carriage alone
for(const i of ONLY){const z=Z[i],m=MOD[i].materials(R);if(!i){dMats=m;for(const k of SMALL)m[k].userData.small=true}if(i===3)for(const k of['book','page','flame','wick','wax','brass','sheet','fcover','fpage','open'])m[k].userData.small=true
  z.g=MOD[i].build(m,scene);z.g.userData.tick?.(27,20+[7.5,...DOOR][i]);scene.updateMatrixWorld(true);local(z,200);U.uBoxLo.value.copy(z.lo);U.uBoxHi.value.copy(z.hi)
  if(i===0){z.lamp=lampShadows(R,scene);moonIn.render(scene,...z.sm.slice(0,3),[0,3],z.sm[3]);z.gi=bakeGI(R,scene,2)}
  if(i===3){moonIn.render(scene,...z.sm.slice(0,3),[0,3],z.sm[3]);z.gi=bakeGI(R,scene,2,[10,9,4],[-8.6,0,-2.55],[17.2,11.7,5.1])}
  z.g.visible=false;let tri=0;z.g.traverse(o=>{if(o.isMesh)tri+=(o.geometry.index?.count||0)/3*(o.count||1)});log(['dining','greenhouse','sea','library','observatory'][i],(tri/1e6).toFixed(2)+'M triangles',z.g.userData.books||'')}
const env=new EnvCube(R,512),pipe=new Pipe(R,W,H),world=new THREE.Group();world.matrixAutoUpdate=false;scene.add(world)
// one wide capture of the lit dining car feeds the windows of the other coaches
const cubeIn=new THREE.WebGLCubeRenderTarget(1024,{type:THREE.HalfFloatType,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter});if(Z[0].g){Z[0].g.visible=true;local(Z[0],200);const c=new THREE.CubeCamera(.05,60,cubeIn);c.position.set(0,1.35,0);for(const q of c.children){q.layers.set(0);q.layers.enable(1)}U.uMode.value=2;R.autoClear=true;R.setClearColor(C(.015,.03,.07),1);c.updateMatrixWorld(true);c.update(R,scene);R.autoClear=false;U.uMode.value=0}
const vm=Ves.materials(R),gang=[0,1,2,3].map(i=>Ves.build(vm,scene,i))
const ter=EXT?new Terrain(R):null,wm=EXT?worldMats(R,ter):null,shade=[];let sky,vol,snow,loco,coach,lite,skin
if(EXT){
  for(const m of[MW1,MW0]){const a=new THREE.WebGLRenderTarget(2048,2048,{type:THREE.HalfFloatType,depthBuffer:false});ter.shade=a;ter.shadeFar(m);shade.unshift(a.texture)}log('terrain')
  wm.bed=wm.X({col:[.8,.86,.95],r:.6,hook:`vec3 wq=(uWorld*vec4(vP,1.)).xyz;float n=fbm2(wq.xz*3.),n2=fbm2(wq.xz*14.);N=normalize(N+vec3(n-.5,0.,fbm2(wq.xz*3.+9.)-.5)*.5);float q=abs(vUv.y-3.2);float dk=smoothstep(.45,.75,n2)*smoothstep(1.5,.2,abs(q-.75));col=mix(col,vec3(.10,.09,.085),dk*.75);`})
  const tiles=(size,cx,cz,seg,n,mat)=>{for(let j=0;j<n;j++)for(let i=0;i<n;i++){const q=size/n,g=new THREE.PlaneGeometry(q,q,seg,seg);g.rotateX(-Math.PI/2);g.translate(cx-size/2+(i+.5)*q,0,cz-size/2+(j+.5)*q);g.boundingSphere=new THREE.Sphere(V3(cx-size/2+(i+.5)*q,100,cz-size/2+(j+.5)*q),q*.75+700*(size>2000?1:.12));const m=new THREE.Mesh(g,mat);m.layers.set(3);world.add(m)}}
  tiles(900,200,20,88,8,wm.near);tiles(9000,0,200,72,8,wm.far)
  log('forest',forest(ter,wm.pine,world));viaduct(wm,world);rails(wm,world)
  const tm=trainMats(wm,cubeIn.texture);finishMats(tm,wm);Object.assign(wm,tm)
  loco=new Loco(wm,world);loco.g.matrixAutoUpdate=false
  const I=[...Array(CARS)].map(()=>new THREE.Matrix4());coach=new THREE.Group();coachKit().instances(wm,coach,I);lite=new THREE.Group();liteKit().instances(wm,lite,I);skin=new THREE.Group();skin.matrixAutoUpdate=false;Obs.skinKit().mesh(wm,skin);world.add(coach,lite,skin)
  EXTU.uLen.value=TRAINLEN}
sky=new Sky(R);noise3(R,96);pipe.setSky(SKYGLSL);Object.assign(pipe.mComp.uniforms,AIR);pipe.mComp.uniforms.tSkyM=AIR.tSkyM
vol=new Volume(R,pipe);pipe.hooks.volume=(a,b)=>vol.run(a,b);snow=snowfall(scene);snow.u.tD.value=pipe.gb.depthTexture
const tmp=new THREE.Matrix4(),NUL=new THREE.Matrix4().makeScale(0,0,0),TURN=new THREE.Matrix4().makeRotationY(Math.PI),slide=o=>tmp.makeTranslation(0,0,.86*o)
let cur=-1;const AO=AIR.uAurO.value.toArray()
function enter(i){ // swap every per carriage setting
  if(cur===i)return;cur=i;const z=Z[i];Z.forEach((q,k)=>{if(q.g)q.g.visible=k===i});world.visible=!!z.world;snow.M.visible=!!z.world;if(z.lamp)U.tLamp.value=z.lamp
  if(z.gi){[U.tG0,U.tG1,U.tG2].forEach((u,k)=>u.value=z.gi.g[k]);U.uGmin.value.copy(z.gi.min);U.uGsz.value.copy(z.gi.size)}U.uBoxLo.value.copy(z.lo);U.uBoxHi.value.copy(z.hi)
  AIR.uHum.value=z.hum||0;AIR.uPl.value.set(...(z.pl||[1,1]));AIR.uAur.value=z.aur||1;AIR.uAurO.value.set(...(z.aurO||AO));if(z.hb){AIR.uHLo.value.copy(z.hb[0]);AIR.uHHi.value.copy(z.hb[1]);AIR.uHLan.value=z.lan}AIR.uSea.value=z.sea||0;AIR.uSmoke.value=z.world?(z.smoke??1):0;AIR.uMist.value=z.world?1:0;pipe.cu.uAO.value.x=z.ao;Ves.VU.uDC.value.copy(z.dc);if(shade.length)EXTU.tShade.value=shade[i===4?1:0]
}
// Places every vehicle for a given position of the engine front, then anchors the world to the carriage the camera is in.
export function place(s,t,i,door){
  enter(i);const z=Z[i];U.uTime.value=t;EXTU.uS.value=s;const D=local(z,s);world.matrix.copy(D).invert();world.matrixWorldNeedsUpdate=true
  if(EXT&&z.world){const a=onTrack(s-1.75),b=onTrack(s-18),d=a.clone().sub(b).normalize();loco.g.matrix.makeRotationY(Math.atan2(-d.z,d.x)).setPosition(a.addScaledVector(d,1.75));loco.spin(s)
    for(let k=0;k<CARS;k++){const m=carM(s-carB(k),6.6,FLOORY);for(const o of coach.children)o.setMatrixAt(k,i&&k===z.car?NUL:m);for(const o of lite.children)o.setMatrixAt(k,k===z.car?NUL:m)}for(const o of[...coach.children,...lite.children])o.instanceMatrix.needsUpdate=true
    skin.visible=i===4;if(i===4)skin.matrix.copy(carM(s-carB(5),6.6,FLOORY))}
  gang.forEach((g,k)=>{const on=!!door&&door[0]===k&&k>=i-1;for(const q of g.all)q.visible=on;if(!on)return;const inv=world.matrix,a=carM(s-carB(k+1),6.6,FLOORY).premultiply(inv).multiply(TURN),b=carM(s-carB(k+2),6.6,FLOORY).premultiply(inv);g.a.matrix.copy(a);g.b.matrix.copy(b);g.la.matrix.copy(a).multiply(slide(door[1]));g.lb.matrix.copy(b).multiply(slide(-door[2]));g.shell.matrix.copy(carM(s-carB(k+1)-9.95,1.2,FLOORY)).premultiply(inv)
    Ves.VU.uVL.value.set(0,2.16,0).applyMatrix4(g.shell.matrix);Ves.VU.uDL.value.set(i===k?-7.1:7.2,1.7,0)})
  scene.updateMatrixWorld(true);snow.u.uInv.value.copy(world.matrix)
}
const camW=new THREE.PerspectiveCamera(55,W/H,.15,9000);world.add(camW)
const UP=V3(0,1,0)
export function frame(o,n=16,fi=0){
  const s0=performance.now(),z=Z[o.z],sh=(o.shutter??.5)/(o.fps||30),tm=o.time??40,S=o.s??200;AIR.uSpeed.value=SPEED
  const W3=(q,u=.5)=>{const v=onTrack(S+q[0]+(u-.5)*sh*SPEED,q[1],q[2]);return v}
  const pose=u=>{const q=o.at?o.at(u):o,p=W3(q.p,u),t=W3(q.t,u);return[p,t,q.fov||58,q.roll||0]}
  place(S,tm,o.z,o.door);sky.render();const c0=pose(.5)[0].applyMatrix4(world.matrix),tick=t=>z.g?.userData.tick?.(t,o.T0??tm-3,c0);tick(tm);scene.updateMatrixWorld(true)
  pipe.fin.ex.value=o.ex??1.5;pipe.fin.fade.value.w=o.fade||0;vol.u.uIns.value=o.ins??(z.world?1:0)
  const m=o.shR>0&&z.world?moonOut:moonIn;if(m===moonOut){const b=o.z===4?Math.max(-o.shR*.45,-40):0;m.render(scene,o.z===0&&o.shR>16?W3([-35+(1-(o.shR-14)/71)*-15,0,1]).applyMatrix4(world.matrix):V3(b*-.6,1.3,0),o.shR,o.z===0?Math.max(60,o.shR*3):Math.max(60,o.shR*3),[0,3],.0007)}else m.render(scene,...z.sm.slice(0,3),[0,3],z.sm[3])
  env.render(scene,V3(Math.min(8.2,Math.max(-8.2,c0.x)),Math.min(z.hi.y-.3,Math.max(.4,c0.y)),Math.min(1.2,Math.max(-1.2,c0.z))))
  let last=-1;const TK=Math.min(n,6)
  pipe.render(scene,(u,i)=>{const dt=(u-.5)*sh;place(S+dt*SPEED,tm+dt,o.z,o.door);const k=Math.floor(i/n*TK);if(k!==last){last=k;tick(tm+((k+.5)/TK-.5)*sh)}
    const[P,T,fov,roll]=pose(u);camW.fov=fov;camW.near=o.near??.035;camW.position.copy(P);const m=new THREE.Matrix4().lookAt(P,T,UP);camW.quaternion.setFromRotationMatrix(m);if(roll)camW.rotateZ(roll);camW.updateMatrixWorld(true)
    const focus=o.focus||3,ap=o.ap??.006;U.uLens.value.set(focus,ap);snow.u.uFoc.value=focus;snow.u.uAp.value=ap;snow.u.uPix.value=2*Math.tan(fov*Math.PI/360)/H;snow.u.uCamW.value.copy(P);snow.u.uStep.value=sh/n;{const q=pose(Math.min(1,u+.05))[0],w=pose(Math.max(0,u-.05))[0];snow.u.uDrift.value.copy(q).sub(w).divideScalar(Math.max(1e-6,(Math.min(1,u+.05)-Math.max(0,u-.05))*sh))}return{cam:camW,focus,ap,late:o.z===2}},n,fi)
  {const g=R.getContext();g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array(4))}return Math.round(performance.now()-s0)
}
window.filmEnd=END;window.filmFrame=(t,n,fi)=>frame(film(t),n,fi)
// Test stills: {z, p, t} in the coordinates of that carriage.
window.shot=o=>{const c=Z[o.z||0].car;return frame({...o,z:o.z||0,p:L(c,...o.p),t:L(c,...o.t)},o.n||16,o.i||0)}
Object.assign(window,{U,AIR,EXTU,pipe,THREE,frame,place,Z,R});window.ready=true;log('ready',JSON.stringify(R.info.memory))
