import {pose} from './motion.mjs'
import {seed,mix,ma,clamp,sin,cos,ramp,max,hypot,exp} from './math.mjs'

// A deposit is a patch in the original coat, shared by adjacent follicles.
// A few grains sit above the fur tips and inherit their motion on release.
export function snowOnFur(){
  const R=seed(78541),grains=[]
  function load(name,u,a,bone,root,N,hair){
    const face=name==='skull',ear=name.startsWith('ear'),tail=name==='brush'
    const neck=name==='neck',back=name==='coat',leg=name.startsWith('leg')
    if(!face&&!ear&&!tail&&!neck&&!back&&!leg)return 0
    const [x,y]=root
    let amount
    if(face){
      // Eyes, lips and the warm nose shed snow almost at once.
      amount=ramp(9,24,y)*ramp(69,34,x)*.97+.39*ramp(18,1,y)*ramp(23,1,x)
      amount+=.72*ramp(46,66,x)*ramp(101,79,x)*ramp(-17,-2,y)
    }else if(ear)amount=.69*ramp(1,.48,u)
    else if(back)amount=(.35+.72*ramp(.22,.91,u))*ramp(-.59,.63,N[1])
    else if(neck)amount=.88*ramp(-.81,.69,N[1])+.11
    else if(tail)amount=.17*ramp(-.04,.7,N[1])
    else amount=.21+.24*ramp(.53,.98,u)
    if(amount<.01)return 0
    const t=u*(back||tail?31:17)
    const w=sin(a*8-t*1.65)+.39*sin(a*22+t*4)
    const patch=.44*sin(t*2.35+sin(a*7)+w)+.28*cos(t*4.65+a*14)+.28*sin(t*7+a*33-w)
    const fine=.54*sin(t*13-a*36)+.46*cos(a*79+t*9)
    const frost=clamp(amount*(.51+.7*patch+.23*fine)+R()*.23-.15)
    if(frost>.05&&R()<.068*frost){
      const reach=.71+.34*R()
      const offset=ma(ma(root,hair,reach),N,1.1+R()*2)
      const size=(.85+R()**4.5*3.92)*(.59+.63*frost)*(face||ear?.73:1)
      const delay=face||ear?0:neck?2:tail?10:4+4*(1-u)
      const shed=Math.round(325+delay+13*R()**1.5)
      grains.push({bone,offset,length:reach*hypot(...hair),size,shed,salt:R()*85,spin:R()-.5})
    }
    return -frost
  }
  return {load,grains}
}

// Bones store translation first followed by the three axes of the moving frame.
function location(p,m,g){
  let index=Math.floor(g.bone),a=g.bone-index,k=index*16
  const [x,y,z]=g.offset
  const read=i=>m[i]+x*m[i+4]+y*m[i+8]+z*m[i+12]
  const at=i=>mix(read(k+i),read(k+16+i),a)+g.length*mix(m[k+3+4*i],m[k+19+4*i],a)
  const X=at(0),Y=at(1),Z=at(2)
  return [p.x+p.s*X,p.g+p.s*(Z*p.elevation-Y),Z+Y*p.elevation,Y]
}

