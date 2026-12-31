// The rock: a distance field of a real canyon, pushed in and out by beds, joints and scanned stone
export const ROCK = `
uniform sampler3D tSdf,tNoi; uniform float uLodK; uniform sampler2D tBeds,tDet; uniform sampler2DArray tScan,tScanN; const vec3 cMin=vec3(-704.,-24.,-1408.),cMax=vec3(704.,408.,640.);
float sdfC(vec3 p){ vec3 q=clamp(p,cMin+2.,cMax-2.); vec3 u=(q-cMin)/(cMax-cMin); float d=textureLod(tSdf,u.xzy,0.).r; return d+length(p-q)*.8; }
vec3 sdfN(vec3 p){ const float e=3.; vec2 k=vec2(1,-1); return normalize(k.xyy*sdfC(p+k.xyy*e)+k.yyx*sdfC(p+k.yyx*e)+k.yxy*sdfC(p+k.yxy*e)+k.xxx*sdfC(p+k.xxx*e)); }
vec4 noi(vec3 p){return textureLod(tNoi,p,0.);}
float bedY(vec3 p){ vec4 n=noi(vec3(p.xz/900.,.37)); return p.y+(n.r-.5)*16.+p.x*.018-p.z*.006; }
// how far the stone stands out from the smooth cliff
float relief(vec3 p,vec3 n,float lod,out float steep){
 steep=smoothstep(.80,.38,n.y); float by=bedY(p); vec4 b=textureLod(tBeds,vec2(by/400.,.5),0.);
 vec4 a=noi(p*vec3(1./233.,1./410.,1./233.)); vec4 c=noi(p*vec3(1./71.,1./330.,1./71.)+.31);
 float joint=1.-abs(c.g*2.-1.); joint=smoothstep(.80,1.,joint); float alc=(a.r-.5);
 float d=steep*(2.3*b.r+.62*b.g*smoothstep(.3,.7,a.b+.1)+7.*alc+2.6*(c.r-.5)-2.6*joint);
 float flat_=1.-steep; vec2 du=(p.xz-cMin.xz)/(cMax.xz-cMin.xz); d+=flat_*((textureLod(tDet,du,0.).r-.5)*5.5+smoothstep(.45,.95,noi(p/23.).a)*1.5*smoothstep(1.5,6.,p.y)-.4);
 return d; }
vec3 triW(vec3 n){vec3 w=pow(abs(n),vec3(5.));return w/(w.x+w.y+w.z);}
float scanH(vec3 p,vec3 n,float steep,float lod){ // scanned height at two sizes
 vec3 w=triW(n); float s1=1./21.,s2=1./5.3; vec2 ux=p.zy*vec2(1.,-1.),uz=p.xy*vec2(1.,-1.); float r=noi(p/410.).b; float L=r>.5?1.:0.;
 float a=0.; float wx=w.x/(w.x+w.z+1e-4),wz=1.-wx;
 if(steep>.02){ a+=steep*(wx*(textureLod(tScan,vec3(ux*s1,0.),lod-0.).a*(1.-L)+L*textureLod(tScan,vec3(ux*s1*.8+.37,2.),lod).a)+wz*(textureLod(tScan,vec3(uz*s1,0.),lod).a*(1.-L)+L*textureLod(tScan,vec3(uz*s1*.8+.37,2.),lod).a)-.5)*2.3;
  a+=steep*(wx*textureLod(tScan,vec3(ux*s2+.2,1.),lod+1.).a+wz*textureLod(tScan,vec3(uz*s2+.2,1.),lod+1.).a-.5)*.55; }
 if(steep<.98){ a+=(1.-steep)*((textureLod(tScan,vec3(p.xz/27.,4.),lod).a-.5)*2.7+(textureLod(tScan,vec3(p.zx/7.1+.4,4.),lod+1.).a-.5)*.9); }
 return a; }
float bush(vec3 p,float steep){ // low scrub on the benches and tamarisk by the water
 float bank=smoothstep(13.,5.,p.y)*smoothstep(.4,1.4,p.y); float dens=mix(.10,.62,bank)*smoothstep(.55,.2,steep); vec2 q=p.xz/3.3; vec2 i=floor(q); float m=0.; vec4 lf=noi(p/3.1); float lv=(lf.r-.5)*1.5+(lf.a-.5)*.7; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec2 g=i+vec2(x,y); vec2 r=h22(g+7.7); if(r.x*.99+.01>dens)continue; vec2 c=g+.2+.6*h22(g+31.); float s=.16+.34*r.y*r.y+.10*r.x; float d=length(q-c)/s+lv; m=max(m,(1.-d*d*sign(d))*s*3.3*(.75+.5*r.y)); } return m; }
float rockD(vec3 p,float t,out float steep,out vec3 n){ float c=sdfC(p); steep=0.; n=vec3(0,1,0); if(c>13.)return (c-10.)*.9; n=sdfN(p); float r=relief(p,n,0.,steep); float d=c-r; if(d<3.2){ float lod=clamp(log2(max(t,1.)*.0006*1024./21.*uLodK),0.,7.); d-=scanH(p,n,steep,lod); if(steep<.6&&p.y<120.)d-=max(0.,bush(p,steep)*.9); } return d*.62; }
float rockCoarse(vec3 p){ float c=sdfC(p); if(c>12.)return c-9.; float s; vec3 n=sdfN(p); return (c-relief(p,n,0.,s))*.7; }
float sunRock(vec3 p,vec3 l,float k){ float t=k; for(int i=0;i<46;i++){ vec3 q=p+l*t; if(q.y>345.||q.z<-1420.)break; float d=rockCoarse(q); if(d<.12)return 0.; t+=max(d,.5+t*.004); if(t>1900.)break; } return 1.; }
float sunCoarse(vec3 p,vec3 l){ float t=5.; for(int i=0;i<34;i++){ vec3 q=p+l*t; if(q.y>345.||q.z<-1420.)return 1.; float d=sdfC(q); if(d<.4)return 0.; t+=max(d,4.); } return 1.; }
`;
