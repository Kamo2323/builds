import {min,max,sqrt,sin,cos,PI,ceil,floor,round,clamp,mix,ramp,plus,tint,seed} from './raster.mjs'

// Diffuse transport on the same height field that draws the mountains.
// Positive world height is up. Field entries measure drop from the crest.
export function ridgeLight(field,shadow,width,depth,scale,steps,near){
  const density=scale*steps,stride=steps*width
  const gap=near?8:5,delta=gap*steps,cols=ceil(width/gap),rows=ceil(depth/delta)
  const table=new Float32Array(cols*rows*3)
  const R=seed(near?8281:3921)
  const samples=near?20:36
  const zenith=[.17,.302,.645],skyline=[.57,.553,.702]
  function normal(k){
    const u=(field[k+3]-field[k-3])*scale/6
    const v=(field[k+stride*3]-field[k-stride*3])*scale/6
    const m=1/sqrt(u*u+v*v+1)
    return [u*m,m,v*m]
  }
  function bounce(i,j,h,n,level){
    // Cosine-weighted scattering about the local face normal.
    const u=R()*2-1,a=R()*2*PI,r=sqrt(1-u*u)
    const x=r*cos(a)+n[0],y=u+n[1],z=r*sin(a)+n[2]
    const len=1/sqrt(max(.0000001,x*x+y*y+z*z))
    const dx=x*len,dy=y*len,dz=z*len
    const ox=i+1.6*n[0]*scale,oz=j+1.6*n[2]*density
    const oy=h-1.6*n[1]-1.7
    for(let d=2.;d<490;d=d*1.35+1.6){
      const U=round(ox+d*dx*scale),V=round(oz+d*dz*density)
      if(U<4||U>=width-4||V<4*steps||V>=depth-4*steps)break
      const k=V*width+U,land=field[k]
      if(oy-d*dy<land)continue
      const b=normal(k)
      const facing=clamp(b[0]*.85+b[1]*.288-b[2]*.443)
      const amber=(1-ramp(128,273,land))*(near?.16:1)
      const visibility=1-ramp(.24,2.4,land-shadow[k])
      const sun=2.41*facing*visibility*amber
      const reflectance=.115+.77*ramp(.28,.61,b[1]+(near?-.17:.05))
      const light=level? [.245,.318,.506]:bounce(U,V,land,b,1)
      return tint(plus(light,[1,.463,.237],sun),reflectance)
    }
    const t=clamp(dy)
    const glow=max(0.,dx*.86-dz*.51)**9
    return [mix(skyline[0],zenith[0],t)+glow*.42,
      mix(skyline[1],zenith[1],t)+glow*.147,mix(skyline[2],zenith[2],t)]
  }
  for(let row=0;row<rows;row++){
    const j=clamp(row*delta,4*steps,depth-4*steps-1)
    for(let col=0;col<cols;col++){
      const i=clamp(col*gap,4,width-5),k=i+j*width,h=field[k]
      const n=normal(k)
      let sum=[0,0,0]
      for(let m=0;m<samples;m++)sum=plus(sum,bounce(i,j,h,n,0),1/samples)
      table.set(sum,(col+row*cols)*3)
    }
  }
  return (i,j)=>{
    const x=min(cols-1.001,i/gap),y=min(rows-1.001,j/delta)
    const u=floor(x),v=floor(y),k=(v*cols+u)*3,step=cols*3
    const c=[]
    for(let a=k;a<k+3;a++){
      const top=mix(table[a],table[a+3],x-u)
      const low=mix(table[a+step],table[a+step+3],x-u)
      c.push(mix(top,low,y-v))
    }
    return c
  }
}
