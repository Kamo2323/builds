import {T,V,U,curve,pi,center,road,sin,cos,sm,mix,clamp,abs,exp,min,max} from './base.js'
const frames=[
 // s, azimuth, elevation, focal length in terms of vertical angle, distance, bias X, bias Y, roll
 [0,29,10.5,32,8.78,.41,.602,-1.25],
 [1.32,14,7,33,7.48,.446,.605,.55],
 [2.67,3.2,11,37,6.83,.511,.606,1.3],
 [4,-1.7,14,36,7.11,.422,.609,-.8],
 [5.31,-31,19.5,35,10.05,.37,.612,-1.52],
 [6.41,-18,8.3,36,8.55,.445,.657,.8],
 [7.6,1.3,6,37,6.92,.5,.677,.4],
 [8,2.1,7.2,36,7.08,.503,.613,.23],
 [9.56,13,10.3,32,8.39,.551,.613,1.86],
 [10.78,8,16,33,8.9,.525,.638,.63],
 [12,-1,12,36,7.16,.495,.60,-.44],
 [13.66,-24,5.1,34,7.88,.43,.634,-1.34],
 [14.76,-13,8,35,8.06,.464,.635,-.44],
 [16,0,8.48,36,7.15,.501,.596,0],
 [16.6,3,7,36,7.67,.506,.672,.15],
 [18.38,1.8,6.85,39,14.4,.51,.734,0],
 [20,-1.3,8.84,42,28,.502,.764,0]
]
export function pose(t,camera,car){
 const s=20*t,p=center(s),dir=center(s+1.14).sub(center(s-1.14)).normalize()
 const yaw=Math.atan2(-dir.x,-dir.z),pitch=Math.asin(dir.y)
 let [a,e,f,d,x,y,z]=curve(frames,t)
 const rad=pi/180
 a=(a+.16*sin(t*4.18))*rad+yaw;e=e*rad+pitch
 camera.fov=f;camera.updateProjectionMatrix()
 const aim=p.clone().add(V(0,.655,0))
 const dirCam=V(sin(a)*cos(e),sin(e),cos(a)*cos(e))
 camera.position.copy(aim).addScaledVector(dirCam,d)
 camera.position.y+=.012*sin(t*5)+.003*cos(t*18.6)
 camera.lookAt(aim)
 const u=Math.tan(f*rad*.5)
 camera.rotateY(Math.atan(2*(x-.5)*u*camera.aspect))
 camera.rotateX(Math.atan(2*(y-.5)*u))
 camera.rotateZ(z*rad+.00057*sin(t*11.3))
 camera.updateMatrixWorld()
 if(!car)return
 U.autoPos.value.copy(p);U.forward.value.copy(dir)
 const {root,body,wheels}=car
 root.position.copy(p)
 root.rotation.set(pitch,yaw,0,'YXZ')
 body.position.y=sin(t*12.01)*.004+cos(t*17)*.002+sin(t*33.3)*.00075
 body.rotation.z=.007*(center(s+3).x-2*p.x+center(s-3).x)*5+.002*sin(6.7*t)
 body.rotation.x=.002*cos(t*8)+.001*sin(t*31)
 wheels.forEach(w=>{w.rotation.x=-s/.326})
 root.updateMatrixWorld(true)
 const box=new T.Box3()
 for(let Z of [-2.075,-1.57,-1,0,1.08,1.86,2.11])for(let sign of [-1,1])for(let y of [.25,.74]){
  box.expandByPoint(root.localToWorld(V(sign*(Z>2?.69:.845),y,Z)).project(camera))
 }
 return [box.getSize(V()).x*.5,box.getCenter(V()).x*.5+.5,box.getCenter(V()).y*-.5+.5].map(x=>+x.toFixed(3))
}
export function season(t){
 let su=sm(2.73,4.13,t)*sm(8.13,6.55,t),au=sm(6.8,8.49,t)*sm(12.54,10.65,t),wi=sm(10.55,12.42,t),ni=sm(14.03,16.75,t)
 const fade=(a,b,c,d,e)=>V(...a).lerp(V(...b),su).lerp(V(...c),au).lerp(V(...d),wi).lerp(V(...e),ni)
 const flash=Array.from([16.56,17.4,18.05,18.7,19.24,19.55],k=>exp(-(((t-k)/.245)**2))).reduce((a,b)=>a+b,0)
 const values={time:t,summer:su,fall:au,cold:wi,night:ni,flash,
 beam:clamp(sm(6.75,7.53,t)*.32+.68*wi),dust:1-su*.89,water:exp(-(((t-7.92)/.52)**2)),
 sun:fade([.325,.237,-.92],[.72,.81,-.32],[-.61,.39,-.71],[.12,.46,-.84],[.45,.78,-.32]).normalize(),
 solar:fade([2.5,1.81,1.14],[1.72,1.59,1.34],[2.53,1.14,.42],[.132,.174,.26],[.016,.031,.072]).addScaledVector(V(.23,.095,.044),flash),
 dome:fade([.408,.479,.561],[.397,.498,.62],[.25,.25,.3],[.102,.198,.348],[.024,.045,.099]).addScaledVector(V(.09,.052,.025),flash),
 mist:fade([.83,.744,.712],[.54,.74,1.04],[.697,.384,.198],[.138,.231,.398],[.019,.038,.085])}
 for(let k in values)U[k].value=values[k]
}
