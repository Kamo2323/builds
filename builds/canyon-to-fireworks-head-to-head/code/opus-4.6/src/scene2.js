// V2 Scene: low-altitude film, canyon to fireworks
import * as THREE from 'three';
import { createJet } from './jet.js';

const TOTAL = 1200, FPS = 60, W = 1920, H = 1080;
const SEC = (s) => Math.round(s * FPS);

// Section boundaries
const CANYON = 0, SEA = 240, STORM = 480, COAST = 720, FIREWORKS = 960;

// ===================== NOISE =====================
const P = new Uint8Array(512);
{ const p = Array.from({length:256},(_,i)=>i); let s=42;
  for(let i=255;i>0;i--){s=(s*16807+7)%2147483647;const j=s%(i+1);[p[i],p[j]]=[p[j],p[i]];}
  for(let i=0;i<512;i++) P[i]=p[i&255]; }
function fade(t){return t*t*t*(t*(t*6-15)+10);}
function lerp(t,a,b){return a+t*(b-a);}
function grad(h,x,y,z){const u=h<8?x:y,v=h<4?y:(h===12||h===14?x:z);return((h&1)?-u:u)+((h&2)?-v:v);}
function noise3(x,y,z){
  const X=Math.floor(x)&255,Y=Math.floor(y)&255,Z=Math.floor(z)&255;
  x-=Math.floor(x);y-=Math.floor(y);z-=Math.floor(z);
  const u=fade(x),v=fade(y),w=fade(z);
  const A=P[X]+Y,AA=P[A]+Z,AB=P[A+1]+Z,B=P[X+1]+Y,BA=P[B]+Z,BB=P[B+1]+Z;
  return lerp(w,lerp(v,lerp(u,grad(P[AA],x,y,z),grad(P[BA],x-1,y,z)),lerp(u,grad(P[AB],x,y-1,z),grad(P[BB],x-1,y-1,z))),
    lerp(v,lerp(u,grad(P[AA+1],x,y,z-1),grad(P[BA+1],x-1,y,z-1)),lerp(u,grad(P[AB+1],x,y-1,z-1),grad(P[BB+1],x-1,y-1,z-1))));
}
function fbm(x,y,z,oct=5){let v=0,a=1,f=1,s=0;for(let i=0;i<oct;i++){v+=a*noise3(x*f,y*f,z*f);s+=a;a*=0.5;f*=2;}return v/s;}

// ===================== MATERIALS =====================
function jetMaterials(){
  return {
    body: new THREE.MeshStandardMaterial({color:0x7a7a7a,metalness:0.9,roughness:0.3}),
    dark: new THREE.MeshStandardMaterial({color:0x2a2a2a,metalness:0.95,roughness:0.2}),
  };
}

