import { cascade } from './waterfall.js'
import {
  T,
  V,
  group,
  mesh,
  plane,
  shader,
  screenVS,
  random,
  sin,
  cos,
  min,
  max,
  smooth,
  pulse,
  hits,
  strokes,
  billboard,
  distance,
  gates,
} from './common.js'
import { particleSystem } from './particles.js'

export function processFilm(scene, u) {
  const post = mesh(
    scene,
    plane,
    shader(
      u,
      screenVS,
      `
 varying vec2 vUv;
 uniform sampler2D frame,depthMap;
 uniform mat3 orient;
 uniform float vf;
 // Stop the light shafts at the first opaque object along each camera ray.
 vec3 atmosphere(vec3 c,vec2 uv,float depth){
   vec3 ray=orient*vec3((uv*2.-1.)*vf*vec2(1.777778,1.),-1.);
   float len=min(depth,31.);
   float fog=1.-exp(-.025*len);
   float green=1.-smoothstep(3.9,4.76,t);
   float pink=smoothstep(4.,4.9,t)*(1.-smoothstep(8.7,9.3,t));
   float canal=smoothstep(8.61,9.21,t)*(1.-smoothstep(13.14,13.68,t));
   vec3 haze=mix(vec3(.77,.87,.836),vec3(.98,.79,.79),pink);
   haze=mix(haze,vec3(1.,.79,.58),canal);
   c=mix(c,haze,fog*(.34*green+.094*pink+.178*canal));
   if(green>0.){
     float shaft=0.;
     float drape=0.;
     float jitter=hash(floor(uv*res));
     for(int i=0;i<12;i++){
       vec3 p=eye+ray*(float(i)+jitter)*len/12.;
       vec2 beam=vec2(p.x-.81*p.y,p.z-d-.41*p.y);
       float veil=fb(beam*.034+vec2(.01*t,0.));
       float stripe=n(beam*.077);
       float lit=1.19*smoothstep(.57,.74,veil)+.4*smoothstep(.74,.97,stripe);
       shaft+=lit*smoothstep(.04,1.3,p.y);
       drape+=veil*bell((p.y-.53)*1.57);
     }
     c+=vec3(1.,.924,.638)*green*shaft*len*.00138;
     c+=vec3(.59,.83,.94)*green*drape*len*.00074;
   }
   return c;
 }
 uniform vec4 lens;
 vec4 drops(vec2 pos,float size,float seed,float duration){
   vec2 p=pos*size;
   vec2 id=floor(p);
   float a=hash(id+seed);
   float h=hash(id+seed+8.);
   vec2 g=fract(p)-.5;
   g-=.62*vec2(a-.5,h-.5);
   float age=max(0.,t-lens.x-.073*a);
   g.y+=age*(.009+.093*h*h)*size*min(1.,.34*age);
   g.x+=.018*sin(g.y*31.+10.*a);
   g.y*=1.-.33*a;
   float r=length(g)+.007*sin(g.y*48.);
   float radius=(.028+.14*pow(h,2.6))*(.53+.67*lens.y);
   float mask=(1.-smoothstep(.54,1.,r/radius))*step(a,.47)*smoothstep(0.,.048,age)*(1.-smoothstep(.13,duration*(.28+.86*h),age));
   vec2 offset=g/(.02+radius);
   float hi=bell(length(offset-vec2(.15,-.44))*4.)+.39*bell((length(offset)-.73)*9.);
   return vec4(offset*mask,mask,hi*mask);
 }
 void main(){
   vec2 r=vUv-.5;float r2=dot(r,r);
   vec2 uv=.5+r*(.951+.092*r2);
   vec2 coord=vUv*vec2(1.7778,1.);
   vec4 drop=drops(coord,5.1,16.+lens.x,1.62)+drops(coord,12.6,4.+lens.x,2.27)+drops(coord,27.,1.+lens.x,1.25);
   drop*=.862-.42*air;
   float b=smoothstep(16.99,17.567,t);
   float foam=fb(coord*.79+vec2(.047*t,.67*t));
   float cover=smoothstep(.57,1.12,b+foam*.47+r2*.4);
   uv+=drop.xy*.074+(.003*hit+.12*cover)*vec2(foam-.44,fb(coord*.9+.32*t)-.49);
   float lod=max(0.,log2(res.x/1920.));
   float z=texture2D(depthMap,uv).r;
   float depth=6.4/(200.-z*199.968);
   float blur=.73*(1.-smoothstep(.21,.59,depth))+max(0.,lod-1.1)+drop.z*3.1+cover*3.4+1.18*smoothstep(.25,.55,r2);
   vec2 ca=r*r2*.003;
   vec3 col=vec3(textureLod(frame,uv-ca,blur).r,textureLod(frame,uv,blur).g,textureLod(frame,uv+ca,blur).b);
   vec3 light=textureLod(frame,uv,4.+lod).rgb;
   vec3 bloom=textureLod(frame,uv,5.62+lod).rgb;
   vec3 haze=.64*light+.36*bloom;
   float spring=smoothstep(4.55,5.38,t)*(1.-smoothstep(9.,9.67,t));
   float city=smoothstep(9.26,9.83,t)*(1.-smoothstep(13.71,14.18,t));
   float jungle=1.-smoothstep(4.2,5.2,t);
   col=atmosphere(col,uv,depth);
   float across=bell((t-9.137)/.108)+bell((t-13.68)/.092);
   col=mix(col,bloom,across*.54);
   col+=vec3(1.,.71,.42)*across*.4*smoothstep(.13,.74,bloom.r);
   col+=max(haze-.49,0.)*.215;
   col=mix(col,haze,.026+.047*rapid+.095*abs(hit)+.34*drop.z);
   col*=vec3(1.,.99,1.)+jungle*vec3(-.083,.012,.048)+city*vec3(.012,0.,-.017)+spring*vec3(.033,-.015,.029);
   col=mix(col,vec3(dot(col,vec3(.2126,.7152,.0722))),.092-.039*spring);
   col=mix(col,vec3(.67,.89,.92),jungle*(.025+.097*bell(length(r)*4.8)));
   col+=.057*bloom+.018*vec3(.03,.7,.98);
   col=(col-.42)*1.084+.42;
   col*=1.-r2*.48;
   col+=drop.w*.33-.047*drop.z;
   col=mix(col,vec3(.805,.888,.935)+foam*.236,cover);
   col+=.027*(hash(gl_FragCoord.xy+fract(t*12.138)*108.)-.5);
   if(t>=17.8)col=vec3(0.);
   #ifdef TEMPORAL
    gl_FragColor=vec4(vec3(sq(sat(col.x)),sq(sat(col.y)),sq(sat(col.z)))/TEMPORAL,1.);
   #else
    gl_FragColor=vec4(col,1.);
   #endif
 }`,
      { depthTest: false, depthWrite: false },
    ),
  )
  u.lens = { value: new T.Vector4() }
  post.frustumCulled = false
  return (s) => {
    let last = hits.findLast(([at]) => at + 0.074 <= s.t)
    u.lens.value.set(last[0] + 0.074, last[1], 0, 0)
  }
}
export function effects(scene, u, tex) {
  const particles = particleSystem(scene, u, tex)
  const falls = cascade(scene, u, tex)
  return (s) => {
    particles(s)
    falls(s)
  }
}
