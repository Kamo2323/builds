// WORN GEAR (look b, see look.js). Shader pieces for rider.js and bike.js: white cloth, plastic and rubber after a day of riding. Only material: colour of the surface, roughness, hollows. No light is painted here.
import {GEAR} from './look.js'   // dust lies thinner on coloured cloth, else orange turns brown in the shade
// wear(p,m): m = how much of this place is dirty (0..1), comes back as patches with torn edges, coarse and fine at once. drop(q,d,k): drops thrown by the wheel, d = how many, one cell of q is one drop.
export const WORN = `
const vec3 DUST=vec3(.500,.362,.215),MUD=vec3(.150,.098,.054),GRIME=vec3(.370,.310,.240);
float wear(vec3 p,float m){float v=.40*fb3(p*11.5)+.37*fb3(p*41.+3.)+.23*n3(p*150.+9.);v=(v-.48)*3.5+.5;return smoothstep(-.20,.24,v-1.+m);}
float drop(vec2 q,float d,float k){vec2 i=floor(q),f=fract(q)-.5,h=h22(i+k);float a=h21(i+k*3.1+.5),r=.10+.32*a*a;return step(h21(i*1.37+k*7.7),d)*smoothstep(r,r*.5,length(f-(h-.5)*(1.-2.2*r)));}
float spray(vec2 q,vec3 p,float m){q+=(vec2(n3(p*75.),n3(p*75.+20.))-.5)*.011;return max(max(drop(q/vec2(.026,.046),m*.26,1.)*.85,drop(q/vec2(.0135,.023)+.3,m*.66,5.)*.90),drop(q/vec2(.0075,.0115)+.7,m*.95,9.)*.85);}
// soil(p,m): dust that lies IN the cloth, for him: m = how dense, uneven over a hand's width, grain of a few millimetres, never an outline. px fades the grain before it can flicker
float soil(vec3 p,float m,float px){float c=.62*n3(p*5.3+1.7)+.38*n3(p*13.+4.),g=mix(.5,.5*n3(p*118.+2.)+.5*n3(p*263.),1.-smoothstep(.0035,.0090,px));return sat(m*(.50+1.0*c)*(1.+1.5*(g-.5)));}
// specks(q,m): fine drops, the largest 5 mm
float specks(vec2 q,float m){return max(drop(q/vec2(.0125,.0170)+.3,m*.30,5.)*.80,drop(q/vec2(.0068,.0092)+.7,m*.62,9.)*.75);}
`
// y, arm, al, an, bz, px, oc_, vAo as in rider.js. Ends before the normal is bent. One worn off-white cloth: folds carry the form, dirt only makes it uneven
export const W_JERSEY = `{float bd=1.-smoothstep(.45,.55,arm),bk=bz*bd,wx=vR.x+.022*(n3(vR*6.)-.5),hg=vAo*1.15;
alb*=vec3(.775,.835,.790)*mix(vec3(.965,.958,.940),vec3(1.015),n3(vR*3.7+2.));ro=.93;
// a little darker along the spine, widest between the shoulders
float sp=bk*exp(-wx*wx/mix(.0030,.0110,smoothstep(1.08,1.38,y)))*smoothstep(.95,1.06,y)*smoothstep(1.50,1.40,y);alb*=mix(vec3(1.),vec3(.69,.65,.585),sp*(.55+.45*n3(vR*vec3(15.,7.,15.)+3.)));
// dust: on top of the shoulders and arms, elbow, cuff, hem, flanks
float el=exp(-(al-.262)*(al-.262)/.0050)*smoothstep(-.3,.9,cos(an)),tp=smoothstep(-.3,1.,cos(an-.5*sd)),dm=mix(.16+.26*tp+.34*el+.46*smoothstep(.30,.455,al),.13+.34*smoothstep(1.33,1.47,y)+.50*smoothstep(1.07,.925,y)+.16*smoothstep(.09,.16,abs(vR.x))*smoothstep(1.34,1.15,y),bd);
alb=mix(alb,mix(DUST,GRIME,.55)*.84,soil(vR,dm*1.25,px)*${GEAR?'.48':'.74'});
// what the rear wheel throws up: a broad soft fan that starts at the seat and thins out towards the shoulders
float u_=sat((y-.92)/.46),wd=.095+.090*u_,fa_=bk*exp(-wx*wx/(wd*wd))*pow(1.-u_,1.15);
alb=mix(alb,mix(DUST,GRIME,.35)*.70,soil(vR*1.15+1.3,fa_*1.25,px)*${GEAR?'.58':'.86'});alb=mix(alb,mix(MUD,DUST,.30),specks(vec2(vR.x/(1.+.7*u_),y),fa_*1.5+.08*bd)*.80);
// dust stays where the cloth is pressed together
float cr_=sat(-oc_*120.);alb=mix(alb,alb*vec3(.84,.80,.735),cr_*.45);alb*=mix(vec3(.84,.805,.745),vec3(1.),smoothstep(.30,.85,hg));ao=mix(ao,1.,.30*bk*smoothstep(1.10,1.20,y));
if(arm<.5){float hm=y-(.918+.050*smoothstep(.10,-.11,vR.z));alb*=1.-.45*(1.-smoothstep(.0015,.0030+px,abs(hm-.0230)));}
alb*=1.+.20*(n3(vR*vec3(620.,430.,620.))-.5)*(1.-smoothstep(.0012,.0035,px));}`
export const W_PANTS = `{float wx=vR.x+.02*(n3(vR*6.)-.5),hg=vAo*1.15;
alb*=vec3(.665,.735,.700)*mix(vec3(.955,.948,.93),vec3(1.02),n3(vR*4.1+11.));ro=.92;
// dust from the knee down, back of the thighs, knees, seat
float lo=smoothstep(.66,.42,y),th=smoothstep(1.0,1.9,ta)*smoothstep(3.9,3.0,ta)*smoothstep(1.02,.86,y),kn=exp(-(y-.545)*(y-.545)/.0070);
alb=mix(alb,mix(DUST,GRIME,.35),soil(vR,.12+.90*lo+.26*th+.26*kn*(1.-lo),px)*.72);
float sm=back*exp(-wx*wx/.026)*smoothstep(.50,.66,y)*smoothstep(1.02,.90,y);alb=mix(alb,mix(DUST,GRIME,.35)*.82,soil(vR*1.2+5.,max(.45*sm,.60*smoothstep(.52,.41,y)),px)*.60);alb=mix(alb,mix(MUD,DUST,.22),specks(vec2(vR.x,y),max(sm*.55,.70*lo)+.04)*.66);
alb*=mix(vec3(1.),vec3(.78,.74,.67),sat(-oc_*100.)*.45);alb*=mix(vec3(.84,.81,.75),vec3(1.),smoothstep(.30,.85,hg));
float hs=back*smoothstep(.845,.915,y);alb=mix(alb,mix(alb,vec3(.560,.545,.515),.80),gry*(1.-.5*min(dkg,1.)));ao=mix(ao,1.,.45);ao*=1.-.38*smoothstep(.885,.925,y)*back;      // the jersey lies over the waistband
alb*=1.+.18*(n3(vR*vec3(560.,400.,560.))-.5)*(1.-smoothstep(.0012,.0035,px));}`
// helmet shell, goggle strap, boots, soles, buckles, gloves
export const W_HARD = `if(id<2){alb=vec3(.740,.722,.675);float w1=wear(p*.8+2.,.16+.42*smoothstep(.02,-.10,p.y)+.20*smoothstep(.0,.12,p.z)),cl=smoothstep(.50,.66,fb3(p*13.+1.)+.9*max(0.,-.02-p.y)),sp=max(drop(vec2(atan(p.x,p.z)*.13,p.y)/vec2(.0060,.0075),.05+.22*cl,3.)*.8,drop(vec2(atan(p.x,p.z)*.13,p.y)/vec2(.0135,.018)+.4,.10*cl,8.));
 alb*=.90+.18*big;alb=mix(alb,DUST,w1*.46+.10*cl);alb=mix(alb,MUD*1.3,sp*.72);alb=mix(alb,vec3(.42,.40,.37),sc*.5);ro=mix(.34,.62,sat(w1+.5*big));cc=.55*(1.-.85*w1)*(1.-sp)*(1.-.6*sc);}
else if(id==3||id==23){alb*=vec3(.74,.72,.66);alb=mix(alb,GRIME,wear(p+4.,.55)*.55);cc*=.4;ro=max(ro,.6);}
else if(id==10||id==11){float y_=id==11?p.y+.09:p.y+.10,lo=id==11?1.:smoothstep(.22,.02,p.y);alb=mix(alb,max(alb,vec3(.72,.71,.68)),.65*smoothstep(.34,.48,alb.g));alb*=vec3(.84,.83,.785)*(.88+.24*big);ro=max(ro,.58);cc*=.25;
 float w1=wear(p*1.1+7.,.26+.50*lo),sk=smoothstep(.52,.72,fb3(vec3(p.x*26.,p.y*60.+p.z*30.,p.z*26.)));alb=mix(alb,vec3(.10,.095,.088),sk*.28*(id==10?.7:1.));alb=mix(alb,DUST,w1*.74);
 alb=mix(alb,MUD,wear(p*1.9+1.,id==11?.80*smoothstep(-.015,-.070,p.y):.30*lo)*.80);alb=mix(alb,MUD*1.2,spray(vec2(p.x+p.z*.8,p.y),p,.22+.35*lo)*.75);ro=mix(ro,.95,w1);cc*=1.-w1;}
else if(id==12||id==13||id==14){alb=mix(alb,mix(MUD,DUST,.45),wear(p*1.3,id==13?.62:.34)*.72);ro=.93;}
else if(id==15||id==16||id==17){alb*=.72;alb=mix(alb,DUST*.8,wear(p*2.,.45)*.6);ro=max(ro,.5);}
else if(id==20||id==21||id==24){alb=mix(alb,GRIME*.7,wear(p*1.5,.42)*.5);}`
// bike: runs after the list of materials and before the dust is laid on
export const W_BIKE = `{float w1=wear(p*.9+2.,.30+.50*low*uLow+.35*cr);DU=DUST;
if(id==0){alb*=vec3(.775,.755,.700)/mix(vec3(.73,.82,.90),vec3(.95,.85,.80),shd);alb*=.62+.32*nA;float re=smoothstep(.30,.62,p.z)*smoothstep(.62,.74,p.y),dull=smoothstep(.42,.62,fb3(p*11.+4.)),hs=smoothstep(.80,.95,n3(vec3(p.x*95.,p.y*420.+p.z*120.,p.z*38.)))*smoothstep(.42,.6,nA);
 alb=mix(alb,vec3(.36,.34,.31),hs*.45);ro=mix(.38,.60,dull)+.15*hs;cc*=.55*(1.-.7*dull)*(1.-hs);tr*=.35;
 float w2=wear(p*1.3+6.,max(.30+.30*cr,max(.48*re,uLow*.62*smoothstep(.84,.58,p.y))));du=max(du*.6,w2*.50);float sp=spray(vec2(p.x+p.z*.7,p.y+p.z*.35),p,uLow*max(.16,.60*re));alb=mix(alb,MUD*1.3,sp*.8);cc*=1.-sp;ro=mix(ro,.9,sp);}
else if(id==1){alb=vec3(.022,.0215,.021);ro=.96;du=max(du*.5,wear(p*1.2+4.,.42)*.15);}
else if(id==2){float h=vC.b,top=smoothstep(.72,.97,h),flo=1.-smoothstep(.05,.55,h);alb=mix(vec3(.040,.036,.032),vec3(.082,.073,.063),top)*(.80+.5*nB);DU=mix(vec3(.200,.165,.126),vec3(.240,.206,.164),top);du=max(.40+.30*wear(p*1.4,.50),flo*(.58+.30*wear(p*2.,.65)));du=max(du,top*(.36+.36*wear(p*2.6+3.,.45)));ro=.97;}
else if(met>.5||id==23||id==11||id==24){alb*=.80;ro=max(ro,.34)+.12*nA;du=max(du,wear(p*1.2+8.,.32+.36*low*uLow+.30*cr)*.55);}
else if(id==12||id==13||id==17||id==19||id==20){du=max(du,wear(p*1.2+8.,.30+.40*low*uLow)*.50);}}
`
