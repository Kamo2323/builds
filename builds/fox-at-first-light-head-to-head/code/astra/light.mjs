import {min,max,sqrt,sin,cos,abs,exp,pow,PI,floor,ceil,round,hypot,clamp,mix,ramp,grad,tint,plus,offset,seed,noise,fractal,png} from './raster.mjs'
const W=641,H=241,step=4,baseY=310
function relief(x,y,wide){
  let k=wide?179:1
  const d=ramp(490,1150,y)
  const wind=fractal(x/290,y/109+k,4)*24
  let z=y+.107*x+wind
  let field=fractal(x/286+k,y/108,4,.37)*18
  let hill=abs(fractal(x/235,z/33+k,5,.44))
  return field*(.48+.38*d)+wind*.29+(hill-1)*(-3-2*d)+noise(x/560,y/136)*15
}
export const trunks={
  wood:[[104,540,49,.24],[237,560,39,.2],[326,562,17,.13],[1187,542,26,.17],[1875,604,96,-.31],[2062,610,47,-.4]],
  catch:[[61,547,74,.11],[248,532,43,-.14],[311,576,31,-.23],[507,521,18,.13],[1695,606,102,-.27],[1852,591,65,-.095],[2086,611,48,-.39]],
  range:[[1930,622,33,-.14],[2048,622,43,-.059],[2166,622,53,.022]]
}
function lighting(scene){
  const wide=scene==='range',R=seed(wide?664:16),tilt=wide?.32:.235
  const outside=wide?[[2460,710,51,0],[2570,793,105,0]]:[[2180,689,53,0],[2300,744,43,0],[2570,892,100,0]]
  const trees=[...trunks[scene],...outside]
  const terrain=new Float32Array(W*H)
  function bank(x,y){
    let h=0
    for(let [tx,ty,r] of trees){
      if(abs(x-tx)>r*4||abs(y-ty)>r*2)continue
      h+=r*.34*exp(-(((x-tx)/r)**2*.23+((y-ty)/r)**2*1.7))
    }
    return h
  }
  for(let j=0;j<H;j++)for(let i=0;i<W;i++){
    const x=i*step-320,y=j*step+baseY
    terrain[j*W+i]=relief(x,y,wide)+bank(x,y)
  }
  const altitude=(x,y)=>{
    let u=clamp((x+320)/step,0,W-1.01),v=clamp((y-baseY)/step,0,H-1.01),i=floor(u),j=floor(v)
    let k=i+j*W
    return mix(mix(terrain[k],terrain[k+1],u-i),mix(terrain[k+W],terrain[k+W+1],u-i),v-j)
  }
  function visibility(x,y,h){
    let a=1
    for(let [tx,ty,r] of trees){
      if(tx<x-r)continue
      const d=(tx-x),v=y-ty-d*.176
      const w=r*.31+max(d,0)*.013+3
      a*=ramp(-w,w,abs(v)+2*noise(x/74,ty*.14)-r*.48)
    }
    for(let t=12;t<280&&a>.03;t=t*1.38+4){
      const X=x+t,Y=y-t*.176
      a*=ramp(-4,3,h+.238*t-altitude(X,Y))
    }
    return a
  }
  // Diffuse path tracer. Coordinates use a horizontal XZ plane and positive Y up.
  function trace(x,y,z,nx,ny,nz,level){
    let a=2*PI*R(),r=sqrt(R()),h=sqrt(1-r*r)
    let u=r*cos(a),v=r*sin(a)
    const b=1/(1+abs(ny)),q=ny>=0?1:-1
    let dx=u*(1-nx*nx*b)-v*nx*nz*b+h*nx
    let dy=-q*(nx*u+nz*v)+ny*h
    let dz=v*(1-nz*nz*b)-u*nx*nz*b+h*nz
    return walk(x,y,z,dx,dy,dz,level)
  }
  function walk(x,y,z,dx,dy,dz,level){
    let dist=1e5,trunk=null
    for(let t of trees){
      const tx=t[0]+y*t[3]-x,tz=t[1]/tilt-z,u=dx-t[3]*dy
      const w=tx*u+tz*dz,m=u*u+dz*dz
      const det=w*w-m*(tx*tx+tz*tz-t[2]*t[2])
      if(w>0&&det>0){
        let near=(w-sqrt(det))/m
        if(near>1&&near<dist&&y+near*dy<1850&&y+near*dy>0){dist=near;trunk=t}
      }
    }
    if(dy<.36){
      for(let d=3;d<min(4800,dist);d=d*1.3+4){
        let X=x+d*dx,Z=z+d*dz,Y=y+d*dy,B=altitude(X,Z*tilt)
        if(Y<B){
          let gx=(altitude(X-6,Z*tilt)-altitude(X+6,Z*tilt))/12
          let gz=(altitude(X,(Z-6)*tilt)-altitude(X,(Z+6)*tilt))/12
          let m=1/sqrt(1+gx*gx+gz*gz)
          let direct=visibility(X,Z*tilt,B)*clamp((gx+.238-.58*gz)*m)*2.1
          const incoming=level<2?trace(X,B+1.6,Z,gx*m,m,gz*m,level+1):[.18,.27,.39]
          return plus(tint(incoming,.79),[1,.71,.37],direct)
        }
      }
    }
    if(trunk){
      let X=x+dist*dx,Z=z+dist*dz,Y=y+dist*dy
      let tx=(X-trunk[0]-Y*trunk[3])/trunk[2],tz=(Z-trunk[1]/tilt)/trunk[2]
      let ty=-tx*trunk[3],inv=1/sqrt(1+ty*ty)
      let warm=clamp((tx-tz*.55+ty*.34)*inv)
      let bounce=level<2?trace(X+tx*2,Y,Z+tz*2,tx*inv,ty*inv,tz*inv,level+1):[.16,.22,.33]
      return plus(tint(bounce,.46),[.69,.43,.21],warm)
    }
    let glow=pow(clamp((dx-.64*dz)*.84),10)
    return plus(grad([.39,.45,.57],[.11,.224,.44],clamp(dy)),[.44,.22,.065],glow)
  }
  return {trace,walk,trees,terrain,visibility,altitude,tilt}
}

