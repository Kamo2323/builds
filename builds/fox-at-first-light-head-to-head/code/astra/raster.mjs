import fs from 'node:fs'
import {deflateSync, crc32} from 'node:zlib'
export const {min,max,sqrt,sin,cos,abs,exp,pow,PI,floor,ceil,round,hypot}=Math
export const clamp=(a,b=0,c=1)=>max(b,min(c,a)), mix=(a,b,u)=>a+(b-a)*u
export function ramp(a,b,x){const t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
export function grad(a,b,u){return [mix(a[0],b[0],u),mix(a[1],b[1],u),mix(a[2],b[2],u)]}
export function plus(a,b,t=1){return [a[0]+b[0]*t,a[1]+b[1]*t,a[2]+b[2]*t]}
export function tint(a,b){return [a[0]*b,a[1]*b,a[2]*b]}
export function offset(a,b){return [a[0]+b,a[1]+b,a[2]+b]}
export function seed(i){return ()=>{i=Math.imul(1664525,i)+1013904223|0;return (i>>>0)/4294967296}}
let r=seed(4567)
const lut=Float32Array.from({length:1024*1024},()=>r()*2-1)
export function noise(x,y){
  let i=floor(x),j=floor(y)
  x-=i;y-=j;x*=x*(3-2*x);y*=y*(3-2*y)
  const k=(i+j*1171)&1048575
  return mix(mix(lut[k],lut[k+1&1048575],x),mix(lut[k+1171&1048575],lut[k+1172&1048575],x),y)
}
export function fractal(x,y,n=5,a=.51){
  let u=0,v=1
  for(let i=0;i<n;i++){
    u+=noise(x,y)*v;v*=a
    const t=x*1.89+y*.82+45.1
    y=y*1.89-x*.82-57.3;x=t
  }
  return u
}
function chunk(name,data){
  let b=Buffer.alloc(data.length+12)
  b.writeUInt32BE(data.length);b.write(name,4);b.set(data,8)
  b.writeUInt32BE(crc32(b.subarray(4,b.length-4)),b.length-4)
  return b
}
export function png(file,w,h,p,components=3){
  let info=Buffer.alloc(13)
  info.writeUInt32BE(w);info.writeUInt32BE(h,4);info[8]=8;info[9]=components===3?2:6
  const lines=Buffer.alloc(h*(components*w+1))
  for(let y=0;y<h;y++){
    let j=y*(components*w+1)
    lines[j++]=1
    for(let i=0;i<w*components;i++){
      const k=y*w*components+i
      lines[j++]=clamp(round(p[k]),0,255)-(i<components?0:clamp(round(p[k-components]),0,255))
    }
  }
  fs.writeFileSync(file,Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',info),chunk('IDAT',deflateSync(lines,{level:3})),chunk('IEND',Buffer.alloc(0))]))
}
export class Plate{
  constructor(w=2560,h=1200,s=1.25){
    this.s=s;this.w=w*s;this.h=h*s;this.p=new Float32Array(this.w*this.h*3)
  }
  pixel(i,c,a=1){
    const p=this.p
    p[i]+=(c[0]-p[i])*a;p[i+1]+=(c[1]-p[i+1])*a;p[i+2]+=(c[2]-p[i+2])*a
  }
  at(x,y,c,a=1){
    let u=round((x+320)*this.s),v=round((y+60)*this.s)
    if(u>=0&&u<this.w&&v>=0&&v<this.h)this.pixel(3*(u+v*this.w),c,a)
  }
  line(x,y,X,Y,r,t,c,a=1){
    const s=this.s,w=this.w,h=this.h
    x=(x+320)*s;X=(X+320)*s;y=(y+60)*s;Y=(Y+60)*s
    r*=s;t*=s
    const dx=X-x,dy=Y-y,d2=dx*dx+dy*dy,inv=1/max(.0001,d2),b=max(r,t)+1
    let j0=max(0,floor(min(y,Y)-b)),j1=min(h-1,ceil(max(y,Y)+b))
    for(let j=j0;j<=j1;j++){
      const yy=j-y,k=abs(dy)>.001?x+dx*yy/dy:x,ww=abs(dy)>.001?b*(1+abs(dx/dy)):abs(dx)+b
      let i0=max(0,ceil(max(min(x,X)-b,k-ww))),i1=min(w-1,floor(min(max(x,X)+b,k+ww)))
      for(let i=i0;i<=i1;i++){
        const xx=i-x,f=clamp((xx*dx+yy*dy)*inv),u=xx-dx*f,v=yy-dy*f
        const cov=clamp(mix(r,t,f)+.56-sqrt(u*u+v*v))*min(1,mix(r,t,f)*2)
        if(cov>0)this.pixel(3*(j*w+i),c,cov*a)
      }
    }
  }
  oval(x,y,r,t,c,a=1,soft=.08){
    const s=this.s,w=this.w
    x=(x+320)*s;y=(y+60)*s;r*=s;t*=s
    const blend=max(soft,.7/min(r,t))
    for(let j=max(0,ceil(y-t));j<=min(this.h-1,y+t);j++){
      const v=(j-y)/t,e=r*sqrt(max(0,1-v*v))
      for(let i=max(0,ceil(x-e));i<=min(w-1,x+e);i++){
        const u=(i-x)/r,m=clamp((1-u*u-v*v)/blend)
        this.pixel(3*(j*w+i),c,a*m*m*(3-2*m))
      }
    }
  }
  blur(rad,bottom=1140){
    this.filter(this.p,3,rad,bottom)
  }
  filter(p,channels,rad,bottom){
    const w=this.w,h=min(this.h,round((60+bottom)*this.s)),q=new Float32Array(w*h*channels)
    const r=round(rad*this.s),inv=1/(2*r+1),stride=w*channels
    if(!r)return
    for(let n=0;n<3;n++){
      for(let j=0;j<h;j++) for(let c=0;c<channels;c++){
        const j0=j*stride+c
        let v=p[j0]*(r+1)
        for(let l=1;l<=r;l++)v+=p[j0+l*channels]
        for(let i=0;i<w;i++){
          q[j0+i*channels]=v*inv
          v+=p[j0+min(w-1,i+r+1)*channels]-p[j0+max(0,i-r)*channels]
        }
      }
      for(let i=0;i<stride;i++){
        let v=q[i]*(r+1)
        for(let l=1;l<=r;l++)v+=q[i+l*stride]
        for(let j=0;j<h;j++){
          p[i+j*stride]=v*inv
          v+=q[i+min(h-1,j+r+1)*stride]-q[i+max(0,j-r)*stride]
        }
      }
    }
  }
  save(name){png('maps/'+name+'.png',this.w,this.h,this.p)}
}

// Keep coverage separate so a branch never picks up the color of a tree
// behind it. Filtering takes place before division by coverage.
export class Layer extends Plate{
  constructor(height=800,scale=1.25){
    super(2560,height,scale)
    this.cover=new Float32Array(this.w*this.h)
  }
  pixel(i,c,a=1){
    const k=i/3
    this.cover[k]+=(1-this.cover[k])*a
    super.pixel(i,c,a)
  }
  wash(i,c,a){
    const t=this.cover[i/3]
    for(let j=0;j<3;j++)this.p[i+j]=mix(this.p[i+j],c[j]*t,a)
  }
  blur(rad,bottom=1140){
    super.blur(rad,bottom)
    this.filter(this.cover,1,rad,bottom)
  }
  save(name){
    if(!this.p.every(Number.isFinite)||!this.cover.every(Number.isFinite))throw Error('Nonfinite pixel in '+name)
    const out=new Uint8ClampedArray(this.w*this.h*4)
    for(let i=0;i<this.cover.length;i++){
      const a=this.cover[i]
      if(a<.5/255)continue
      for(let j=0;j<3;j++)out[i*4+j]=this.p[i*3+j]/a
      out[i*4+3]=255*a
    }
    png('maps/'+name+'.png',this.w,this.h,out,4)
  }
}
