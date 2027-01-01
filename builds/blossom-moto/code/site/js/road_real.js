// WORN MATERIALS OF LOOK B (look.js, REAL): road slabs, the bed between them, rough blocks. Used by road.js only. Base colours are measured ones: grey granite .25 to .35, damp joints .04 to .08, dry sand .30.
// Everything here is a surface, no light: dirt lies where it would lie, stone is pale where wheels run.
export const KIT = `
// stone of different quarries, one per slab: cool grey, warm grey, brown, a few dark and a few pale ones
vec3 quarry(float a,float b,float c){vec3 s=mix(vec3(.178,.198,.232),vec3(.300,.286,.272),smoothstep(.25,.75,a));s=mix(s,vec3(.262,.200,.150),smoothstep(.60,.80,b));s=mix(s,vec3(.088,.090,.096),.9*(1.-smoothstep(.15,.18,c)));return mix(s,vec3(.400,.385,.365),.85*smoothstep(.84,.88,c))*vec3(.91,1.,1.20);}
// small stones on the ground, one per cell of 1/n m: x cover, y height 0..1, z and w chance
vec4 pebble(vec2 p,float n,float much,float sd){vec2 q=p*n,i=floor(q),f=q-i,h=h22(i+sd),g=h22(i*1.71+sd+9.);if(h.x>much)return vec4(0.);float r=.13+.28*g.x*g.x;vec2 e=f-.5-(vec2(h.y,g.y)-.5)*(1.-2.3*r);float a=g.y*17.;e=mat2(cos(a),sin(a),-sin(a),cos(a))*e;e.y*=1.15+.6*h.y;e+=(h22(floor(f*5.)+i)-.5)*.02;float d=length(e)/r;return vec4(smoothstep(1.,.84,d),sqrt(sat(1.-d*d)),fract(g.x*13.7),h.y);}
// a fallen leaf, pointed at both ends: x cover, y fold in the middle, z chance
vec3 leafy(vec2 p,float n,float much,float sd){vec2 q=p*n,i=floor(q),f=q-i,h=h22(i+sd),g=h22(i*1.37+sd+5.);if(h.x>much)return vec3(0.);float L=.27+.16*g.x,a=g.y*6.283;vec2 e=f-.5-(vec2(h.y,g.x)-.5)*(1.-2.1*L);e=mat2(cos(a),sin(a),-sin(a),cos(a))*e;e.y+=e.x*e.x*(h.y-.5)*1.6;float w=L*(.30+.16*h.y)*(1.-pow(abs(e.x)/L,1.7)),d=abs(e.y)/max(w,1e-3);return vec3(step(abs(e.x),L)*smoothstep(1.,.80,d),1.-d,g.y);}
vec3 leafC(float r){return r<.45?vec3(.175,.088,.036):r<.72?vec3(.265,.170,.070):r<.88?vec3(.085,.052,.030):vec3(.290,.205,.150);}
// cleft stone: it splits in thin plates, every edge of a plate is a small step. x = height in plates, y = 1 at the foot of a step where dirt stays
vec3 bumpS(vec3 N,vec3 P,float h){vec3 a=dFdx(P),b=dFdy(P);float x=dFdx(h),y=dFdy(h),p=.55*length(a),q=.55*length(b);x=clamp(x,-p,p);y=clamp(y,-q,q);vec3 r=cross(b,N),s=cross(N,a);float d=dot(a,r);return normalize(abs(d)*N-sign(d)*(x*r+y*s));}      // slope limited, otherwise a hard step gives a comb of light and dark points
vec2 cleft(vec3 S,float f){vec3 w=S+vec3(n3(S*2.3),n3(S*2.3+5.),n3(S*2.3+9.))*.22;float q=n3(w*3.4)*3.4+n3(w*9.5)*1.0,r=fract(q),u=fwidth(q),e=min(max(.18,u*2.5),1.);return vec2(mix(floor(q)+smoothstep(0.,e,r),q,smoothstep(.12,.45,u)),smoothstep(.70,1.,r)*f);}
vec3 moss2(float n,float dry){return mix(mix(vec3(.022,.028,.010),vec3(.058,.064,.031),n),mix(vec3(.050,.039,.025),vec3(.128,.108,.076),n),dry);}
`
// vC: r tone, g = how near the side of the slab (1 outline, .25 where the flat top begins, 0 middle), b = where wheels run, a = number of the slab
export const SLAB = damp => `
vec4 c=texture(tC,vU),m=texture(tN,vU),c2=texture(tC,vU*2.9+.37),d=texture(tN,vU*2.9+.37),c3=texture(tC,vU*8.3+.71),d3=texture(tN,vU*8.3+.71);
const vec3 LU=vec3(.3,.55,.15);float lm_=max(dot(textureLod(tC,vec2(.5),20.).rgb,LU),.02),l1=dot(c.rgb,LU)/lm_,l2=dot(c2.rgb,LU)/lm_,l3=dot(c3.rgb,LU)/lm_;
float sd=vC.a*37.,edge=vC.g,lane=vC.b,h1=fract(sd*7.31),h2=fract(sd*2.17+.3),h3=fract(sd*4.3+.6),h4=fract(sd*1.37+.1);
vec3 W=RO*vP,S=W+sd*vec3(3.1,1.7,5.3);float px=length(fwidth(W)),big=n3(W*.7),mid=n3(W*2.6),k=n3(W*8.)*.6+n3(W*25.)*.4,f2=1.-smoothstep(.014,.045,px),f3=1.-smoothstep(.006,.018,px);
float worn=sat(lane*1.25-.18+(mid-.5)*.7);
float r0=n3(S*vec3(2.7)),r1=n3(S*6.2),r2=n3(S*14.),r3=n3(S*37.);vec2 cl=cleft(S,1.);float pit=.6*smoothstep(.60,.78,n3(S*26.)*.62+r2*.38)*f2;
float hol=sat(1.15*(1.-smoothstep(.24,.56,r0*.40+r1*.50+r2*.10))+.55*cl.y+.5*pit);                                   // hollows, feet of the steps, pits
// own colour of the stone, its veins and crystals
alb=quarry(h1,h2,h3)*mix(.36,.80,vC.r);alb=mix(vec3(dot(alb,vec3(.33))),alb,1.25);
alb*=clamp(mix(1.,l1,.58)*mix(1.,l2,.42)*mix(1.,l3,.45),.50,1.6);
float mac=n3(S*1.9)*.58+n3(S*5.1)*.42;alb*=mix(.46,1.40,smoothstep(.34,.64,mac));float pl=h11(floor(cl.x+.002)*1.7+sd);alb*=mix(.74,1.26,pl)*mix(vec3(1.05,1.,.93),vec3(.95,1.,1.07),fract(pl*5.3));alb*=mix(vec3(1.07,1.,.91),vec3(.93,1.,1.10),smoothstep(.34,.66,n3(S*1.5+11.)));
vec2 gr=grain(W,px);alb*=gr.x;
// a hundred years: dark crust where nobody walks, pale and smooth where wheels run, earth in every hollow
float cru=smoothstep(.50,.66,n3(W*1.35+31.)*.50+n3(S*5.7)*.28+k*.22)*(1.-.80*worn);alb=mix(alb,alb*vec3(.50,.51,.52),cru*.75);
alb*=mix(.80,1.,sat(worn+.5*mid));alb=mix(alb,alb*1.18+vec3(.022,.020,.016),worn*.85);
alb=mix(alb,alb*vec3(.60,.55,.49),hol*mix(.85,.65,worn));
vec3 li=lichen(vU*1.8,sd,k,h4>.55?.44:.07);float lc=li.x*smoothstep(.35,.60,big*.5+mid*.5)*(1.-.92*worn);alb=mix(alb,mix(vec3(.30,.315,.27),vec3(.41,.405,.35),k)*mix(.72,1.08,smoothstep(.3,.95,li.z))*(li.y>.88?vec3(.95,.72,.34):vec3(1.)),lc*mix(.35,.85,k));
// cracks: a long one through every third stone, short ones that start at the side
float hc=1.;if(fract(sd*5.3)<.36){vec2 z=vU+vec2(n2(vU*9.+sd),n2(vU*9.+sd+40.))*.10+vec2(n2(vU*41.),n2(vU*41.+9.))*.016;float an=sd*2.1,x=z.x*cos(an)+z.y*sin(an),q=abs(fract(x*1.35+.5+sd)-.5)/1.35*1.8;hc=smoothstep(.0,.004+.005*k+px*.6,q);}
float sc=(1.-smoothstep(.0,.030+px*3.,abs(n3(S*vec3(4.3)+n3(S*13.)*.5)-.5)))*smoothstep(.02,.20,edge)*smoothstep(.50,.62,n3(S*2.2+60.));hc=min(hc,1.-.8*sc);alb*=mix(.20,1.,hc);
// chips along the sides: the break is paler and sharper than the old skin
float chp=smoothstep(.58,.64,n3(S*8.5+3.)*.60+n3(S*19.)*.22+edge*.42)*(1.-smoothstep(.62,.9,edge));alb=mix(alb,alb*1.32+.018,chp*.65);
// the side: damp, earth, then the dark joint
float dmp=smoothstep(.13,.62,edge+(n3(W*4.6)-.5)*.50+(mid-.5)*.34);alb=mix(alb,alb*vec3(.46,.43,.40),dmp*.88);
float jt=smoothstep(.50,.95,edge+(k-.5)*.25);alb=mix(alb,mix(vec3(.040,.034,.028),vec3(.098,.080,.062),k),jt*.90);${damp ? `
float dp=smoothstep(.50,.66,n3(W*.42+19.)*.5+mid*.24+fract(sd*4.3)*.26)*(1.-.5*worn);alb*=mix(1.,.58,dp);` : 'float dp=smoothstep(.60,.72,n3(W*.55+9.)*.6+mid*.3+(1.-worn)*.08);alb*=mix(1.,.64,dp);'}
// what wind and wheels push to the sides: sand, gravel, leaves
float flat_=smoothstep(.55,.85,G.y),heap=sat((1.-lane)*.30+edge*.80+(1.-r1)*.40+(n3(W*.95+40.)-.5)*1.7-.50);
float sa=smoothstep(.34,.66,heap+(k-.5)*.45)*flat_;vec3 sand=mix(vec3(.070,.060,.050),vec3(.168,.147,.124),n3(W*3.3+70.)*.6+n3(W*60.)*.4*f3+.2*(1.-f3));alb=mix(alb,sand*mix(.85,1.1,l3*.5),sa*.68);
float ms=smoothstep(.60,.78,edge*.42+k*.45+(n3(W*1.1+31.)-.5)*1.15+.10*(1.-lane)-.22*worn);vec3 mo=moss2(k*.6+r3*.4,smoothstep(.42,.62,n2(vP.xz*2.3)));alb=mix(alb,mo,ms*.95);
vec4 p1=pebble(vP.xz,19.,heap*.80*flat_,3.),p2=pebble(vP.xz+.37,50.,heap*1.1*flat_,8.);p1.x*=1.-smoothstep(.010,.03,px);p2.x*=1.-smoothstep(.005,.015,px);
alb=mix(alb,quarry(p1.z,p1.w,p1.z*.7+.2)*mix(.65,1.25,p1.w),p1.x);alb=mix(alb,quarry(p2.z,p2.w,.5)*mix(.6,1.3,p2.w),p2.x);alb*=1.-.55*flat_*sat(heap*1.4)*(1.-p1.x)*step(.01,p1.y);
vec3 lf=leafy(vP.xz+4.1,11.,sat(heap*1.4-.10)*.62*flat_,21.);lf.x*=1.-smoothstep(.02,.05,px);alb=mix(alb,leafC(lf.z)*mix(.7,1.2,k),lf.x);
float cover=max(max(sa*.75,ms),lf.x);
// shape: hewn humps, thin plates, pits. Less where it is worn
float Hs=dot(vP.xz,vec2(h1,h4)-.5)*.13+cl.x*.0130+(r0-.5)*.090+(r1-.5)*.056+(r2-.5)*.0095*f2+(r3-.5)*.0042*f3-pit*.0065+(c.a-.5)*.0065+(c2.a-.5)*.0030*f2,H=hc*.0060-chp*.0045+lc*.0007+gr.y*.0020+ms*(k*.012)+p1.x*p1.y*.011+p2.x*p2.y*.005+lf.x*(.003+lf.y*.004);
vec3 t=un(m);t.xy=(t.xy*1.05+(d.xy*2.-1.)*.45+(d3.xy*2.-1.)*.32)*(1.-.6*cover);N=tnorm(G,vP,vU,t);N=normalize(mix(bumpS(N,vP,Hs),N,sat(.36*worn+.40*cover)));N=bumpS(N,vP,H);
ro=mix(1.,.94,worn)+.03*(l2-1.);ro=mix(ro,.80,max(dmp,dp)*.5*(1.-cover));ro=mix(ro,.99,cover);ro=mix(ro,.90,p1.x);
ao=mix(1.,m.a,.35)*(1.-.35*jt)*(1.-.12*hol*(1.-cover))*mix(.6,1.,hc);`
export const BED = `
float k=n3(vP*9.)*.55+n3(vP*31.)*.45,l=n2(vP.xz*1.1+31.),px=length(fwidth(vP)),sidE=vC.r;vec3 e=mix(vec3(.034,.026,.019),vec3(.088,.066,.046),k);e=mix(e,mix(vec3(.085,.063,.042),vec3(.235,.185,.125),k),sidE*.75*smoothstep(.35,.62,n2(vP.xz*2.1+7.)));
float ms=smoothstep(.50,.66,l*.62+n2(vP.xz*4.7)*.22+k*.25+vC.r*.36-.10);alb=mix(e*mix(1.25,.8,vC.g),moss2(k,smoothstep(.38,.60,n2(vP.xz*1.9+3.)))*mix(vec3(1.),vec3(.62,.72,.70),vC.b),ms);
vec4 p1=pebble(vP.xz,24.,.55*(1.-.6*ms),33.),p2=pebble(vP.xz+.21,55.,.8*(1.-.7*ms),38.);p1.x*=1.-smoothstep(.010,.03,px);p2.x*=1.-smoothstep(.005,.015,px);alb=mix(alb,quarry(p1.z,p1.w,p1.z*.7+.2)*mix(.5,1.,p1.w),p1.x);alb=mix(alb,quarry(p2.z,p2.w,.5)*mix(.45,1.,p2.w),p2.x);
vec3 lf=leafy(vP.xz+1.7,13.,.34,51.);lf.x*=1.-smoothstep(.02,.05,px);alb=mix(alb,leafC(lf.z)*mix(.6,1.1,k),lf.x);
float cu=n2(vP.xz*6.3+5.)*.62+n2(vP.xz*15.+9.)*.38,cv=smoothstep(.34,.60,cu);alb*=mix(1.,mix(.66,1.25,cv),vC.b);tr=alb*vec3(1.,1.,.5)*.14*ms*vC.b;ro=.95;
N=bump(G,vP,(k-.5)*mix(.010,.016,ms)+(cu-.5)*.05*vC.b+p1.x*p1.y*.012+p2.x*p2.y*.005+lf.x*(.003+lf.y*.004));ao=mix(.72,1.,vC.g)*mix(1.,mix(.62,1.,cv),vC.b);`
// blocks, edge stones, feet of the gates, lanterns: put behind the old surface of rockMat. vI: seed, moss, tone. Names k big st str lp li lm ms W ft crk f1 come from there
export const BLOCK = `
{float hh=fract(vI.x*7.3+.13),up_=G.y,u1=n3(W*1.6+vI.x*7.),u2=n3(W*6.1+vI.x*3.),u3=n3(W*17.);const vec3 LU=vec3(.3,.55,.15);float lq=dot(c.rgb,LU)/max(dot(textureLod(tC,vec2(.5),20.).rgb,LU),.02),lr=dot(triT(tC,q*3.3+.4,w).rgb,LU)/max(dot(textureLod(tC,vec2(.5),20.).rgb,LU),.02);
vec3 s=quarry(hh,fract(vI.x*3.1+.4)*.8,.3+.4*vI.z)*vec3(1.05,1.,.89)*mix(.66,1.02,vI.z)*clamp(lq*mix(1.,lr,.7),.3,1.8)*gr.x;
s*=mix(.62,1.22,smoothstep(.30,.70,u1*.6+u2*.4))*mix(.72,1.10,smoothstep(.05,.5,f1))*mix(1.,.25,crk*.85);
float wal=1.-smoothstep(.35,.75,abs(up_)),run=smoothstep(.47,.70,n2(vec2(dot(vP.xz,vec2(.8,.6))*7.+vI.x*30.,vP.y*.55))*.62+n2(vec2(dot(vP.xz,vec2(.7,-.7))*19.+vI.x*11.,vP.y*1.1))*.38)*wal;
s=mix(s,s*vec3(.36,.37,.38),run*.85);s=mix(s,s*vec3(.50,.50,.50),smoothstep(.50,.66,u1*.5+u2*.3+u3*.2)*.75);                                    // wet streaks, black crust
s=mix(s,s*1.25+.02,smoothstep(.45,.9,up_)*.5*(1.-vI.y*.5));                                                          // washed pale on top
s=mix(s,mix(vec3(.29,.30,.26),vec3(.40,.395,.345),k)*(li.y>.88?vec3(.95,.74,.38):vec3(1.)),lm*mix(.25,.75,k));
float m2=smoothstep(.56,.74,vI.y*.40+up_*.40+k*.42-.31+(u1-.5)*1.1+(u2-.5)*.35-.12*c.a);vec3 mo=moss2(k*.6+u3*.4,smoothstep(.40,.60,n3(vP*1.7+5.)));
float du=smoothstep(.45,.75,up_*.5+u2*.5-.05)*(1.-m2)*.45;s=mix(s,vec3(.235,.190,.130)*mix(.7,1.1,u3),du);
alb=mix(s,mo,m2);ro=mix(mix(.92,.55,run*.8),.96,m2);N=bump(N,vP,((u2-.5)*.010+(u3-.5)*.004*ft)*(1.-m2)+m2*k*.010);}`
