import {T,U,val,scene,mesh,grid,V,curve,cos,sin,abs,sm,mix,clamp,pi,tau,max,min,sqrt,exp,canvas} from './base.js'
import {shader} from './light.js'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
export function coupe(){
 const root=new T.Group(),body=new T.Group()
 root.add(body);scene.add(root)
 const wheels=[]
 const names={paint:0,chrome:1,glass:2,dark:3,tire:4,red:5,amber:6,lamp:7,tag:8,cast:9,trim:10,seat:11,reverse:12}
 val('tag',canvas(768,192,(c,w,h)=>{
  c.fillStyle='#141719';c.fillRect(0,0,w,h)
  c.strokeStyle='#b9b8a8';c.lineWidth=7;c.strokeRect(10,10,w-20,h-20)
  c.textAlign='center';c.fillStyle='#fefbea';c.font='bold 156px Helvetica'
  c.fillText('73 · 027',w/2,150)
  for(let x of [38,w-38]){c.beginPath();c.arc(x,93,9,0,tau);c.fill()}
 }))
 const materials={}
 for(let [key,id] of Object.entries(names)){
  let m=shader(`
   float nv=max(0.,dot(n,v)),f=pow(1.-nv,5.);
   vec3 r=reflect(-v,n);
   float vis=sunAt(P+n*.012);
   float front=max(dot(n,sun),0.);
   vec3 cab=carspace(P);
   float occl=.32+.68*S(.17,.921,cab.y);
   float deckShade=exp(-sq((cab.z+1.79)*4.41))*(1.-S(.45,.83,abs(cab.x)));
   occl*=1.-.49*deckShade;
   float trimShade=1.-.355*exp(-sq((abs(cab.x)-.738)*17.)-sq((cab.y-.856)*19.))*(1.-S(1.,1.4,abs(cab.z)));
   occl*=trimShade;
   float rear=S(1.71,2.1,-cab.z);
   
   float diff=front*vis;
   float lum=dot(r,sun);
   vec3 env=textureCube(probe,vec3(r.x,r.y,r.z),ROUGH).rgb;
   vec3 spec=solar*vis*(pow(max(0.,lum),1700.)*4.+.39*pow(max(0.,lum),120.));
   vec3 l=skyLight(n)*occl*(.72+.28*summer)+solar*diff+vec3(.09,.052,.025)*(.7+.3*n.y)*(1.-cold);
   vec3 rgb=vec3(0.);
   float alpha=1.;
   #if KIND == 0
    vec3 orange=vec3(1.035,.172,.004);
    vec3 soft=textureCube(probe,r,4.7).rgb;
    float coat=.09+.86*f;
    rgb=orange*(l*.87+.144*soft*occl+.019+.021*cold+.037*night);
    rgb+=orange*pow(max(lum,0.),22.)*solar*vis*.35;
    rgb=mix(rgb,env*1.41,coat)+spec*.85;
    rgb+=vec3(.9,.19,.018)*(.65+.35*n.y)*flash*.15;
    rgb*=.86+.14*occl;
    float flange=S(.3,.72,cab.y)*S(1.85,2.16,-cab.z);
    rgb+=vec3(.042,.009,.001)*flange*exp(-sq((cab.y-.633)*23.));
    float high=pow(sat(dot(normalize(r+vec3(0.,.17,0.)),normalize(vec3(.62,.42,.68)))),14.);
    rgb+=dome*.24*high;
    vec2 chip=vec2(cab.x+.676*cab.z,cab.y-.274*cab.z);
    float dirt=fb(chip*vec2(14.,21.));
    float salt=sat((dirt-.33)*1.5)*(1.-S(.21,.6,cab.y));
    rgb=mix(rgb,vec3(.094,.088,.083),salt*.23*cold);
    float rain=S(7.46,7.68,time)*(1.-S(9.38,11.94,time));
    if(rain>.001){
     vec2 tex=vec2(cab.x+.37*cab.z,cab.y+.77*cab.z)*195.;
     float drops=length(fract(tex)-.5);
     rgb+=rain*S(.66,.91,hash(floor(tex)))*(1.-S(.093,.31,drops))*dome*.46;
    }
    rgb+=vec3(.082,.012,.002)*beam*rear*exp(-sq((abs(cab.x)-.59)*11.)-sq((cab.y-.59)*9.));
   #elif KIND == 1
    rgb=env*.86+spec+.066*l;
   #elif KIND == 2
    alpha=.79+.2*f;
    rgb=(env*vec3(.246,.309,.327)*(.54+f*2.)+spec*.36+vec3(.003,.005,.006))/alpha;
   #elif KIND == 3
    rgb=.012*l+.019*env+.029*f*env;
   #elif KIND == 4
    rgb=.039*l*occl+.035*f*env+.006*occl;
   #elif KIND == 5 || KIND == 6 || KIND == 12
    float a=fract(uv.x*52.),b=fract(uv.y*9.);
    float rib=.67+.19*sin(b*6.28)+.11*sin(a*6.28);
    float hot=pow(sat(1.-abs(uv.y-.52)*1.93),.84);
    float lamps=1.-.19*pow(abs(sin(uv.x*6.28)),3.);
    rib*=.81+.16*cos(a*6.28)*sin(b*6.28);
    vec3 t=KIND==5?vec3(1.,.017,.003):KIND==6?vec3(.95,.216,.001):vec3(.8,.75,.66);
    rgb=t*(.035+l*.34)*rib+.085*env+.21*spec;
    if(KIND==5)rgb+=vec3(1.,.008,.001)*(.34+beam*6.9)*rib*(.15+1.56*hot)*lamps+vec3(1.,.163,.041)*beam*pow(hot,3.)*rib;
    rgb+=env*.12*S(.37,.95,uv.y);
   #elif KIND == 7
    rgb=(env*.33+spec*.5+l*.26)+beam*vec3(9.,6.,3.);
   #elif KIND == 8
    rgb=lin(texture2D(tag,uv).rgb)*(l+.09+beam*vec3(.61,.49,.32));
   #elif KIND == 9
    rgb=.157*l+.13*spec+.165*env;
   #elif KIND == 10
    rgb=.016*l+.033*env+.12*f*env+spec*.071;
   #else
    rgb=.022*l+.003;
   #endif
   gl_FragColor=vec4(air(rgb,P),alpha);
  `,{defines:{KIND:id,ROUGH:id===0?'1.05':id===1?'.4':id===2?'.72':'2.4'},transparent:id===2,depthWrite:id!==2},'uniform samplerCube probe; uniform sampler2D tag;')
  materials[key]=m
 }
 function add(g,mat,x=0,y=0,z=0,parent=body){
  let o=mesh(g,materials[mat],parent);o.position.set(x,y,z);o.userData.car=true;return o
 }
 function box(mat,x,y,z,w,h,d,r=.005,p=body){
  return add(new RoundedBoxGeometry(w,h,d,3,r),mat,x,y,z,p)
 }
 function ell(mat,x,y,z,w,h,d,p=body){
  let o=add(new T.SphereGeometry(1,32,20),mat,x,y,z,p);o.scale.set(w,h,d);return o
 }
 function skin(mat,nu,nv,fn){return add(grid(nu,nv,fn),mat)}
 function trace(mat,fn,r=.005,count=44,p=body){
  let points=Array.from({length:count+1},(_,i)=>fn(i/count))
  return add(new T.TubeGeometry(new T.CatmullRomCurve3(points),count, r,7),mat,0,0,0,p)
 }
 // Sections through the wings. The rim of each wheel aperture rolls inwards.
 const stations=[[-2.178,.55,.497,.46],[-2.09,.726,.59,.56],[-1.88,.806,.667,.738],[-1.58,.836,.725,.847],[-1.16,.842,.77,.883],[-.9,.828,.802,.87],[-.54,.8,.849,.832],[0,.798,.854,.842],[.48,.828,.853,.865],[.94,.887,.852,.904],[1.24,.906,.848,.893],[1.6,.884,.82,.824],[1.91,.833,.76,.724],[2.055,.758,.708,.65],[2.093,.64,.677,.625]]
 function section(z){return curve(stations,z)}
 const arches=[-1.21,1.08]
 function arch(z){return min(...arches.map(t=>abs(t-z)))}
 function side(z,t,k){
  let [w,top,y]=section(z),d=arch(z)
  let low=d<.377?.315+sqrt(.377**2-d*d):.213
  if(z>1.82)low+=sm(1.82,2.1,z)*.14
  if(z< -1.65)low+=sm(-1.65,-2.14,z)*.13
  const lip=exp(-1*(((d*d+(mix(low,y,t)-.316)**2)**.5-.39)/.043)**2)
  let shift=-.083*sm(1.76,2.025,z)*(1-sm(.59,.71,mix(low,y,t)))-.05*(1-t)**3-.064*t**4+.018*lip+.022*sin(t*pi)
  return V(k*(w+shift),mix(low,y,t),z)
 }
 function upper(z,u){
  let [w,y,h]=section(z),q=abs(u),f=sm(.4,.91,q)
  let ridge=.022*sin(pi*q)**2+.018*sm(.38,.82,q)*(1-sm(.82,1.,q))
  return V((w-.064)*u,mix(y,h,f)+ridge*(1-sm(1.84,2.09,z)),z)
 }
 skin('paint',80,160,(u,v)=>upper(mix(-2.178,2.093,v),2*u-1))
 for(let k of [-1,1]){
  const sides=[-2.178,...arches.flatMap(z=>[z-.377,z+.377]),2.093]
  for(let i=1;i<sides.length;i++){
   let a=sides[i-1],b=sides[i],isArch=i%2===0
   function z(u){return mix(a+.00001,b-.00001,isArch?.5-.5*cos(u*pi):u)}
   skin('paint',55,15,(u,v)=>side(z(u),v,k))
   if(isArch){
    skin('paint',55,3,(u,v)=>side(z(u),0,k).add(V(-k*v*.045,-.012*v,0)))
    skin('dark',55,2,(u,v)=>side(z(u),0,k).add(V(-k*(.043+v*.2),-.01,0)))
   }
  }
  for(let z of [-.80,.612])trace('dark',u=>side(z-.025*sin(pi*u),.062+.91*u,k),.003)
  trace('dark',u=>side(mix(-.829,.616,u),.086,k),.0035)
  for(let [t,r,m] of [[.171,.013,'trim'],[.136,.006,'chrome'],[.218,.004,'trim']])trace(m,u=>side(mix(-.816,.686,u),t,k),r)
  box('chrome',k*.832,.733,.476,.038,.033,.17,.013)
  box('dark',k*.82,.724,.475,.041,.046,.16,.02)
  trace('chrome',u=>V(k*(.755+u*.181),.86+.095*u,-.614-.032*u),.017)
  ell('chrome',k*.952,.965,-.654,.092,.084,.061)
  ell('dark',k*.952,.965,-.601,.077,.072,.016)
  ell('chrome',k*.952,.965,-.594,.073,.068,.015)
  ell('chrome',k*.644,.727,-1.91,.161,.161,.073).rotation.x=.47
  ell('lamp',k*.644,.748,-1.956,.144,.141,.064).rotation.x=.47
 }
 box('dark',0,.254,0,1.412,.231,3.9,.07)
 for(let sign of [-1,1]) {
  trace('trim',u=>V(sign*.733,.193,-.803+u*1.47),.034)
  trace('chrome',u=>V(sign*.753,.208,-.808+u*1.48),.007)
 }
 
 for(let z of arches)box('dark',0,.46,z,1.49,.4,.69,.19)
 // Greenhouse, with painted pillars between the curved panes.
 const roof=[[-1.006,.831,.724],[-.86,.912,.712],[-.43,1.235,.598],[-.277,1.302,.573],[.035,1.342,.553],[.313,1.326,.556],[.59,1.26,.567],[.98,1.12,.599],[1.342,.955,.642],[1.558,.824,.661]]
 function cap(z,u){
  const [h,w]=curve(roof,z),q=abs(u)
  return V(u*w,h-(.046*q*q+.025*q**6)*sm(.835,1.02,h),z)
 }
 for(let [a,b,m] of [[-1.006,-.91,'paint'],[-.91,-.36,'glass'],[-.36,.497,'paint'],[.497,1.363,'glass'],[1.363,1.56,'paint']]){
  skin(m,40,32,(u,v)=>cap(mix(a,b,v),2*u-1))
  if(m==='glass')for(let j of [a,b]){
   trace('trim',u=>cap(j,2*u-1),.019);trace('chrome',u=>cap(j,2*u-1).add(V(0,.014,0)),.006)
  }
 }
 for(let k of [-1,1]){
  function flank(z,t){
   let p=cap(z,k),lo=V(k*(.753+.008*cos(z*4.)),.838+.019*sm(-.5,.9,z),z)
   return lo.lerp(p,t).add(V(k*.009*sin(t*pi),0,0))
  }
  for(let [a,b,m] of [[-.953,-.788,'paint'],[-.788,.392,'glass'],[.392,.418,'trim'],[.418,1.033,'glass'],[1.033,1.475,'paint']]){
   const point=(u,t)=>flank(mix(a,b,u)+(a===.418||a>1.? .095*(1-t)*(1-t)-.09*t*t:0)*(a>1.?1:u),t)
   skin(m,48,8,point)
  }
  for(let t of [0,1]){
   const edge=u=>flank(mix(-.82,1.13-.19*t,u),t)
   trace('trim',edge,.019)
   trace('chrome',u=>edge(u).add(V(.014*k,.007,0)),.0065)
  }
  trace('trim',u=>flank(1.135-.19*u-.069*sin(pi*u),u),.024)
  trace('chrome',u=>flank(1.135-.19*u-.069*sin(pi*u),u).add(V(.024*k,0,0)),.006)
  trace('chrome',u=>flank(.402,u).add(V(k*.01,0,0)),.0095)
  trace('chrome',u=>flank(-.78,u).add(V(k*.009,0,0)),.0095)
  trace('trim',u=>cap(mix(.49,1.389,u),k),.022)
  trace('chrome',u=>cap(mix(.49,1.389,u),k).add(V(0,.014,0)),.007)
  trace('paint',u=>cap(mix(-.97,1.47,u),k).add(V(.022*k,-.007,0)),.023)
  box('seat',.345*k,.754,.335,.481,.452,.17,.071).rotation.x=.14
  box('trim',.345*k,1.022,.395,.273,.211,.164,.073)
 }
 ell('seat',-.33,1.068,.217,.141,.149,.138)
 box('dark',0,.86,-.733,1.38,.09,.282,.043)
 
 // Engine grille, slats, deck seams and upturned spoiler
 function deck(u,z,y=0){
  let p=upper(z,u*.73);p.y+=.012+y;return p
 }
 skin('trim',24,12,(u,v)=>deck(u*2-1,1.465+v*.382))
 for(let j=0;j<14;j++){
  let z=1.48+j*.026
  trace('cast',u=>deck(2*u-1,z,.007),.0042,36)
 }
 for(let k of [-1,1]){
  trace('chrome',u=>deck(k,1.467+u*.36,.007),.0033)
  for(let f of [.47,.83])trace('trim',u=>deck(k*f,1.467+u*.36,.016),.0056)
 }
 for(let k of [-1,1])trace('dark',u=>upper(1.4+.68*u,k*.795).add(V(0,.002,0)),.0038)
 function tail(u,v){
  let z=1.811+.207*v+.032*(1-u*u)
  let p=upper(z,u*.863)
  p.y+=.012+(.155*v*v+.027*v)*(1-.24*u*u)
  return p
 }
 skin('paint',34,16,(u,v)=>tail(u*2-1,v))
 skin('paint',34,14,(u,v)=>tail(u*2-1,1).lerp(upper(2.07,(u*2-1)*.92),v).add(V(0,0,-.028*sin(v*pi))))
 for(let k of [-1,1])skin('paint',18,12,(u,v)=>tail(k,u).lerp(upper(1.81+u*.24,k*.893),v))
 trace('paint',u=>tail(2*u-1,1),.011)
 // Rear valance
 box('paint',0,.453,1.971,1.338,.391,.263,.086)
 box('trim',0,.294,1.906,1.343,.157,.293,.074)
 box('paint',0,.376,2.037,1.435,.154,.184,.073)
 box('trim',0,.607,2.071,1.144,.146,.055,.022)
 box('dark',0,.584,2.09,.815,.156,.036,.011)
 box('chrome',0,.686,2.115,.79,.014,.026)
 skin('paint',26,14,(u,v)=>V((u-.5)*.81,.535+v*.132,2.112+sin(pi*u)*.021+.006*sin(pi*v)))
 for(let k of [-1,1])trace('trim',u=>V(.404*k,.536+u*.125,2.127),.005,14)
 trace('dark',u=>V((u-.5)*.8,.534,2.115),.0042,18)
 trace('chrome',u=>V((u-.5)*.777,.667,2.128),.0029,16)
 box('trim',0,.453,2.133,.636,.177,.045,.02)
 box('trim',0,.453,2.151,.58,.173,.035,.017)
 box('chrome',0,.454,2.171,.493,.137,.011)
 skin('tag',1,1,(u,v)=>V((u-.5)*.479,.454+(v-.5)*.124,2.178))
 for(let k of [-1,1]){
  box('trim',k*.335,.435,2.162,.094,.222,.111,.032)
  box('chrome',k*.335,.495,2.199,.099,.071,.053,.015)
  function lens(u,v,z=0){
   let x=.397+.448*u
   return V(k*(x+.007*v),.547+.117*v-.022*u*u,2.154-.303*u**3-.01*(2*v-1)**2+z)
  }
  skin('trim',44,5,(u,v)=>lens(-.038+u*1.065,v*1.21-.11,-.012))
  for(let [a,b,m] of [[0,.151,'reverse'],[.16,.69,'red'],[.7,1,'amber']])skin(m,30,10,(u,v)=>lens(mix(a,b,u),v))
  for(let h of [0,1])trace('chrome',u=>lens(u,h),.0045)
  for(let [r,h,m] of [[.069,.412,'paint'],[.034,.456,'trim'],[.006,.479,'chrome']]){
   trace(m,u=>V(k*(.344+.505*sin(u*pi/2)),h,1.803+(.344+(m==='paint'?-.017:.031))*cos(u*pi/2)),r)
  }
  for(let z of [1.73,1.78,1.83]){
   trace('dark',u=>V(k*(.773+.043*u),.448,z),.014)
  }
  const tailpipe=(r,l,z,m)=>{let o=add(new T.CylinderGeometry(r,r,l,36,1,false),m,k*.54,.229,z);o.rotation.x=pi*.5}
  tailpipe(.048,.21,2.015,'chrome');tailpipe(.042,.211,2.017,'dark')
 }
 box('paint',0,.395,-2.058,1.58,.274,.251,.117)
 box('trim',0,.411,-2.151,1.542,.061,.113,.028)
 for(let z of arches)for(let k of [-1,1]){
  const group=new T.Group();root.add(group)
  group.position.set(k*(z>0?.747:.699),.324,z)
  wheels.push(group)
  const width=z>0?.26:.219
  const cyl=(r,d,x,m)=>{
   const o=add(new T.CylinderGeometry(r,r,d,72),m,x*k,0,0,group);o.rotation.z=pi/2;return o
  }
  const ring=(r,t,x,m)=>{const o=add(new T.TorusGeometry(r,t,10,84),m,x*k,0,0,group);o.rotation.y=pi/2;return o}
  cyl(.326,width-.052,0,'tire')
  for(let j of [-1,1])ring(.3,.028,j*(width*.5-.027),'tire')
  cyl(.305,width-.005,0,'tire')
  let x=width*.5
  for(let j=0;j<4;j++)ring(.228+j*.018,.002,x,'dark')
  cyl(.214,.018,x,'chrome');ring(.21,.006,x+.009,'chrome')
  cyl(.19,.012,x+.008,'trim');ring(.178,.005,x+.016,'cast')
  for(let j=0;j<5;j++){
   let t=j*tau/5
   let o=ell('cast',(x+.016)*k,.103*sin(t),.103*cos(t),.012,.045,.089,group)
   o.rotation.x=-t
   
   ell('trim',(x+.026)*k,.044*sin(t),.044*cos(t),.009,.011,.011,group)
  }
  cyl(.058,.021,x+.013,'cast');cyl(.033,.023,x+.024,'chrome');cyl(.024,.024,x+.025,'trim')
 }
 return {root,body,wheels}
}