// Sample incoming diffuse energy on the visible half of each trunk. The
// cylinder angle runs across the table and height above the snow runs down.
export function barkLight(scene){
  const {trace,tilt}=lighting(scene)
  const cols=32,rows=48,samples=112
  return (x,y,w,slope)=>{
    const table=new Float32Array((cols+1)*(rows+1)*3)
    for(let j=0;j<=rows;j++){
      const h=3+(y+60)*(j/rows)
      for(let i=0;i<=cols;i++){
        const a=PI*(i/cols-.5),u=sin(a),v=cos(a),inv=1/sqrt(1+(u*slope)**2)
        const X=x+h*slope+(w+3)*u,Z=y/tilt+(w+3)*v
        let sum=[0,0,0]
        for(let l=0;l<samples;l++){
          sum=plus(sum,trace(X,h,Z,u*inv,-u*slope*inv,v*inv,0),1/samples)
        }
        table.set(sum,3*(i+(cols+1)*j))
      }
    }
    return (q,v)=>{
      const a=clamp((Math.asin(q)/PI+.5)*cols,0,cols-.001)
      const b=clamp((y-v)*rows/(y+60),0,rows-.001)
      const i=floor(a),j=floor(b),k=3*(i+j*(cols+1)),off=3*(cols+1)
      let c=[]
      for(let l=k;l<k+3;l++){
        const r=mix(table[l],table[l+3],a-i),s=mix(table[l+off],table[l+off+3],a-i)
        c.push(mix(r,s,b-j))
      }
      return c
    }
  }
}
export function snow(p,scene){
  const wide=scene==='range',third=scene==='catch',s=p.s
  const {trace,walk,trees,terrain,visibility,altitude,tilt}=lighting(scene)
  const irr=new Float32Array(W*H*3)
  // Store two equal-area maps. The first integrates radiance against a
  // cosine hemisphere. The second keeps the direction of the incident
  // rays for evaluating paths which leave the moving probe volume.
  let R=seed(third?4626:wide?2127:36)
  const lut=new Uint8ClampedArray(96*96*3)
  const center=third?1230:wide?927:655
  for(let j=0;j<96;j++)for(let i=0;i<96;i++){
    const irradiance=j<48
    const count=irradiance?320:96
    let c=[0,0,0]
    for(let k=0;k<count;k++){
      const a=2*PI*((i+R())/96-.5),y=(j%48+R())/24-1,w=sqrt(1-y*y)
      const x=center+(R()-.5)*(wide?780:370)
      const h=32+220*R(),z=((wide?838:811)+(R()-.5)*143)/tilt
      const ray=irradiance?trace:walk
      c=plus(c,ray(x,h,z,w*cos(a),y,w*sin(a),0),255/(1.45*count))
    }
    lut.set(c,3*(i+j*96))
  }
  png('maps/'+scene+'Light.png',96,96,lut)
  R=seed(wide?664:16)
  for(let j=0;j<H;j+=2)for(let i=0;i<W;i+=2){
    let x=i*step-320,y=j*step+baseY,h=terrain[j*W+i]
    const nx=(altitude(x-5,y)-altitude(x+5,y))*.1,nz=(altitude(x,y-5)-altitude(x,y+5))*tilt*.1
    let m=1/sqrt(1+nx*nx+nz*nz),c=[0,0,0]
    for(let k=0;k<24;k++)c=plus(c,trace(x,h+1.1,y/tilt,nx*m,m,nz*m,0),1/24)
    irr.set(c,3*(j*W+i))
  }
  const direct=new Float32Array(terrain.length)
  for(let j=0;j<H;j++)for(let i=0;i<W;i++)direct[j*W+i]=visibility(i*step-320,j*step+baseY,terrain[j*W+i])
  for(let i=0;i<p.w;i++){
    const x=i/s-320
    let top=(wide?599:535)+fractal(x/281,wide?41:7,5,.41)*10+(wide?-21*sin(x*.004):0)
    for(let [tx,ty,r] of trees)top+=ramp(r*3.1,r*.97,abs(x-tx))*max(0,ty-top)
    let last=0
    const u=(x+320)/step,I=floor(u)
    for(let j=ceil(top*s);j<1220*s;j++){
      const y=j/s,v=(y-baseY)/step,J=floor(v)
      const k=J*W+I,ix=u-I,iy=v-J
      const h=mix(mix(terrain[k],terrain[k+1],ix),mix(terrain[k+W],terrain[k+W+1],ix),iy)
      const t=ramp(501,1120,y)
      const dr=fractal(x/26,y/8.5+x*.009,4,.5)
      const height=h+dr*(.47+.48*t)+noise(x/3,y/2)*.24
      const end=round((y+60-height)*s)
      if(!last)last=end-1
      if(end>last){
        const nx=(altitude(x-7,y)-altitude(x+7,y))/14
        const nz=(altitude(x,y-6)-altitude(x,y+6))*tilt/12
        const vis=mix(mix(direct[k],direct[k+1],ix),mix(direct[k+W],direct[k+W+1],ix),iy)
        const micro=(noise(x*.38,y*.55)*.018+noise(x*.1,y*.43)*.019+dr*.013)*(.6+t)
        const nl=clamp((nx+.25-.69*nz+micro)*1.95+.19)
        const bi=(J&~1)*W+(I&~1),a=(u-(I&~1))*.5,b=(v-(J&~1))*.5
        let c=[0,0,0]
        for(let l=0;l<3;l++){
          const g=bi*3+l
          c[l]=mix(mix(irr[g],irr[g+6],a),mix(irr[g+6*W],irr[g+6*W+6],a),b)
        }
        let shade=plus([121,146,190],c,107)
        const ambient=clamp(.65+nx*.8-.64*nz+dr*.028)
        shade=tint(shade,.82+ambient*.22)
        let col=grad(shade,[255,237,214],clamp(nl*vis*1.04))
        col=plus(col,[11,9,16],vis*nl*nl)
        col=offset(col,(R()-.5)*(4+t*8)+dr*3)
        if(R()<.0035*t)col=offset(col,R()*55)
        for(let m=max(0,last);m<min(end,p.h);m++)p.pixel((m*p.w+i)*3,col)
      }
      last=end
    }
  }
  if(!wide)rootSnow(p,trees)
  console.log(scene,'indirect light and snow')
}

