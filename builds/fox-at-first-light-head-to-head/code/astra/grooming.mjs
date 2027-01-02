import {pose} from './motion.mjs'
import {sin,cos,hypot,clamp,mix} from './math.mjs'

// Solve a damped spring at the root of each patch of long fur. Work in
// model units so changing the distance of the camera cannot stir the coat.
// Reset the integration at cuts. A seek samples exactly the same state as play.
export function grooming(){
  const table=[]
  let last,velocity,tip,speed,shot
  for(let f=0;f<=628;f++){
    const p=pose(f)
    const points=[...p.tail,p.hip,p.spine,p.shoulder,p.head,p.nose]
    if(p.shot!==shot){
      last=points
      velocity=points.map(()=>[0,0,0])
      tip=points.map(()=>[0,0,0])
      speed=points.map(()=>[0,0,0])
      shot=p.shot
    }
    const dt=p.s
    for(let i=0;i<points.length;i++){
      const q=points[i],v=velocity[i],d=tip[i],u=speed[i]
      const wind=sin(f*.097+q[0]*.013)+.46*cos(f*.145+q[1]*.031)
      const agitation=[-.53-.25*wind,.31*wind,.21*wind]
      for(let j=0;j<3;j++){
        const next=(q[j]-last[i][j])/dt
        const accel=clamp(next-v[j],-28,28)
        const impulse=agitation[j]-.055*next-.159*accel
        u[j]=.69*u[j]+.29*(impulse-d[j])
        d[j]=clamp(d[j]+u[j],-5.3,5.3)
        v[j]=next
      }
    }
    table[f]=tip.map(a=>a.map(v=>v/30))
    last=points
  }
  return (f,name,t,m,k)=>{
    const data=table[f]
    let index,weight=1
    if(name==='brush')index=t*4
    else if(name==='coat')index=5+clamp(t*2.83-.39,0,2)
    else if(name==='neck')index=7+t
    else if(name==='skull'||name.startsWith('ear')){
      index=8.5
      weight=.52
    }else return
    const a=Math.floor(index)
    for(let i=0;i<3;i++)m[k+i*4+3]=weight*mix(data[a][i],data[a+1][i],index-a)
  }
}
