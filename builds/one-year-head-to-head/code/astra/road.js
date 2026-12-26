import {T,scene,mesh,grid,sm,road,lane,V,fb,noise,rng,rand,pick,abs,sin,cos,min,max,pi,batch} from './base.js'
import {shader,plain} from './light.js'
export function ground(s,x){
 const edge=abs(x)-3.72,d=max(0,edge)
 let shore=sm(47,76,s)*sm(156,147,s)*(x>0?1:0)
 let land=(1-sm(289,326,s))+sm(307,360,s)*sm(18,50,d)
 let snow=sm(224,248,s),e=fb(x*.25,s*.26)
 let y=sm(-.4,.4,edge)*(.025+snow*(.18+e*.29))+.2*(e-.48)*min(3,d*1.35)
 y+=sm(0,8,d)*(e*.83+max(0,d*.42)*(fb(x*.042,s*.042)*2.1-.44))
 y+=sm(2,19,d)*sm(42,82,s)*sm(177,149,s)*(x>0?0:10)
 if(x>0)y*=1.-.84*sm(130,152,s)*sm(190,166,s)
 const cape=sm(119,148,s)*sm(202,171,s)*(x>0?1:0)
 const cove=sm(18+8*fb(s*.08,x*.19),36,d)*31
 const shelf=sm(.9,10,d)*(fb(x*.25,s*.29)*4.7+1.93*noise(s*.097,x*.128)-3.4)
 return road(s,x,-.035+y*land-shore*max(0,d-.45)*(1.54+.81*e)+cape*(shelf-cove))
}
export function makeRoad(){
 const mat=plain(`
 vec2 st=vec2(uv.x*8.-4.,-P.z);
 float x=st.x,s=st.y;
 float margin=abs(x),edge=margin+.27*(fb(st*3.)-.5)+.07*(noise(st*48.)-.5);
 float shoulder=S(3.43,3.98,edge);
 float frost=S(220.,247.,s+5.*noise(st*.25)+1.2*noise(st*5.));
 float lake=S(309.,324.,s);
 vec2 tile=st*vec2(.195,.143)+vec2(.44,.07);
 vec3 t=texture2D(asphalt,tile).rgb;
 float mott=fb(st*vec2(1.05,.34));
 float grit=texture2D(slush,st*.33).g;
 float stains=texture2D(asphalt,st.yx*vec2(.072,.102)).g;
 vec3 a=lin(t)*(.43+stains*.95)*vec3(.9,.95,1.05);
 a*=.7+.46*mott;
 float line=abs(margin-3.23);
 float center=abs(margin-.087);
 float wear=sat(.44+(grit-.33)*3.2+mott*.38);
 float paint=max(1.-S(.046,.065,line),1.-S(.035,.052,center));
 vec3 pigment=margin<.55?vec3(.83,.46,.075):vec3(.84,.8,.69);
 a=mix(a,pigment,paint*wear*.79);
 float r=abs(abs(x)-1.53-.10*sin(.15*s));
 float tracks=1.-S(.106,.256,abs(r-.67)+.12*(noise(st*vec2(17.,3.))-.5));
 a*=1.-tracks*.068;
 vec3 snowTex=texture2D(snow,st*.19).rgb;
 float plow=clamp(.62+.22*grit-.32*tracks+.42*(mott-.5)+.25*S(2.6,3.4,margin),.05,1.);
 vec3 packedIce=lin(snowTex)*plow*vec3(.83,.94,1.11);
 a=mix(a,packedIce,frost);
 float damp=.157+.63*exp(-sq((s-158.)/25.))+.16*fall;
 damp*=S(.16,.76,.76-mott*.42+.32*grit);
 damp=mix(damp,.088+.245*tracks,frost);
 a*=1.-.52*damp;
 vec2 norm=mix(texture2D(roadN,tile).rg,texture2D(snowN,st*.27).rg,frost)-.5;
 n=normalize(n+vec3(norm.x,0.,norm.y)*mix(.92,.26,damp));
 vec3 l=light(P,n,1.-.33*shoulder);
 vec3 q=carspace(P);
 vec2 dist=max(abs(q.xz)-vec2(.69,1.67),0.);
 float contact=exp(-length(dist)*4.8);
 float contact2=exp(-length(dist)*1.65);
 float tire=exp(-length((abs(q.xz)-vec2(.715,1.15))*vec2(8.,5.)));
 float occ=(1.-.78*contact)*(1.-.61*contact2)*(1.-.93*tire);
 float spec=pow(sat(dot(normalize(v+sun),n)),mix(24.,150.,damp));
 vec3 rgb=a*l+spec*solar*sunAt(P+n*.012)*(.055+.46*damp);
 float f=.045+.91*pow(1.-sat(dot(v,n)),4.);
 if(mirrorPass<.5){
  vec3 refl=planar(P,n.xz*.19+vec2(.004,.023)*(grit-.41));
  rgb=mix(rgb,min(refl,vec3(3.)),damp*f*.96);
 }
 float red=exp(-sq((abs(q.x)-.618)/(.23+.07*abs(q.z+2.)))-abs(q.z+2.)*.86);
 rgb+=vec3(.76,.022,.005)*red*(.055+.319*beam)*(.26+1.2*damp);
 rgb*=occ;
 rgb+=.07*lamps(P);
 `,`uniform sampler2D asphalt,roadN,snow,snowN,slush;`)
 const shoulder=plain(`
 vec2 xz=P.xz;
 float d=uv.x*uv.x*37.;
 float s=-P.z;float winter=S(215.,245.,s+fb(xz)*9.);
 vec3 a=mix(texture2D(grass,xz*.2).rgb,texture2D(floorMap,xz*.17).rgb,S(138.,161.,s));
 float w=fb(xz*.4);
 a=lin(a)*(.72+w*.6);
 a=mix(a,lin(texture2D(snow,xz*.152).rgb)*vec3(.93,.99,1.1),winter);
 a*=.64+.35*S(.1,.75,w)+.23*winter;
 float cliffBand=S(62.,74.,s)*(1.-S(159.,169.,s));
 if(cliffBand>0.){
    vec2 sampleUV=vec2(P.x+.12*P.z,P.y-.152*P.x+.23*P.z);
    vec3 stoneColor=texture2D(cliff,sampleUV*.1).rgb;
    float escarpment=cliffBand*S(.24,.91,d);
    a=mix(a,lin(stoneColor)*(.51+.75*w),escarpment);
 }
 vec3 rgb=a*light(P,n,.74+.21*w);
 `,`uniform sampler2D grass,floorMap,snow,cliff;`)
 for(let a=-32;a<320;a+=16){
  let b=min(a+16,319.8)
  const o=mesh(grid(2,48,(u,v)=>road(a+(b-a)*v,(u-.5)*8)),mat,scene,false)
  o.userData.flat=true
  for(let sign of [-1,1]){
   let g=grid(46,45,(u,v)=>ground(a+(b-a)*v,sign*(3.46+u*u*37.)))
   mesh(g,shoulder,scene,false).userData.terrain=true
  }
 }
}
export function rails(){
 const steel=plain(`
 vec3 rgb=C*light(P,n,.84)*(.7+.4*noise(P.xy*7.)+.22*noise(P.yz*27.));
 if(C.r>1.)rgb+=C*beam*.48;
 `)
 const b=batch(steel)
 for(let [a,z,dir] of [[-22,53,-1],[49,161,1],[168,181,1],[206,235,-1],[263,291,1]]){
  const pt=(s,y,x=0)=>road(s,dir*(3.82+x),y)
  for(let s=a;s<z;s+=2.6){
   let end=min(z,s+2.6)
   b.box(pt(s,.37,.09),.11,.88,.14,[.27,.275,.25])
   b.box(pt(s,.73,-.03),.06,.07,.124,[1.15,.42,.055])
   const fold=[[.395,.01],[.45,-.04],[.52,.022],[.59,-.04],[.66,.018],[.682,.0]]
   for(let j=1;j<fold.length;j++){
    const [y,x]=fold[j-1],[h,d]=fold[j]
    b.quad(pt(s,y,x),pt(end,y,x),pt(end,h,d),pt(s,h,d),[.39,.4,.4])
   }
  }
  b.flush()
 }
 for(let s=232;s<318;s+=9.5)for(let k of [-1,1]){
  const p=road(s,.2+4.25*k,.56)
  b.box(p,.116,1.32,.095,[.56,.54,.49]);b.box(p.clone().add(V(0,.39,0)),.13,.18,.11,[.029,.025,.02])
  b.box(p.clone().add(V(0,.4,.064)),.08,.12,.02,[1.7,.34,.03])
 }
 b.flush()
}
