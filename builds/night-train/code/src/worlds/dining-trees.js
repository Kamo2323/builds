// The night outside the dining car windows: snowy pines on low hills, drawn along each view ray in several depths so they slide past properly.
import * as THREE from 'three';
import { pmat } from '../core/mats.js';
export const trees = () => pmat({ name: 'outside', color: 0, rough: 1, env: 0, decl: `
  // one pine, p in metres from its foot, h tall. Returns coverage; c gets its colour, light from the moon on side m.
  // each side has its own whorl of branches, every branch with its own height, reach and droop, needles hanging under it and snow lying on it.
  float pine(vec2 p, float h, float id, float m, vec3 fog, float fk, out vec3 c){ float v=p.y/h, sd=p.x>0.?1.:-1.; c=vec3(0.); if(v<-.03||v>1.01) return 0.; p.x-=h*(.010*sin(id*7.)*v+.004*sin(v*9.+id)); float ax=abs(p.x), xh=ax/h; if(xh>.27*(1.06-v)+.05) return 0.;
    float n=13.+floor(7.*h11(id+3.)), fat=.80+.45*h11(id+6.), a=0., snow=0., depth=0.; if(ax<h*.011*(1.05-v)){ a=1.; depth=.25; }
    float j0=floor((v+xh*.42)*n); for(int k=-1;k<=2;k++){ float j=j0+float(k); if(j<1.||j>n) continue; float r=h12(vec2(j*2.+sd,id)), r2=h12(vec2(j+40.,id*2.+sd)); float hv=(j+.75*(r-.5))/n; if(hv>1.) continue; float L=.225*fat*pow(1.02-hv,.80)*(.50+.66*r2)+.008; float q=xh/L; if(q>1.) continue;
      float yb=hv-xh*(.24+.36*r)-.22*q*q*L+.30*L*q*q*q*q; float d=(yb-v)*h; // metres below the branch
      float nd=vn2(vec2(p.x*7.+id*3.,p.y*2.6+j)); float nf=vn2(vec2(p.x*26.+id,p.y*8.)); float fr=h*(.030+.062*(1.-hv))*sqrt(1.-q)*(.45+.75*nd+.35*nf)*(.8+.5*r)+.03; if(d>-.035*(1.-q)-.02&&d<fr){ float e=d/fr; float top=smoothstep(.42,.10,e+.35*(nf-.5)); if(a<.5||top>snow) snow=mix(snow*.6,top*(.35+.65*r2),step(.02,top)); a=1.; depth=max(depth,mix(.25,1.,smoothstep(0.,.7,q))*(1.-.6*e)); } }
    if(v>.95&&ax<h*.012*(1.01-v)*8.) { a=1.; snow=max(snow,.4); }
    if(a>0.){ float lit=.45+.75*smoothstep(-.5,.7,p.x*m/(.16*h)); c=mix(vec3(.0050,.0105,.0135)*(.35+1.1*depth),vec3(.120,.165,.240)*lit,snow*(.45+.55*depth)); c=mix(c,fog,fk); } return a; }`,
  S: `vec3 d=-VV; float sx=sign(d.x); float inv=1./max(abs(d.x),.03); vec2 r=vec2(d.z,d.y)*inv; vec3 D0=normalize(d); float spd=16.;
  vec3 sky=mix(vec3(.030,.058,.120),vec3(.004,.009,.034),smoothstep(-.02,.75,D0.y)); vec3 md=normalize(vec3(1.,.40,-1.5));
  float mr=acos(clamp(dot(D0,md),-1.,1.)); sky+=vec3(.30,.42,.62)*(exp(-mr*7.)*.20+exp(-mr*2.2)*.05); sky+=vec3(.50,.54,.58)*smoothstep(.060,.0575,mr)*(.45+.9*smoothstep(.3,.7,fbm(D0*22.)));
  { vec3 g=D0*120.; vec3 gi=floor(g), gf=fract(g)-.5; float hh=h13(gi); sky+=vec3(.6,.7,.9)*step(.982,hh)*exp(-dot(gf,gf)*46.)*1.1*smoothstep(.05,.3,D0.y); }
  sky=mix(sky,vec3(.040,.055,.085)+vec3(.30,.36,.46)*exp(-mr*3.)*.30,smoothstep(.52,.80,fbm2(D0.xz/(abs(D0.y)+.3)*1.5+vec2(0.,uT*.02)))*.6*smoothstep(.7,.1,D0.y));
  emi=sky; vec3 fog=vec3(.030,.050,.090); float mt=.10+.22*fbm2(vec2(r.x*.9+4.,2.)); if(r.y<mt){ float sn=smoothstep(.38,.62,fbm2(vec2(r.x*7.,r.y*13.)+3.)); emi=mix(vec3(.020,.034,.062),vec3(.085,.115,.170),sn*smoothstep(-.02,.12,r.y)); emi=mix(fog*1.15,emi,smoothstep(-.02,.16,r.y)); }
  for(int k=0;k<6;k++){ float D=k==0?46.:k==1?31.:k==2?20.:k==3?13.:k==4?8.5:5.; float X=vWp.z+r.x*D+uT*spd; float y=vWp.y+r.y*D; float fk=float(5-k)*.135; float hill=-2.5+D*.045+(D*.05)*(vn2(vec2(X*.045,D))-.4)*2.+.12*vn2(vec2(X*.8,D*3.));
    float cw=k==5?6.5:2.1+D*.045; float ci=floor(X/cw); vec3 tc; float hit=0.; vec3 bc=vec3(0.); for(int e=-1;e<=1;e++){ float id=ci+float(e)+float(k)*131.; float r0=h11(id*1.7+.3); if(k==5&&r0>.55) continue; float cx=(ci+float(e)+.5+(h11(id+9.)-.5)*.8)*cw; float H=(5.5+7.*h11(id+5.))*(k==5?.8:1.); vec2 q=vec2(X-cx,y-(hill-.3)); if(pine(q,H,id,-1.,fog,fk,tc)>0.){ hit=1.; bc=tc; } }
    if(hit>0.) emi=bc; if(y<hill){ float dd=hill-y; float sh=fbm2(vec2(X*.5,y*2.+D)); vec3 sc=vec3(.105,.150,.225)*(.55+.75*sh)*(.65+.35*smoothstep(0.,.5,dd)); emi=mix(sc,fog,fk*.9); } }
  // snow bank beside the track, lit by the train's own windows
  if(r.y<0.){ float D=(vWp.y+2.35)/max(-r.y,.001); if(D<6.){ float zz=vWp.z+r.x*D; float X=zz+uT*spd; float b=fbm2(vec2(X*.6,D*1.7)); float wz=abs(mod(zz+1.4+1.2,2.4)-1.2); vec3 c=vec3(.10,.145,.22)*(.5+.8*b); c+=vec3(.55,.24,.075)*smoothstep(.95,.45,wz)*exp(-D*.34)*(.6+.6*b); emi=mix(c,emi,smoothstep(5.,6.,D)); } }
  for(int k=0;k<3;k++){ float D=1.6+1.7*float(k); vec2 sn=vec2((vWp.z+r.x*D+uT*spd)*.55,(vWp.y+r.y*D)*3.2+uT*2.6+float(k)*5.); vec2 si=floor(sn), sf=fract(sn)-.5; float hs=h12(si+float(k)*17.); emi+=vec3(.5,.62,.8)*.085*smoothstep(.05/D*1.6+.012,.0,abs(sf.y+(h12(si)-.5)*.7+sf.x*.12))*step(.74,hs)*smoothstep(.5,.1,abs(sf.x)); }
  emi*=2.6;` });
