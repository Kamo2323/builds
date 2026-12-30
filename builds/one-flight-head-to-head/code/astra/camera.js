// The chase camera: one smooth curve through a list of marks.
import {craft,track,V,PI,sin,cos} from './path.js'
const degree=PI/180
// seconds, bearing from tail, elevation, range in metres, screen x and y
// in percent, camera roll and vertical angle of view in degrees
const marks=[
 [-.7,55,10,26,31,51,-2,40],
 [0,45.5,12.4,25.44,33.9,55.8,-1.3,39.7],
 [.76,32,12.9,24.7,35.6,56.9,1.3,38.2],
 [1.52,14.6,12.5,24.2,39,62.6,3.8,36.8],
 [2.12,4,9.3,25.9,43.5,62.2,2.1,36.5],
 [2.59,-8.3,4.7,27.1,50.2,59.1,.2,35.6],
 [3.04,-10.7,1.9,26.8,56.1,56.5,-1.3,34.2],
 [3.49,-8.3,.65,26.9,57.5,53.7,-1.2,33.8],
 [3.76,-7.5,2.1,27.1,56.9,55.4,-1.6,36.5],
 [4.03,-14.9,10.4,23.8,54.8,60.9,-4.7,45.3],
 [4.26,-16.5,22.4,21.9,51.9,62.4,-6.5,46.4],
 [4.68,5.6,32.6,22.4,52.2,59,-5.7,44.9],
 [5.06,29.3,35,25.9,45.1,54.8,-1,44.7],
 [5.54,57.6,29.8,28.6,37,48.7,4.3,38.2],
 [5.92,53.9,16.9,26.9,38.3,46.6,5.7,35.7],
 [6.41,33.4,6.2,23.7,50.2,50.2,4.4,33.9],
 [6.94,8.2,1.6,23.6,56.7,56.1,2.6,34.7],
 [7.6,-12.3,3,26.4,61.3,55.4,-.7,38.1],
 [8.03,-11.8,4.2,28.4,61,51,-1,37.5],
 [8.56,-.5,6.2,26.9,55.9,57.3,-1.5,36.2],
 [9.18,-15,11.3,24.2,48.6,61.6,-1.7,34.2],
 [9.87,-28,8.6,24.3,47.4,60,-4.2,35.8],
 [10.33,-22.9,4.3,26.6,52.8,56.8,-4.1,35.4],
 [10.87,-3.3,1.7,27.6,54.4,51.3,-1.3,33.5],
 [11.53,20.3,6.2,28.5,46.1,56.4,2.4,34.2],
 [11.98,17.1,9.1,30.2,39.8,64.7,4.7,37.4],
 [12.65,4.5,7.2,26.9,41.4,69.3,2.3,40.5],
 [13.32,-5.5,1.7,24,44.7,62.6,.6,40.8],
 [13.87,-8.3,-.6,25.6,45.9,64.3,-.1,38.6],
 [14.32,2.2,4.1,27.2,43.6,66.1,-.8,36.8],
 [14.92,26.7,12.5,29.1,38.2,60.6,-3.6,35.7],
 [15.32,19.5,14.1,30.4,45.1,56.9,-2.8,35.9],
 [15.94,-8.4,5.1,32.3,60.4,67.1,1.3,36.4],
 [16.4,-11.9,4.15,32.7,62.4,68.3,2.4,37.4],
 [16.94,-5.7,3.8,33.7,57,69.3,1.5,38.2],
 [17.58,-4,4.1,39.8,45.4,72.7,-.6,37.8],
 [18.2,-4.6,7.1,52.5,43.5,73.4,-1.7,38.8],
 [18.9,-5,13.8,74,43.3,73.5,-1.2,41.5],
 [19.54,-3.5,17.5,102,40.5,75.2,-.4,44.8],
 [20.1,-.8,20.8,122,41.5,76.8,.15,46.1],
 [20.7,1.4,23.2,142,42,78,.25,47.3]
]
// Filter key tangents in time, so arrival and release are continuous even
// at the two closely spaced marks which describe the drop over the lip.
function operator(t,i){
 const step=.029
 let sum=0
 for(let k=-5;k<=5;k++)sum+=track(marks,t+k*step,i)*Math.exp(-k*k/7.6)
 return sum/weight
}
const weight=Array.from({length:11},(_,i)=>Math.exp(-((i-5)**2)/7.6)).reduce((a,b)=>a+b)
export function pose(t,camera,heli){
 const state=craft(t,heli)
 const a=i=>operator(t,i)
 const angle=state.yaw+a(1)*degree,el=a(2)*degree,d=a(3)
 camera.position.copy(state.p).addScaledVector(V(sin(angle)*cos(el),sin(el),cos(angle)*cos(el)),d)
 camera.fov=a(7)
 camera.updateProjectionMatrix()
 const h=2*Math.tan(camera.fov*degree*.5)
 const x=a(4)*.01+.0021*sin(t*4.15+.81)+.0012*sin(t*6.92)
 const y=a(5)*.01+.0025*sin(t*3.48)+.0011*sin(t*7.43+.64)
 const tilt=Math.atan(h*(y-.5))
 camera.lookAt(state.p)
 camera.rotateZ(a(6)*degree+.0018*sin(5.43*t))
 camera.rotateY(Math.atan(h*camera.aspect*(x-.5)*cos(tilt)))
 camera.rotateX(tilt)
 camera.updateMatrixWorld()
 return {...state,d}
}