// ===================== TERRAIN =====================
function makeCanyon(){
  const g = new THREE.Group();
  const W2 = 300, L = 3000, SX = 150, SZ = 300;
  const geo = new THREE.PlaneGeometry(W2,L,SX,SZ);
  const pos = geo.attributes.position;
  const col = new Float32Array(pos.count*3);
  for(let i=0;i<pos.count;i++){
    const x=pos.getX(i), z=pos.getY(i);
    const hw = 18 + 6*noise3(z*0.004,0,0);
    const d = Math.abs(x);
    let h;
    if(d < hw*0.25) h = -3 + noise3(x*0.1,z*0.05,0)*0.5;
    else if(d < hw) h = -3 + ((d-hw*0.25)/(hw*0.75))*5 + noise3(x*0.05,z*0.05,1)*3;
    else {
      const wd = d - hw;
      const layers = Math.floor(wd*0.12)*8 + fbm(x*0.02,z*0.015,2,4)*10;
      h = 5 + wd*3 + layers + noise3(x*0.03,z*0.02,3)*20;
      h = Math.min(h,350);
    }
    pos.setZ(i,h);
    const isRiver = d < hw*0.25;
    const wallness = Math.min(1, Math.max(0,(d-hw)/50));
    const r = isRiver?0.12:(0.55+wallness*0.15+noise3(x*0.03,z*0.03,5)*0.1);
    const gg = isRiver?0.2:(0.25+wallness*0.05+noise3(x*0.03,z*0.03,6)*0.08);
    const b = isRiver?0.3:(0.12+noise3(x*0.03,z*0.03,7)*0.06);
    col[i*3]=r; col[i*3+1]=gg; col[i*3+2]=b;
  }
  geo.setAttribute('color',new THREE.BufferAttribute(col,3));
  geo.computeVertexNormals();
  geo.rotateX(-Math.PI/2);
  const mat = new THREE.MeshStandardMaterial({vertexColors:true,roughness:0.85,metalness:0.05});
  g.add(new THREE.Mesh(geo,mat));

  // River
  const rg = new THREE.PlaneGeometry(12,2500,16,128);
  const rm = new THREE.MeshPhysicalMaterial({color:0x0a3a2a,metalness:0.1,roughness:0.08,clearcoat:0.9});
  const river = new THREE.Mesh(rg,rm);
  river.rotation.x=-Math.PI/2; river.position.y=-2;
  g.add(river);

  // Boulders
  const bg = new THREE.IcosahedronGeometry(1,2);
  const bm = new THREE.MeshStandardMaterial({color:0x7a4020,roughness:0.9,metalness:0.05});
  for(let i=0;i<40;i++){
    const b = new THREE.Mesh(bg,bm);
    const sc = 1+Math.random()*5;
    b.scale.set(sc*(0.7+Math.random()*0.6),sc*(0.5+Math.random()*0.5),sc*(0.7+Math.random()*0.6));
    b.position.set((Math.random()-0.5)*25,sc*0.3,Math.random()*-2000);
    b.rotation.set(Math.random()*6,Math.random()*6,Math.random()*6);
    g.add(b);
  }
  return g;
}

function makeOcean(){
  const g = new THREE.Group();
  const geo = new THREE.PlaneGeometry(6000,6000,200,200);
  const mat = new THREE.MeshPhysicalMaterial({color:0x0a2535,metalness:0.05,roughness:0.12,clearcoat:0.6,clearcoatRoughness:0.2});
  const m = new THREE.Mesh(geo,mat);
  m.rotation.x=-Math.PI/2; m.position.y=-3;
  g.add(m);
  g.userData.oceanGeo=geo;
  return g;
}

function makeStormSea(){
  const g = new THREE.Group();
  // Darker, rougher ocean
  const geo = new THREE.PlaneGeometry(6000,6000,200,200);
  const mat = new THREE.MeshStandardMaterial({color:0x0a1520,roughness:0.4,metalness:0.1});
  const m = new THREE.Mesh(geo,mat);
  m.rotation.x=-Math.PI/2; m.position.y=-3;
  g.add(m);
  g.userData.oceanGeo=geo;

  // Rain particles
  const rainCount=3000;
  const rainGeo=new THREE.BufferGeometry();
  const rainPos=new Float32Array(rainCount*3);
  for(let i=0;i<rainCount;i++){
    rainPos[i*3]=(Math.random()-0.5)*400;
    rainPos[i*3+1]=Math.random()*150;
    rainPos[i*3+2]=(Math.random()-0.5)*400;
  }
  rainGeo.setAttribute('position',new THREE.BufferAttribute(rainPos,3));
  const rainMat=new THREE.PointsMaterial({color:0x8899aa,size:0.4,transparent:true,opacity:0.4,depthWrite:false});
  const rain=new THREE.Points(rainGeo,rainMat);
  g.add(rain);
  g.userData.rain=rain;
  return g;
}

