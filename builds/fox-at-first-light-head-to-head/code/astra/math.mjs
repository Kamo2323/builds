export const {min,max,sqrt,sin,cos,abs,exp,pow,PI,floor,ceil,round,hypot,atan2}=Math
export const rad=PI/180,clamp=(a,b=0,c=1)=>max(b,min(c,a)), mix=(a,b,u)=>a+(b-a)*u
export function ramp(a,b,x){const t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
export const add=([x,y,z],[a,b,c])=>[x+a,y+b,z+c], sub=([x,y,z],[a,b,c])=>[x-a,y-b,z-c]
export const times=([x,y,z],k)=>[x*k,y*k,z*k],dot=([x,y,z],[a,b,c])=>x*a+y*b+z*c
export const ma=(a,b,k)=>[a[0]+b[0]*k,a[1]+b[1]*k,a[2]+b[2]*k]
export const lerp=(a,b,k)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)]
export const cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a]
export const unit=a=>times(a,1/max(1e-8,sqrt(dot(a,a))))
export function seed(i){return ()=>{i=Math.imul(1664525,i)+1013904223|0;return (i>>>0)/4294967296}}
export function sample(frames,x,limit=false){
  const n=frames.length
  if(x<=frames[0][0])return frames[0].slice(1)
  if(x>=frames[n-1][0])return frames[n-1].slice(1)
  let i=0
  while(i<n-2&&x>frames[i+1][0])i++
  let a=frames[max(0,i-1)],b=frames[i],c=frames[i+1],d=frames[min(n-1,i+2)]
  let span=c[0]-b[0],t=(x-b[0])/span,r=t*t*(3-2*t),out=[]
  for(let j=1;j<b.length;j++){
    let left=(c[j]-a[j])*span/(c[0]-a[0]),right=(d[j]-b[j])*span/(d[0]-b[0])
    if(limit){
      if((b[j]-a[j])*(c[j]-b[j])<=0)left=0
      if((d[j]-c[j])*(c[j]-b[j])<=0)right=0
      const m=3*abs(c[j]-b[j])
      left=clamp(left,-m,m);right=clamp(right,-m,m)
    }
    out.push(mix(b[j],c[j],r)+t*(1-t)*((1-t)*left-t*right))
  }
  return out
}
export function curve(points){
  const path=points.map((p,i)=>[i/(points.length-1),...p])
  return t=>sample(path,t)
}
export function basis(o,yaw=0,pitch=0,roll=0){
  let x=[cos(yaw)*cos(pitch),sin(pitch),sin(yaw)*cos(pitch)]
  let z=[-sin(yaw),0,cos(yaw)],y=cross(z,x)
  return [o,x,add(times(y,cos(roll)),times(z,sin(roll))),sub(times(z,cos(roll)),times(y,sin(roll)))]
}
export function along(o,tan,side=[0,0,1]){
  let x=unit(tan),y=unit(cross(side,x))
  return [o,x,y,cross(x,y)]
}
export const vector=(b,p)=>ma(ma(times(b[1],p[0]),b[2],p[1]),b[3],p[2])
export const point=(b,p)=>add(b[0],vector(b,p))
export const compose=(a,b)=>[point(a,b[0]),vector(a,b[1]),vector(a,b[2]),vector(a,b[3])]
