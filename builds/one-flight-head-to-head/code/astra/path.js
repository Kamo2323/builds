import * as T from 'three'
export const {sin,cos,abs,min,max,PI,sqrt,exp,pow,atan2,atan}=Math
export const V=(...a)=>new T.Vector3(...a), mix=(a,b,u)=>a+(b-a)*u,cl=x=>max(0,min(1,x)),S=(a,b,x)=>{let r=cl((x-a)/(b-a));return r*r*(3-2*r)}
export const rnd=(s=90)=>()=>((s=Math.imul(s,1664525)+1013904223>>>0)/4294967296)
export const TAU=PI*2
export function track(keys,t,i=1){
 const last=keys.length-1
 let j=0
 if(t<=keys[0][0])return keys[0][i]
 if(t>=keys[last][0])return keys[last][i]
 while(keys[j+1][0]<t)j++
 let a=keys[max(0,j-1)], b=keys[j],c=keys[j+1],d=keys[min(j+2,last)],l=c[0]-b[0],x=(t-b[0])/l
 let r=(c[i]-a[i])/(c[0]-a[0])*l, q=(d[i]-b[i])/(d[0]-b[0])*l
 return mix(b[i],c[i],x*x*(3-2*x))+x*(1-x)*((1-x)*r-x*q)
}
export const top=106,lip=202,arch=438
export function X(s){return track([[-180,-78],[40,-78],[96,-76],[143,-61],[198,-26],[238,2],[275,18],[312,21],[358,12],[401,3],[438,0],[530,0]],s)+13*sin((s-50)/65)+5.5*sin((s+43)/49)+14*sin((s-140)/122)}
export const width=(s)=>15.7+1.1*sin(s*.067)+1.7*cos(.104*s)-3.4*S(84,156,s)+1.8*S(178,205,s)
export const river=(s)=>top
export function Y(t){
 return 5.4+top*(1-S(3.81,7.23,t)) + track([[-1,1],[0,.1],[1.2,-1.7],[2.5,.2],[3.43,-.44],[4,2.4],[4.6,2.9],[5.3,1],[6.7,1.5],[7.7,6],[8.6,3],[9.8,-1.3],[10.9,1],[12,7],[13.2,15],[14.5,13],[15.9,.9],[17,-1],[18,4],[20.7,25]],t)+.19*sin(t*4.4)
}
export const speed=55
export function flight(t){return V(X(t*speed)+.7*sin(t*2.15),Y(t),-speed*t)}
// Where the helicopter is and how it leans at any moment. The camera is in camera.js.
export function craft(t,heli){
 const p=flight(t),v=flight(t+.12).sub(flight(t-.12)).multiplyScalar(1/.24)
 const accel=flight(t+.4).add(flight(t-.4)).addScaledVector(p,-2).multiplyScalar(1/.16)
 let yaw=-atan2(v.x,-v.z),pitch=atan(v.y/Math.hypot(v.x,v.z)), bank=-.47*atan(accel.x/11)
 heli.position.copy(p)
 heli.rotation.set(.46*pitch-.083+.014*sin(t*3.2),yaw+.023*sin(3.1*t),bank+.013*sin(4*t),'YXZ')
 return {p,bank,pitch,yaw}
}