// A hollow on the windward side and a lip of loose snow downwind break
// the line where the closer snowbank passes in front of each birch.
function rootSnow(p,trees){
  const {w,h,s,cover}=p,edge=new Int32Array(w)
  for(let i=0;i<w;i++){
    let j=0
    while(j<h&&cover[j*w+i]<.99)j++
    edge[i]=j
  }
  for(const [x,y,r] of trees){
    const center=round((x+320)*s)
    if(center<0||center>=w)continue
    const Y=edge[center]/s-60
    for(let i=max(0,round((x+320-r*7)*s));i<min(w,(x+320+2.35*r)*s);i++){
      const X=i/s-320,d=(X-x)/r
      const lip=exp(-(((d+.91)/.54)**2))+.79*exp(-(((d-.96)/.57)**2))
      const drifts=lip*(r*.146+6)*(1+.22*fractal(X/19,y,4))
      const top=edge[i],start=top-round(drifts*s)
      const occlusion=1-ramp(.39,1.08,abs(d))
      const anchor=3*(top*w+i)
      const crown=grad([127,156,202],[251,234,203],ramp(-.67,1,d))
      for(let j=start;j<min(h,top+round(r*2*s));j++){
        const k=3*(j*w+i),v=(j-start)/s
        const stripe=j/s-60-Y+.177*(X-x)+noise(X/30,y)*3
        const shade=ramp(.12,-1.2,d)*ramp(-6.9,-2.1,d)*(1-ramp(.15,.55,abs(stripe)/r))
        if(j<top){
          const c=grad(crown,p.p.subarray(anchor,anchor+3),ramp(.1,1,v/max(1,drifts)))
          p.pixel(k,offset(c,noise(X*.3,v*.3)*7))
        }
        p.wash(k,[76,110,171],.28*shade)
        p.wash(k,[57,87,136],.64*occlusion*exp(-v/(r*.14+3)))
      }
    }
  }
}
