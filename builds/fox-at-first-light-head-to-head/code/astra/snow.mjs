import {grainMotion} from './coat-snow.mjs'
import {pose,camera,onGround,onScreen,landings} from './motion.mjs'
import {seed,lerp,sin,cos,ramp,max,min,exp,PI,abs,sqrt,atan2} from './math.mjs'
const tau=2*PI
export function snowSystem(model){
  const glitter=grainMotion(model)
  const R=seed(7381)
  const shots=[[],[],[],[]],tracks=[[],[],[],[]]
  const vertices=new Float32Array(16*24000)
  function track(shot,start,x,y,r,t,type=3,opacity=1,angle=0){
    const [u,v]=onGround(start,x,y)
    tracks[shot].push({start,u,v,r,t,type,opacity,angle,salt:R()*70})
  }
  function burst(shot,start,x,y,n,size,vx,vy,spread,life,clouds=.093,fall=1.28,floor=y,span=0,depth=35){
    const [X,Y]=onGround(start,x,y)
    for(let i=0;i<n;i++){
      const mist=R()<clouds
      const dir=R()*tau
      const height=(.22+.78*R())*vy
      const speed=(.36+.7*R())
      const lateral=(vx+(R()-.5)*spread*2)*speed
      // The fine fraction is carried by the air. Of the resolved particles,
      // only a few compacted crumbs have enough inertia to cross the plume.
      const radius=mist?size*(4.4+R()**1.4*10.4):.48+size*(.045+R()**6.2*.73)
      shots[shot].push({
        start:start+R()*span,x:X+size*(R()-.5)*6.8,y:Y+size*(R()-.5)*2.1,z:depth+(R()-.5)*(shot===3?110:230),
        vx:lateral,vy:height,vz:sin(dir)*spread*.27,life:life*(.63+.75*R()),
        radius,angle:dir,spin:mist?.013:(R()-.5)*.51,
        floor:floor-y+Y+size*(R()-.5)*4,gravity:fall*(.72+R()*.43),
        kind:mist?1:0,salt:R()*90,alpha:mist?.105+R()*.192:.62+R()*.37
      })
    }
  }
  function trench(shot,start,x,y,s){
    // The projected height field carries the displaced mass. Loose chips
    // that land beyond the rim are smaller, further apart and settle later.
    track(shot,start,x,y,360*s,128*s,11)
    for(let i=0;i<50;i++){
      let a=R()*tau,d=.8+R()*.33,u=x+cos(a)*144*d*s,v=y+sin(a)*38*d*s
      let w=(7+R()**2*37)*s,h=w*(.28+R()*.61)
      track(shot,start+R()*5,u,v,w*.38,h*.46,i%3?4:10,.57,(R()-.5)*.63)
    }
    for(let i=0;i<240;i++){
      let a=R()*tau,d=.71+R()**2*1.44
      const w=(.68+R()**4*6.4)*s
      track(shot,start+R()*5*d,x+cos(a)*174*d*s,y+sin(a)*45*d*s,w,w*(.5+R()*.46),4,.68,R()*.7-.35)
    }
  }
  function stamps(shot,hind,fore){
    const rear=pose(hind),front=hind===fore?rear:pose(fore)
    for(let i=0;i<4;i++){
      const p=i<2?rear:front,a=p.contact[i]
      track(shot,i<2?hind:fore,a[0],p.g+p.elevation*a[2],41*p.s,17*p.s)
    }
  }
  stamps(1,191,184)
  stamps(2,314,314)
  for(let i=0;i<6;i++)track(0,0,61+i*75+8*sin(i*8),856-i*3+(i%2)*11,31,11,3,.41)
  burst(1,190,578,862,720,6.5,-17,21,13,26,.13,1.44,870,3.8)
  burst(1,191,604,863,280,4.2,-11,32,12,30,.072,1.75,870,2.4)
  trench(1,224,1453,978,.94)
  burst(1,223.8,1469,970,1470,6.7,41,27,24,32,.068,1.67,987,3.5)
  burst(1,224,1460,970,910,4.3,33,36,23,40,.12,1.68,987,4)
  burst(1,224,1454,975,148,9.5,54,35,21,31,.91,1.54,984,3)
  burst(1,225,1433,965,720,10.5,-4,19,17,28,.083,1.66,987,5)
  burst(1,226,1415,937,168,12,10,14,22,29,.17,1.6,987,3)
  burst(1,239,1300,857,160,6.4,1,7,9,25,.03,1.56,980,17)
  burst(1,255,1242,809,106,5.5,-5,4,8,22,.03,1.25,970,13)
  trench(2,275,1331,813,1.12)
  burst(2,278,1295,805,190,5.6,2,11,12,19,.07,1.37,820,5)
  burst(2,289.5,1434,788,1140,6.3,14,32,19,38,.108,1.78,830,4)
  burst(2,291,1453,699,480,4.6,18,22,12,33,.06,1.55,828,3)
  for(let j=0;j<20;j++){
    const f=325+j*1.35,t=(j%7)/6
    let [x,y]=pose(f).project(lerp(pose(f).head,pose(f).tail[2],t))
    burst(2,f,x,y-54,106,3.8,-1,23,16,29,.18,1.96,822,1.2)
  }
  // A leg stamps once, at its first downward crossing of the crust.
  let previous=pose(394)
  const footsteps=[]
  for(let f=395;f<445;f++){
    const p=pose(f)
    for(let i=0;i<4;i++){
      const last=previous.paws[i][1]+previous.g,now=p.paws[i][1]+p.g
      if((last>0)===(now>0))continue
      const lift=now>0
      footsteps.push({f,p,lift,paw:lift?previous.contact[i]:p.contact[i],
        speed:lift?(p.paws[i][0]-previous.paws[i][0])*.65:4})
      if(lift)continue
      const a=p.contact[i],y=p.g+p.elevation*a[2]
      track(2,f,a[0],y,37,15,3,.91)
      for(let j=0;j<20;j++){
        const theta=R()*tau
        track(2,f,a[0]+cos(theta)*28,y+sin(theta)*8,2+R()*6,1+R()*3,4,.65)
      }
      burst(2,f,a[0],y,71,3.8,3,8,7.4,15,.082,1.14,y,2,a[2]/p.s)
    }
    previous=p
  }
  // A bounding fox leaves two pairs of narrow, irregular holes. Take the
  // center and firing depth from each shin at the snow surface, with a
  // dragged lip at the trailing edge where the foot lifts free.
  const trail=seed(978)
  function print(f,x,y,s,front=false){
    const phi=.34+trail()*.51
    const w=(front?32:38)*s*(.86+.25*trail())
    const h=(front?17:19)*s*(.89+.19*trail())
    track(3,f,x+5*s,y+3*s,w*1.67,h*1.46,8,.61,phi)
    track(3,f,x,y,w,h,3,.94,phi)
    for(let j=0;j<39;j++){
      const a=trail()*tau,d=.56+trail()**1.5*1.18
      const u=cos(a)*d*w,v=sin(a)*d*h
      const r=(.78+trail()**2*5.7)*s
      const dx=u*cos(phi)-v*sin(phi),dy=u*sin(phi)+v*cos(phi)
      track(3,f,x+dx,y+dy,r*1.42,r*.7,4,.53+trail()*.37,trail()-.48)
    }
  }
  for(const f of landings.slice(0,-1)){
    const p=pose(f)
    for(let i=0;i<4;i++){
      const a=p.contact[i],x=a[0],y=p.g+a[2]*p.elevation
      const d=(i%2)*2-1
      print(f,x,y,p.s,i>=2)
      burst(3,f,x,y,i<2?164:90,6.1*p.s,(5+6*d)*p.s,19*p.s,11*p.s,23,.13,1.66*p.s,y,3,a[2]/p.s)
    }
  }
  for(const d of [-1,1]){
    print(445,1021+26*d,1011+10*d,.81,true)
    print(445,1118+34*d,1066+13*d,.87)
  }
  // Fine powder sweeps out ahead of the large fragments.
  burst(1,224,1471,965,402,5.6,56,24,20,23,.32,1.39,986,2.1)
  // The head pushes a wedge of snow off the crust before the nose emerges.
  burst(2,287,1456,793,788,7.1,97,36,31,13,.3,2,820,2.4)
  burst(2,288,1394,788,303,6.1,-13,28,28,13,.19,1.8,820,1.7)
  burst(2,290,1464,739,360,7.3,49,39,23,17,.36,1.72,819,3)
  // Each reversal sends a pulse over the head and shoulders, downwind to the left.
  for(let i=0;i<5;i++){
    const f=326+i*3.4
    const p=pose(f)
    const [u,v]=p.project(lerp(p.head,p.shoulder,.26+.1*i))
    const first=shots[2].length
    burst(2,f,u,v-49,98,6.75,-40,24,24,22,.72,1.3,820,2.2)
    for(let k=first;k<shots[2].length;k++){
      const b=shots[2][k]
      if(b.kind!==1)continue
      b.z-=240
      b.vz*=.2
      b.alpha*=.55
      b.vx+=8*sin(k*1.35)
    }
    burst(2,f,u-22,v-51,155,3.4,-20,24,13,22,.08,1.91,820,2)
  }
  const motes=Array.from({length:450},()=>[R()*2180,R()*1080,.11+R()*.8,R(),R()*44])
  // Sparse glints sit on the crust. A change of viewing angle sweeps the
  // reflection across these facets without moving the snow itself.
  const shine=seed(4566)
  const facets=Array.from({length:3072},()=>[shine()*2496-264,shine()*495+622,
    .65+2.32*shine()**3,shine()*tau,shine()*.82+.16])
  const breaths=[]
  for(let j=0;j<152;j++){
    let f=51+R()*13.7,p=pose(f),[x,y]=p.project(p.nose)
    breaths.push({f,x,y,size:23+R()*39,speed:3.74+R()*4.22,rise:5.68+R()*4.79,salt:R()*25,a:.082+R()*.126})
  }
  // Loose snow rides the toes briefly and falls behind the rising legs.
  for(let f=192;f<=197;f++){
    const p=pose(f),previous=pose(f-1)
    for(let i=0;i<2;i++){
      const [x,y]=p.project(p.paws[i]),[u,v]=previous.project(previous.paws[i])
      const speed=(.82-.065*(f-192))
      burst(1,f,x,y,76-(f-192)*13,3.8-(f-192)*.38,(x-u)*speed-3,
        (v-y)*speed,6,17,.052,2.08,870,.65)
    }
  }
  // A pair of short plumes, one directly over each forefoot as it punches in.
  const dive=pose(224)
  for(const a of dive.paws.slice(2)){
    const [x,y]=dive.project(a)
    burst(1,223.85,x,y,205,4.35,-8,15,12,16,.146,1.61,y+3,1.6,a[2]/dive.s)
  }
  // Shallow fans of loose powder shear off the denser spray. Each fan has
  // a narrow tip, a turbulent wake and a shared sideways velocity. Smaller
  // grains lag the leading edge and turn back in the air behind it.
  const spray=seed(5947)
  function fan(shot,f,x,y,s,vx,vy,spread,count,life,ground,z=10,weight=1){
    const [u,v]=onGround(f,x,y)
    for(let i=0;i<count;i++){
      const q=2*spray()-1,e=1-.46*q*q
      const width=s*(.52+spray()*.85)
      const b=f+spray()*2.9
      const a=u+spray()*57*s-28*s,h=v+spray()*12*s-6*s
      const dx=(vx*(.64+.57*spray())+q*spread)*s,dy=vy*e*(.63+.59*spray())*s
      const depth=z+spray()*185-68,drift=(spray()-.5)*spread*.64
      const r=width*(26+32*spray())
      for(let j=0;j<28;j++){
        const cloud=j<4,drag=.58+.48*spray()
        const fuzz=width*(.32+.94*(1-drag))
        shots[shot].push({
          start:b+spray()*1.34,x:a+fuzz*(spray()-.5)*23,y:h+fuzz*(spray()-.5)*8,
          z:depth+spray()*41,vx:dx*drag+fuzz*(spray()-.5)*9,vy:dy*drag+fuzz*(spray()-.5)*8,
          vz:drift+(spray()-.5)*3,life:life*(.64+.71*spray()),radius:cloud?r: .53+width*(.25+spray()**3*1.3),
          angle:atan2(-dy,dx)+.23*(spray()-.5),spin:cloud?.032*(spray()-.5):.23,
          floor:v+ground-y+spray()*s*24,gravity:s*(.88+.74*spray()),
          kind:cloud?1:0,salt:spray()*91,alpha:cloud?weight*(.27+spray()*.31):.48+spray()*.51,
          jet:true
        })
      }
    }
  }
  fan(1,190,587,851,1,-17,18,14,22,25,870)
  fan(1,223.4,1465,965,1,44,32,28,57,33,984)
  fan(1,225,1422,964,1,-7,22,22,25,28,984,68)
  fan(1,238,1333,973,.84,-8,14,13,12,17,987)
  fan(2,287,1453,784,1,85,32,36,32,24,826)
  fan(2,290,1456,739,1,26,38,25,33,26,828)
  for(let i=0;i<6;i++){
    const f=325+4.2*i,p=pose(f)
    const [x,y]=p.project(lerp(p.head,p.tail[1],.13*i))
    fan(2,f,x,y-64,.91,-14+2*i,24,13,10,26,824,-42)
  }
  for(const f of landings.slice(0,-1)){
    const p=pose(f)
    for(const a of p.contact.slice(0,2)){
      const y=p.g+p.elevation*a[2]
      fan(3,f,a[0],y,p.s,7,23,17,13,26,y,a[2]/p.s)
    }
  }
  // When a walking paw clears the lip it drags the loose top layer to the
  // left. A smaller, opposite puff escapes as it compresses the next step.
  for(const {f,p,lift,paw,speed} of footsteps){
    const y=p.g+p.elevation*paw[2]
    fan(2,f-.8,paw[0],y,p.s*.78,speed,lift?12:9,8,lift?6:5,lift?16:12,y,paw[2]/p.s+29,.63)
  }
  // The crouched belly parts the drift before takeoff. Leave the low
  // impression on the ground, separate from the snow at the moving paws.
  const bed=onGround(144,631,849)
  tracks[1].unshift({start:144,u:bed[0],v:bed[1],r:228,t:96,type:12,opacity:.7,angle:0,salt:23})
  // Snow displaced by an earlier footfall stays in the ground map's
  // coordinate system as the trunks and camera move past it.
  for(let shot=0;shot<3;shot++){
    const prints=tracks[shot].filter(m=>m.type===3&&m.r<70)
    for(const mark of prints){
      const {start,u,v,r,t,opacity}=mark
      const dir=shot===2?1:-1
      mark.r*=.9+.18*trail()
      mark.t*=.89+.31*trail()
      mark.angle=.32*(trail()-.5)
      const spread=shot===1?1.54:1
      for(let j=0;j<32;j++){
        const d=trail()*tau,b=.69+trail()**1.7*.88*spread
        const size=(.7+trail()**2*5.2)*spread
        const dx=(cos(d)*b+dir*.24)*r,dy=sin(d)*b*t*(1+.28*trail())
        tracks[shot].push({start,u:u+dx,v:v+dy,r:size*1.68,t:size*.75,
          type:j%6?4:10,opacity:opacity*(.48+.38*trail()),angle:.48*(trail()-.5),salt:trail()*92})
      }
    }
  }
  return (f,p,matrix)=>{
    let k=0,last=vertices.length,left=1919,right=1,top=1079,bottom=1
    const put=(x,y,z,kind,r,t,angle,a,salt,age=0,light=0)=>{
      if(x<-250||x>2170||y<-250||y>1320||a<=0)return
      // Pack volume kernels from the end, grains from the front.
      const offset=k
      if(kind===1){
        if(a<.001)return
        const reach=max(r,t)+5
        if(x+reach<0||x-reach>=1920||y+reach<0||y-reach>=1080)return
        left=min(left,x-reach);right=max(right,x+reach)
        top=min(top,y-reach);bottom=max(bottom,y+reach)
        k=last-=16
      }
      vertices[k++]=x;vertices[k++]=y;vertices[k++]=z;vertices[k++]=kind
      vertices[k++]=r;vertices[k++]=t;vertices[k++]=angle;vertices[k++]=a
      vertices[k++]=salt;vertices[k++]=age;vertices[k++]=light;vertices[k++]=1
      k+=4
      if(kind===1)k=offset
      if(k>last)throw Error("Snow buffer full")
    }
    const [pan,tilt,zoom]=camera(f)
    for(let mark of tracks[p.shot]){
      if(f<mark.start||mark.type===11)continue
      const [x,y]=onScreen(f,mark.u,mark.v)
      let growth=mark.start<281&&mark.start>=275||mark.start===0||mark.start===144||mark.start===445?1:ramp(-1,3,f-mark.start)
      const stamp=mark.type===3
      put(x,y,-410,mark.type,mark.r*zoom*(stamp?1.47:1),mark.t*zoom*(stamp?1.94:1),mark.angle,mark.opacity*growth,mark.salt)
    }
    const angle=pan*.014+(zoom-1)*21
    for(const [x,y,size,azimuth,gain] of facets){
      const offset=cos(angle+azimuth)
      if(offset<.86)continue
      const u=960+(x-960)*zoom+pan,v=540+(y-540)*zoom+tilt
      const alpha=gain*ramp(.86,.987,offset)*ramp(610,905,y)
      put(u,v,-401,9,size*2.28,size*1.72,-.18,alpha,azimuth)
    }
    const behind=k/16
    const pit=tracks[p.shot].find(m=>m.type===11&&m.start<=f)
    if(pit){
      const [x,y]=onScreen(f,pit.u,pit.v)
      const depth=ramp(223.86,229,f)
      put(x,y,0,11,pit.r*zoom*(.39+.61*depth),pit.t*zoom*(.38+.62*depth),0,
          ramp(223.91,226,f),pit.salt)
    }
    const contactStart=k/16
    if(f>=144&&f<187){
      const [x,y]=onScreen(f,...bed)
      put(x,y,128,12,228,96,0,ramp(187,181,f),23,1)
    }
    for(let i=0;i<4;i++){
      let a=p.contact[i],y=p.g+p.elevation*a[2]
      let amount=ramp(21,-2,(a[1]+p.g)/p.s)
      if(i>1&&f>225&&f<295)amount=0
      // Only powder in front of this specific foot may overlap its fur.
      const z=a[2]/p.s,x=a[0],s=p.s
      if(pit){
        const [u,v]=onScreen(f,pit.u,pit.v)
        amount*=ramp(111,157,sqrt((x-u)**2+((y-v)*4.3)**2))
      }
      put(x,y-4*s,z+29,5,57*s,34*s,.031*(i-1),amount,13*i)
      for(let j=0;j<32;j++){
        const side=sin(j*3.732+i*.99)
        const size=s*(.67+2.35*(.5+.5*sin(j*91+i))**3)
        const y0=y+(-15+sin(j*2.7)*7-abs(side)*1.3)*s
        put(x+side*31*s,y0,z+29+cos(j*8)*7,4,size*1.38,size*.91,j*.83,amount*.65,j*47)
      }
    }
    const airStart=k/16
    for(let b of shots[p.shot]){
      const t=f-b.start
      if(t<0||t>b.life)continue
      const cloud=b.kind===1
      const drag=b.jet?.062:.077
      const active=cloud?(1-exp(-t*drag))/drag:t/(1+(b.jet?.029:.014)*t)
      let y=b.y-b.vy*active+.5*b.gravity*active*active
      let x=b.x+b.vx*active
      let opacity=b.alpha*ramp(b.life,b.life*.52,t)
      if(cloud){
        const swell=t*.051
        opacity*=ramp(-.55,3.55,t)/(1+.96*swell*swell)
        const eddy=t*.153+b.salt
        x+=active*(sin(eddy)*1.54-.09*max(0,t-10))
        y+=active*cos(eddy)*1.58+.18*b.gravity*(t-active)**2
      }
      if(y>b.floor){
        const hit=(b.vy+sqrt(b.vy*b.vy+2*b.gravity*max(0,b.floor-b.y)))/b.gravity
        let delta=max(0,active-hit)
        y=b.floor-min(13,abs(sin(delta*.62))*b.radius)*exp(-.31*delta)
        x-=b.vx*delta*.7
        opacity*=exp(-delta*.21)
      }
      const r=cloud?b.radius*(.34+t*.049):b.radius
      let [u,v]=onScreen(f,x,y)
      // Integrate fast grains along the local trajectory during the shutter
      // interval. Keep the cross-section small and conserve their brightness.
      const dy=b.gravity*active-b.vy
      const speed=sqrt(b.vx*b.vx+dy*dy)
      const smear=cloud?0:min(speed*.079/(1+.014*t)**2,2.1*r)*ramp(0,8,b.floor-y)
      const spin=b.angle+t*b.spin,axis=atan2(dy,b.vx)
      const angle=cloud?spin:axis+.5*ramp(r*.62,0,smear)*sin((spin-axis)*2)
      const radius=r+smear
      const stretch=b.jet&&cloud?1.64-.6*ramp(6,23,t):1
      put(u,v,b.z+t*b.vz,b.kind,radius*zoom*stretch,r*zoom*(cloud?.85/stretch:.73),angle,
        opacity*sqrt(r/radius),b.salt,t,b.z*.002)
    }
    glitter(f,p,matrix,put)
    if(!p.shot)for(let b of breaths){
      const age=f-b.f
      if(age<0||age>40)continue
      const a=b.a*ramp(0,3,age)*ramp(30,8,age)
      const r=b.size*(.27+age*.041)
      const roll=.28*age+.13*b.salt+.43*b.f
      const x=b.x+(b.speed*age+.87*age*sin(roll))/(1+age*.024)
      const y=b.y-age*b.rise*(1.72-.046*min(age,18))+.48*age*cos(roll)
      put(x,y,-103,2,r*1.08,r*.78,.023*age-.38,a,b.salt,age)
    }
    for(let [x,y,r,d,i] of motes){
      let u=((x+2430-f*(.24+d*.87)+pan)%2180)-133
      let v=y+sin(f*.018+i)*12+f*d*.046
      let a=ramp(.43,1,d)*(.21+.21*sin(i+f*.08))
      if(v<660&&u>1000)a*=1.33
      put(u,v,-317,6,r*(1.6+1.6*d),r,d*-.5,a,i)
    }
    const cloudStart=k/16
    if(last<vertices.length){
      vertices.copyWithin(k,last)
      k+=vertices.length-last
    }
    const l=max(0,Math.floor(left)),t=max(0,Math.floor(top))
    const bounds=k===cloudStart*16?[0,0,0,0]:[l,t,min(1920,Math.ceil(right))-l,min(1080,Math.ceil(bottom))-t]
    return {vertices:vertices.subarray(0,k),behind,contactStart,airStart,cloudStart,bounds,count:k/16}
  }
}