export function grainMotion(model){
  const frames=new Map(),R=seed(160)
  function state(f){
    if(!frames.has(f)){
      let p=pose(f)
      frames.set(f,[p,model.matrices(p,f).slice()])
    }
    return frames.get(f)
  }
  for(const g of model.grains){
    const [x,y,z]=location(...state(g.shed),g)
    const [u,v,w]=location(...state(g.shed-1),g)
    const vx=clamp((x-u)*.74,-20,20)+R()*13-9
    const vy=clamp((y-v)*.59,-19,7)-R()*14-2
    const vz=clamp((z-w)*.85,-23,23)+R()*9-3
    Object.assign(g,{x,y,z,vx,vy,vz,drag:.012+R()*.021,fall:.51+R()*.36})
  }
  // Powder carried up by the dive breaks away in small groups along the
  // near flank. Follow an actual tuft until the cluster begins to slip.
  const clumps=[]
  const pick=seed(9873)
  for(let i=0;i<17;i++){
    const release=238+Math.round(i*1.67+pick()*2)
    const u=1264+pick()*133,v=798+pick()*103
    let best=Infinity,anchor
    for(let n=0;n<293;n++){
      const g=model.grains[Math.floor(pick()*model.grains.length)]
      const [x,y,z]=location(...state(release),g)
      const error=(x-u)**2+(y-v)**2+5*max(0,93-z)**2
      if(error<best){best=error;anchor=g}
    }
    const [x,y,z]=location(...state(release),anchor)
    const floor=976+pick()*21,fall=.43+pick()*.29,drift=pick()*6-3.1
    const size=2.9+pick()**2*5.2
    const hit=Math.sqrt(max(0,(floor-y)/fall))
    const crumbs=Array.from({length:26},(_,j)=>{
      const r=pick(),a=6.283*pick()
      return {dx:r*cos(a),dy:r*sin(a),d:.29+pick()*.85,
        radius:j===0?1:j<5?.31+.24*pick():.085+pick()**2*.235,salt:pick()*31}
    })
    clumps.push({release,anchor,x,y,z,floor,fall,drift,size,hit,crumbs})
  }
  function slide(f,p,m,put){
    for(const c of clumps){
      const t=f-c.release
      if(t< -7||t>c.hit+9)continue
      const [x,y,z]=t<=0?location(p,m,c.anchor):[c.x,c.y,c.z]
      const age=max(0,t),flight=Math.min(age,c.hit),rest=age-flight
      const turn=age*.21*c.drift
      const opacity=ramp(-7,-3,t)*ramp(9,3,rest)
      const u=x+c.drift*flight+max(0,age-8)*.55
      const v=y+flight*flight*c.fall
      const depth=z+3+flight*3.1
      for(const q of c.crumbs){
        const r=c.size*(1+max(0,flight-3)*.061)+rest*2.7
        const dx=c.size*(cos(turn)*q.dx-sin(turn)*q.dy)
        const dy=c.size*(sin(turn)*q.dx+cos(turn)*q.dy)
        const scatter=(1-q.radius)*(r-c.size)
        const h=dy+q.dy*scatter-.29*flight*flight*(1-q.radius)*q.d
        const b=Math.min(c.floor+q.dy*6,v+h+rest*rest*.54)
        const size=c.size*q.radius
        put(u+dx+q.dx*scatter,b,depth+q.dx*3,7,size*1.27,size*.89,
          turn+q.salt,opacity,q.salt,age)
      }
      if(age>2){
        put(u,v-8,depth,1,c.size*2.9+age,c.size*3.3+age*1.4,
          turn*.16,.18*opacity,c.size*4,age)
      }
    }
  }
  return (f,p,m,put)=>{
    if(f<224||f>379)return
    if(f>=231&&f<275)slide(f,p,m,put)
    for(const g of model.grains){
      const t=f-g.shed
      let x,y,z,h,opacity=.96,rot=g.salt
      if(t<=0){
        ;[x,y,z,h]=location(p,m,g)
        if(h<4)continue
        opacity*=ramp(224,233+g.salt*.14,f)*ramp(4,17,h)
      }else{
        const u=(1-exp(-t*g.drag))/g.drag
        x=g.x+g.vx*u
        y=g.y+g.vy*u+g.fall*t*t
        z=g.z+g.vz*u
        if(y>818||t>34)continue
        opacity*=ramp(818,791,y)*ramp(34,20,t)
        rot+=t*g.spin
      }
      const size=g.size*p.s
      put(x,y,z+1.4,7,size,size*.8,rot,opacity,g.salt,max(0,t))
      if(size>1.46){
        // A thin fringe of ice crystals disperses sooner than the core.
        const free=max(0,t)
        for(let i=0;i<5;i++){
          const a=g.salt+i*2.16
          const d=(.51+.36*cos(a*9))*size+free*(.42+.69*(1+sin(a*8)))
          const scale=(.26+.1*sin(a*22))*size
          put(x+cos(a)*d,y+sin(a)*d-free*.94,z+1.6+i*.54,7,scale*1.54,scale,
            a,opacity*.83*ramp(26,12,free),a,free)
        }
      }
    }
  }
}