function makeCoastCity(){
  const g = new THREE.Group();
  // Water
  const wg = new THREE.PlaneGeometry(8000,8000,100,100);
  const wm = new THREE.MeshPhysicalMaterial({color:0x0a1a2a,metalness:0.05,roughness:0.15,clearcoat:0.5});
  const water = new THREE.Mesh(wg,wm);
  water.rotation.x=-Math.PI/2; water.position.y=-2;
  g.add(water);
  g.userData.waterGeo=wg;

  // Coastline: curved terrain on one side
  const cg = new THREE.PlaneGeometry(3000,2000,80,60);
  const cp = cg.attributes.position;
  const cc = new Float32Array(cp.count*3);
  for(let i=0;i<cp.count;i++){
    const x=cp.getX(i), z=cp.getY(i);
    const shore = -200 + Math.sin(z*0.003)*100 + noise3(z*0.005,0,10)*80;
    const h = x > shore ? Math.max(0,(x-shore)*0.03+fbm(x*0.005,z*0.005,11,3)*8) : -3;
    cp.setZ(i,h);
    const isLand = x > shore;
    cc[i*3]= isLand?0.08:0.03; cc[i*3+1]= isLand?0.06:0.05; cc[i*3+2]= isLand?0.04:0.08;
  }
  cg.setAttribute('color',new THREE.BufferAttribute(cc,3));
  cg.computeVertexNormals();
  cg.rotateX(-Math.PI/2);
  const cm = new THREE.MeshStandardMaterial({vertexColors:true,roughness:0.9,metalness:0.0});
  const coast = new THREE.Mesh(cg,cm);
  coast.position.set(600,0,0);
  g.add(coast);

  // City lights along the shore
  const lightCount = 2000;
  const lgeo = new THREE.BufferGeometry();
  const lpos = new Float32Array(lightCount*3);
  const lsiz = new Float32Array(lightCount);
  const lcol = new Float32Array(lightCount*3);
  for(let i=0;i<lightCount;i++){
    const z = (Math.random()-0.5)*1800;
    const shore = -200 + Math.sin(z*0.003)*100;
    const x = shore + 20 + Math.random()*300;
    lpos[i*3]=x+600; lpos[i*3+1]=1+Math.random()*15; lpos[i*3+2]=z;
    lsiz[i]=1+Math.random()*3;
    const warm = Math.random()>0.3;
    lcol[i*3]=warm?1.0:0.6; lcol[i*3+1]=warm?0.7:0.8; lcol[i*3+2]=warm?0.3:1.0;
  }
  lgeo.setAttribute('position',new THREE.BufferAttribute(lpos,3));
  lgeo.setAttribute('size',new THREE.BufferAttribute(lsiz,1));
  lgeo.setAttribute('color',new THREE.BufferAttribute(lcol,3));
  const lmat = new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
    vertexShader:`attribute float size;attribute vec3 color;varying vec3 vc;void main(){vc=color;vec4 mv=modelViewMatrix*vec4(position,1.);gl_PointSize=size*(300./-mv.z);gl_Position=projectionMatrix*mv;}`,
    fragmentShader:`varying vec3 vc;void main(){float d=length(gl_PointCoord-.5)*2.;float a=smoothstep(1.,0.,d);gl_FragColor=vec4(vc*1.5,a*.7);}`
  });
  g.add(new THREE.Points(lgeo,lmat));

  return g;
}

// ===================== FIREWORKS =====================
class FireworkSystem {
  constructor(scene){
    this.scene=scene;
    this.shells=[];
    this.smoke=[];
  }
  spawn(pos,color,size,time){
    const count=120;
    const geo=new THREE.BufferGeometry();
    const positions=new Float32Array(count*3);
    const velocities=new Float32Array(count*3);
    for(let i=0;i<count;i++){
      positions[i*3]=pos.x; positions[i*3+1]=pos.y; positions[i*3+2]=pos.z;
      const th=Math.random()*Math.PI*2, ph=Math.acos(2*Math.random()-1);
      const sp=size*(0.3+Math.random()*0.7);
      velocities[i*3]=sp*Math.sin(ph)*Math.cos(th);
      velocities[i*3+1]=sp*Math.sin(ph)*Math.sin(th);
      velocities[i*3+2]=sp*Math.cos(ph);
    }
    geo.setAttribute('position',new THREE.BufferAttribute(positions,3));
    const mat=new THREE.PointsMaterial({color,size:3,transparent:true,opacity:1,blending:THREE.AdditiveBlending,depthWrite:false});
    const pts=new THREE.Points(geo,mat);
    this.scene.add(pts);
    // Point light for this burst
    const light=new THREE.PointLight(color,25,800);
    light.position.copy(pos);
    this.scene.add(light);
    this.shells.push({pts,geo,mat,light,velocities,age:0,maxAge:70,pos:pos.clone()});
  }
  update(){
    for(let i=this.shells.length-1;i>=0;i--){
      const s=this.shells[i];
      s.age++;
      const t=s.age/s.maxAge;
      const p=s.geo.attributes.position;
      for(let j=0;j<p.count;j++){
        p.array[j*3]+=s.velocities[j*3]*0.4;
        p.array[j*3+1]+=s.velocities[j*3+1]*0.4-0.015*s.age;
        p.array[j*3+2]+=s.velocities[j*3+2]*0.4;
        s.velocities[j*3]*=0.96; s.velocities[j*3+1]*=0.96; s.velocities[j*3+2]*=0.96;
      }
      p.needsUpdate=true;
      s.mat.opacity=Math.max(0,1-t*t);
      s.light.intensity=Math.max(0,25*(1-t*t));
      if(s.age>=s.maxAge){
        this.scene.remove(s.pts); this.scene.remove(s.light);
        s.geo.dispose(); s.mat.dispose();
        this.shells.splice(i,1);
      }
    }
  }
}

// ===================== SKY =====================
function makeSky(){
  const geo=new THREE.SphereGeometry(40000,64,64);
  const mat=new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,
    uniforms:{timeOfDay:{value:0},sunPos:{value:new THREE.Vector3(1,0.1,0)}},
    vertexShader:`varying vec3 vDir;void main(){vDir=normalize((modelMatrix*vec4(position,1.)).xyz);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`uniform float timeOfDay;uniform vec3 sunPos;varying vec3 vDir;
    void main(){
      float y=vDir.y;
      float sd=dot(normalize(vDir),normalize(sunPos));
      vec3 zen,hor,gnd;
      float n=timeOfDay;
      if(n<0.3){zen=vec3(.08,.12,.35);hor=vec3(1.,.45,.12);gnd=vec3(.12,.06,.03);}
      else if(n<0.6){float t=(n-.3)/.3;zen=mix(vec3(.08,.12,.35),vec3(.02,.02,.06),t);hor=mix(vec3(1.,.45,.12),vec3(.3,.1,.04),t);gnd=mix(vec3(.12,.06,.03),vec3(.01,.01,.015),t);}
      else{float t=(n-.6)/.4;zen=mix(vec3(.02,.02,.06),vec3(0,0,.005),t);hor=mix(vec3(.3,.1,.04),vec3(.02,.01,.005),t);gnd=vec3(.003,.003,.006);}
      vec3 c=y>0.?mix(hor,zen,pow(y,.4)):mix(hor,gnd,pow(-y,.3));
      float sg=pow(max(0.,sd),8.)*(1.-n)*.5;
      c+=vec3(1.,.55,.18)*sg;
      float disc=pow(max(0.,sd),200.)*(1.-n)*3.;
      c+=vec3(1.,.85,.65)*disc;
      gl_FragColor=vec4(c,1.);}`
  });
  return new THREE.Mesh(geo,mat);
}

// ===================== LIGHTNING =====================
function makeBolt(start,end){
  function sub(pts,d){
    if(d<=0)return pts;
    const r=[pts[0]];
    for(let i=1;i<pts.length;i++){
      const m=pts[i-1].clone().lerp(pts[i],.5);
      const o=pts[i].clone().sub(pts[i-1]).length()*.3;
      m.x+=(Math.random()-.5)*o;m.y+=(Math.random()-.5)*o;m.z+=(Math.random()-.5)*o;
      r.push(m,pts[i]);
    }
    return sub(r,d-1);
  }
  const pts=sub([start.clone(),end.clone()],5);
  const geo=new THREE.BufferGeometry().setFromPoints(pts);
  const mat=new THREE.LineBasicMaterial({color:0xccccff,transparent:true,opacity:0.9});
  const line=new THREE.Line(geo,mat);
  line.userData._age=0;
  return line;
}

// Seeded PRNG for deterministic per-frame random (same result regardless of segment)
function seededRand(frame, channel) {
  let s = frame * 1000 + channel;
  s = ((s >>> 16) ^ s) * 0x45d9f3b;
  s = ((s >>> 16) ^ s) * 0x45d9f3b;
  s = (s >>> 16) ^ s;
  return (s & 0x7fffffff) / 0x7fffffff;
}

// ===================== MAIN SCENE =====================
export class FilmScene2 {
  constructor(){
    this.r = new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
    this.r.setSize(W,H);
    this.r.setPixelRatio(1);
    this.r.toneMapping=THREE.ACESFilmicToneMapping;
    this.r.toneMappingExposure=1.0;
    this.r.shadowMap.enabled=true;
    this.r.shadowMap.type=THREE.VSMShadowMap;
    this.r.outputColorSpace=THREE.SRGBColorSpace;
    this.scene=new THREE.Scene();
    this.cam=new THREE.PerspectiveCamera(55,W/H,0.3,100000);
    this.prevCam=new THREE.Vector3();
    this.prevTgt=new THREE.Vector3();
    this.frame=0;
    this._setupLights();
    this._setupEnvs();
    document.body.style.margin='0';
    document.body.appendChild(this.r.domElement);
  }

  _setupLights(){
    this.sun=new THREE.DirectionalLight(0xffd090,4);
    this.sun.position.set(500,200,-300);
    this.sun.castShadow=true;
    this.sun.shadow.mapSize.set(2048,2048);
    const s=80;
    this.sun.shadow.camera.left=-s;this.sun.shadow.camera.right=s;
    this.sun.shadow.camera.top=s;this.sun.shadow.camera.bottom=-s;
    this.sun.shadow.bias=-0.001;
    this.scene.add(this.sun);this.scene.add(this.sun.target);

    this.ambient=new THREE.AmbientLight(0x556688,0.5);
    this.scene.add(this.ambient);
    this.hemi=new THREE.HemisphereLight(0xffbb77,0x223344,0.7);
    this.scene.add(this.hemi);

    this.lightningLight=new THREE.PointLight(0xaaaaff,0,3000);
    this.scene.add(this.lightningLight);

    this.abL=new THREE.PointLight(0xff6633,5,80);
    this.abR=new THREE.PointLight(0xff6633,5,80);
    this.scene.add(this.abL);this.scene.add(this.abR);
  }

  _setupEnvs(){
    this.jet=createJet();
    this.scene.add(this.jet);
    this.sky=makeSky();
    this.scene.add(this.sky);
    this.canyon=makeCanyon();
    this.scene.add(this.canyon);
    this.ocean=makeOcean();this.ocean.visible=false;
    this.scene.add(this.ocean);
    this.stormSea=makeStormSea();this.stormSea.visible=false;
    this.scene.add(this.stormSea);
    this.coastCity=makeCoastCity();this.coastCity.visible=false;
    this.scene.add(this.coastCity);
    this.fw=new FireworkSystem(this.scene);
    this.scene.fog=new THREE.FogExp2(0xd4a060,0.0005);
    this.bolts=[];
    this.lTimer=60;
    this.lActive=false;
    this.lFrames=0;
  }

  // ===================== FLIGHT PATH =====================
  flight(f){
    const pos=new THREE.Vector3(), fwd=new THREE.Vector3(0,0,1);
    let roll=0;
    if(f<SEA){
      const t=f/SEA;
      pos.set(Math.sin(t*Math.PI*4)*10, 15+Math.sin(t*Math.PI*6)*3, t*1500);
      const dx=Math.cos(t*Math.PI*4)*Math.PI*4*10/1500;
      fwd.set(dx,0,1).normalize();
      roll=-dx*3;
    } else if(f<STORM){
      const t=(f-SEA)/(STORM-SEA);
      const y=t<0.3?(15-t*35):(t<0.6?4.5+t*3:5+t*10);
      pos.set(Math.sin(t*Math.PI*2)*40, y, 1500+t*2000);
      fwd.set(Math.cos(t*Math.PI*2)*40, t<0.3?-35:(t<0.6?3:10), 2000).normalize();
      roll=-Math.cos(t*Math.PI*2)*40*0.015;
    } else if(f<COAST){
      const t=(f-STORM)/(COAST-STORM);
      pos.set(Math.sin(t*Math.PI*3)*50, 20+Math.sin(t*Math.PI*2)*15, 3500+t*1500);
      fwd.set(Math.cos(t*Math.PI*3)*50, Math.cos(t*Math.PI*2)*15, 1500).normalize();
      roll=-Math.cos(t*Math.PI*3)*50*0.01;
    } else if(f<FIREWORKS){
      const t=(f-COAST)/(FIREWORKS-COAST);
      pos.set(100+t*200, 15+Math.sin(t*Math.PI)*8, 5000+t*1500);
      fwd.set(200,Math.cos(t*Math.PI)*8,1500).normalize();
      roll=Math.sin(t*Math.PI*1.5)*0.08;
    } else {
      const t=(f-FIREWORKS)/(TOTAL-FIREWORKS);
      pos.set(300+Math.sin(t*Math.PI*2)*80, 10+Math.sin(t*Math.PI*3)*5, 6500+t*1200);
      fwd.set(Math.cos(t*Math.PI*2)*80, Math.cos(t*Math.PI*3)*5, 1200).normalize();
      roll=-Math.cos(t*Math.PI*2)*80*0.008;
    }
    return {pos,fwd,roll};
  }

  // ===================== CAMERA =====================
  camera(f,jp,jf,jr){
    const cp=new THREE.Vector3(), ct=new THREE.Vector3();
    const ff=new THREE.Vector3(jf.x,0,jf.z).normalize();
    if(ff.length()<0.01) ff.set(0,0,1);
    const rt=new THREE.Vector3(-ff.z,0,ff.x);
    const bk=ff.clone().negate();

    if(f<SEA){
      // Canyon: tight behind and right, jet fills 40% of width
      const t=f/SEA;
      const side=6+Math.sin(t*Math.PI*2)*5;
      cp.copy(jp).addScaledVector(bk,15).add(new THREE.Vector3(0,5,0)).addScaledVector(rt,side);
      ct.copy(jp).addScaledVector(ff,20);
    } else if(f<STORM){
      const t=(f-SEA)/(STORM-SEA);
      // Sea: swing wide for the boom, then tighten behind
      const side=t<0.4?(5+t*25):(30*(1-(t-0.4)/0.6)+3);
      const dist=t<0.4?18:20;
      const hOff=t<0.4?3:6;
      cp.copy(jp).addScaledVector(bk,dist).add(new THREE.Vector3(0,hOff,0)).addScaledVector(rt,side);
      ct.copy(jp).addScaledVector(ff,25);
    } else if(f<COAST){
      const t=(f-STORM)/(COAST-STORM);
      // Storm: tight behind, weave side to side
      const side=Math.sin(t*Math.PI*2)*7+3;
      cp.copy(jp).addScaledVector(bk,16).add(new THREE.Vector3(0,4,0)).addScaledVector(rt,side);
      ct.copy(jp).addScaledVector(jf,25);
    } else if(f<FIREWORKS){
      const t=(f-COAST)/(FIREWORKS-COAST);
      // Coast: wider to show city lights
      cp.copy(jp).addScaledVector(bk,22).add(new THREE.Vector3(0,6,0)).addScaledVector(rt,5);
      ct.copy(jp).addScaledVector(ff,35);
    } else {
      const t=(f-FIREWORKS)/(TOTAL-FIREWORKS);
      // Fireworks: tight, weave through bursts
      const side=Math.sin(t*Math.PI*3)*8;
      cp.copy(jp).addScaledVector(bk,18).add(new THREE.Vector3(0,4,0)).addScaledVector(rt,side);
      ct.copy(jp).addScaledVector(ff,20);
    }

    // Smooth camera
    if(this.frame>0){
      cp.lerp(this.prevCam,0.25);
      ct.lerp(this.prevTgt,0.15);
    }
    this.prevCam.copy(cp);
    this.prevTgt.copy(ct);
    return {cp,ct};
  }

  // ===================== ENVIRONMENT UPDATES =====================
  updateEnvs(f){
    const gt=f/TOTAL;
    const {pos:jp}=this.flight(f);
    const mg=15;

    this.canyon.visible=f<SEA+mg;
    this.ocean.visible=f>=SEA-mg&&f<STORM+mg;
    this.stormSea.visible=f>=STORM-mg&&f<COAST+mg;
    this.coastCity.visible=f>=COAST-mg;

    // Position moving environments
    if(this.ocean.visible){
      this.ocean.position.set(jp.x,0,jp.z);
      this._waveOcean(this.ocean.userData.oceanGeo,f);
    }
    if(this.stormSea.visible){
      this.stormSea.position.set(jp.x,0,jp.z);
      this._waveOcean(this.stormSea.userData.oceanGeo,f);
      // Animate rain
      const rain=this.stormSea.userData.rain;
      if(rain){
        const rp=rain.geometry.attributes.position;
        for(let i=0;i<rp.count;i++){
          let y=rp.getY(i);
          y-=2.5;
          if(y<-5) y=150;
          rp.setY(i,y);
        }
        rp.needsUpdate=true;
      }
    }
    if(this.coastCity.visible){
      this.coastCity.position.set(jp.x-600,0,jp.z);
      if(this.coastCity.userData.waterGeo) this._waveOcean(this.coastCity.userData.waterGeo,f);
    }

    // Sky
    const skyM=this.sky.material;
    skyM.uniforms.timeOfDay.value=Math.min(1,gt*1.6);
    const sunEl=Math.PI*0.12*(1-gt*1.5);
    skyM.uniforms.sunPos.value.set(Math.cos(sunEl),-0.3*Math.cos(sunEl),Math.max(-0.1,Math.sin(sunEl)));

    // Sun light
    this.sun.position.copy(skyM.uniforms.sunPos.value).multiplyScalar(2000).add(jp);
    this.sun.target.position.copy(jp);
    const sunB=Math.max(0,1-gt*1.5);
    this.sun.intensity=3*sunB+0.5;
    this.sun.color.setHSL(0.08-gt*0.03,0.9,0.5+sunB*0.4);
    this.ambient.intensity=0.3+sunB*0.4;
    this.hemi.intensity=0.5*sunB+0.2;

    // Fog
    if(f<SEA){this.scene.fog.color.setHex(0xc89050);this.scene.fog.density=0.0005;}
    else if(f<STORM){this.scene.fog.color.setHex(0x556677);this.scene.fog.density=0.00012;}
    else if(f<COAST){this.scene.fog.color.setHex(0x1a1a2a);this.scene.fog.density=0.0006;}
    else if(f<FIREWORKS){this.scene.fog.color.setHex(0x111122);this.scene.fog.density=0.00015;}
    else{this.scene.fog.color.setHex(0x0a0a15);this.scene.fog.density=0.0001;}

    // Exposure: brighter in dark sections so phone can read them
    if(f<SEA) this.r.toneMappingExposure=1.0;
    else if(f<STORM) this.r.toneMappingExposure=1.0;
    else if(f<COAST) this.r.toneMappingExposure=2.0;
    else if(f<FIREWORKS) this.r.toneMappingExposure=1.8;
    else this.r.toneMappingExposure=2.0;

    // Lightning (storm section) - deterministic per frame
    if(f>=STORM&&f<COAST){
      if(seededRand(f,100)<0.02){
        this._triggerLightning(f);
      }
      if(this.lActive){
        this.lFrames--;
        if(this.lFrames<=0){
          this.lActive=false;this.lightningLight.intensity=0;
          this.bolts.forEach(b=>this.scene.remove(b));
          this.bolts=[];
        } else {
          this.lightningLight.intensity=(seededRand(f,101)>0.3?60:15)*(this.lFrames/5);
        }
      }
    }

    // Fireworks - deterministic per frame
    if(f>=COAST){
      const inFw = f>=FIREWORKS;
      const rate = inFw ? 0.4 : 0.05;
      if(seededRand(f,200)<rate){
        const ang=seededRand(f,201)*Math.PI*1.2-Math.PI*0.6;
        const dist = inFw ? (20+seededRand(f,202)*150) : (100+seededRand(f,202)*400);
        const height = inFw ? (15+seededRand(f,203)*80) : (40+seededRand(f,203)*120);
        const fwp=new THREE.Vector3(
          jp.x+Math.sin(ang)*dist,
          height,
          jp.z+Math.cos(ang)*dist+(inFw?30:100)
        );
        const colors=[0xff2222,0x22ff44,0x3355ff,0xffdd22,0xff22ff,0xffffff,0xff7700,0x22ffdd];
        const size = inFw ? (8+seededRand(f,204)*15) : (5+seededRand(f,204)*8);
        this.fw.spawn(fwp,colors[Math.floor(seededRand(f,205)*colors.length)],size,f);
      }
    }
    this.fw.update();
  }

  _waveOcean(geo,f){
    if(!geo)return;
    const pos=geo.attributes.position;
    const time=f/FPS;
    for(let i=0;i<pos.count;i++){
      const x=pos.getX(i),z=pos.getY(i);
      let h=Math.sin(x*0.04+time*1.8)*1+Math.sin(z*0.025+time*1.3)*1.5
           +Math.sin((x+z)*0.07+time*2.5)*0.5+Math.sin(x*0.15+time*4)*0.2;
      pos.setZ(i,h);
    }
    pos.needsUpdate=true;
    geo.computeVertexNormals();
  }

  _triggerLightning(f){
    this.lActive=true;this.lFrames=3+Math.floor(Math.random()*4);
    const {pos:jp}=this.flight(f);
    const start=new THREE.Vector3(jp.x+(Math.random()-.5)*300,80+Math.random()*100,jp.z+(Math.random()-.5)*300);
    const end=new THREE.Vector3(start.x+(Math.random()-.5)*100,-3,start.z+(Math.random()-.5)*100);
    this.lightningLight.position.copy(start);this.lightningLight.intensity=80;
    const bolt=makeBolt(start,end);
    this.scene.add(bolt);this.bolts.push(bolt);
    // Branch
    const bs=start.clone().lerp(end,.3+Math.random()*.3);
    const be=bs.clone().add(new THREE.Vector3((Math.random()-.5)*150,-50-Math.random()*80,(Math.random()-.5)*150));
    const br=makeBolt(bs,be);
    this.scene.add(br);this.bolts.push(br);
  }

  // ===================== JET =====================
  updateJet(f){
    const {pos,fwd,roll}=this.flight(f);
    this.jet.position.copy(pos);
    this.jet.lookAt(pos.clone().add(fwd));
    this.jet.rotateZ(roll);

    // AB lights
    const lp=new THREE.Vector3(-0.65,-0.2,8.4).applyMatrix4(this.jet.matrixWorld);
    const rp=new THREE.Vector3(0.65,-0.2,8.4).applyMatrix4(this.jet.matrixWorld);
    this.abL.position.copy(lp);this.abR.position.copy(rp);
    const ci=Math.max(0,fwd.y);
    this.abL.intensity=8+ci*12;this.abR.intensity=8+ci*12;

    const fg=this.jet.userData.flameGroup;
    if(fg) fg.children.forEach(fl=>{
      if(fl.userData.flameMat){
        fl.userData.flameMat.uniforms.time.value=f/FPS;
        fl.userData.flameMat.uniforms.intensity.value=0.8+ci*0.5;
      }
    });
    const nav=this.jet.userData.navLights;
    if(nav&&nav[2]) nav[2].visible=Math.sin(f*0.15)>0;
  }

  // ===================== RENDER =====================
  renderFrame(f){
    this.frame=f;
    this.updateJet(f);
    this.updateEnvs(f);
    const {pos:jp,fwd:jf,roll:jr}=this.flight(f);
    const {cp,ct}=this.camera(f,jp,jf,jr);
    this.cam.position.copy(cp);
    this.cam.lookAt(ct);
    this.r.render(this.scene,this.cam);
    return this.r.domElement;
  }
  get renderer(){return this.r;}
  dispose(){this.r.dispose();}
}
