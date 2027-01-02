import {min,max,sqrt,sin,cos,abs,PI,floor,round,hypot,clamp,ramp,seed,fractal,png} from './raster.mjs'

// A stamp stores sky exposure, sunlight, depth toward camera and coverage.
// The broad impact has two views of the same volume. The smaller stamps
// are individual paw holes, with a different roll and depth of cut.
export function impressions(){
  const width=1536,height=3840,atlas=new Uint8ClampedArray(4*width*height)
  const dive=compress(true,9701)
  project(dive,0,0,.32,384)
  project(dive,0,384,.245,384)
  // The head holds up the walls until it pulls free. Store progressively
  // longer steps of the slide as the powder slows at the foot of the slope.
  const settle=slump(dive)
  for(let i=0;i<8;i++){
    const surface=settle([2,3,4,5,7,9,13,18][i])
    project(surface,0,(2+i)*384,.245,384)
  }
  for(let i=0;i<24;i++){
    const patch=compress(false,85643+i*6749)
    project(patch,1080+i%3*152,floor(i/3)*96,.386,96)
  }
  // The shallow press left by the chest and belly spans both pairs of feet.
  project(compress(true,10401,true),1080,768,.29,192)
  png('maps/Impressions.png',width,height,atlas,4)

  // Rasterize the displaced surface from the far bank towards the viewer.
  // Advancing up the near wall occludes the floor and part of the fox.
  function project(p,x0,y0,tilt,H){
    const {w,h,s,alt,wide,rough}=p
    const scale=wide?1:.139
    const dirs=[[1,0],[.707,.707],[0,1],[-.707,.707],[-1,0],[-.707,-.707],[0,-1],[.707,-.707]]
    const probe=[4,11,26,54,104].map(d=>round(d*scale*s)+1)
    const ring=dirs.map(([x,z])=>probe.map(d=>[round(d*x),round(d*z),s/d]))
    const sun=[1,3,6,12,22,44,74,112,178,246].map(d=>{
      let n=round(d*scale*s)+1
      return [n,-round(.73*n),s/n]
    })
    for(let i=2;i<w-2;i++){
      let previous=0
      for(let j=2;j<h-2;j++){
        const k=i+j*w,y=alt[k],z=(j-h*.5)/s
        const row=round(.5*H+(z*tilt-y)*s)
        const first=previous
        previous=row
        if(row<=first||row<=0||first>=H)continue
        let peak=-1
        for(const [a,b,t] of sun){
          if(i+a>=w||j+b<0)break
          peak=max(peak,(alt[k+a+b*w]-y)*t)
        }
        let block=0
        for(const ray of ring){
          let slope=0
          for(const [dx,dz,t] of ray){
            if(i+dx<0||i+dx>=w||j+dz<0||j+dz>=h)break
            slope=max(slope,(alt[k+dx+dz*w]-y)*t)
          }
          block+=slope/sqrt(1+slope*slope)
        }
        const nx=(alt[k-2]-alt[k+2])*s*.25,nz=(alt[k-2*w]-alt[k+2*w])*s*.25
        const n=1/sqrt(1+nx*nx+nz*nz)
        const light=clamp(.42+(nx-.73*nz)*n*.72)
        const shade=ramp(.12,.53,peak)
        const sunlit=light*(1-shade)
        const ao=clamp(1-block*.078-.17*ramp(0,-62*scale,y))
        const scatter=clamp(.68*ao+.088*clamp(y/(19*scale),-1,1)+.09*(nx-.45*nz)*n+.046*rough[k])
        const edge=min(i,w-i,j,h-j)/s
        const amount=clamp((abs(y)/scale*.31+shade*.86+block*.067))*ramp(.5,44*scale,edge)
        const distance=.5+.5*clamp(z/(wide?270:38),-1,1)
        for(let l=max(0,first);l<min(row,H);l++){
          const index=4*((l+y0)*width+i+x0)
          atlas[index]=scatter*255
          atlas[index+1]=sunlit*255
          atlas[index+2]=distance*255
          atlas[index+3]=255*amount*ramp(0,5,min(l,H-l))
        }
      }
      // Past the edge of the patch the unbroken foreground occludes any
      // remaining view down to the deepest part of the depression.
      for(let l=max(0,previous);l<H;l++)atlas[4*((l+y0)*width+i+x0)+3]=0
    }
  }
}

function compress(wide,salt,resting=false){
  const s=resting?1:wide?1.5:2,w=resting?456:wide?1080:152,h=resting?478:wide?900:176
  const R=seed(salt),rough=new Float32Array(w*h),cut=new Float32Array(w*h)
  let loose=new Float32Array(w*h),next=new Float32Array(w*h)
  const span=wide?1:.14,bias=R()-.5
  const radius=resting?141:wide?103:12+R()*3.7,length=resting?46:wide?76:16+R()*4
  const drop=resting?34:wide?107:13+R()*12
  const freq=R()*97
  for(let j=0;j<h;j++)for(let i=0;i<w;i++){
    const u=(i-w*.5)/s,v=(j-h*.5)/s,k=j*w+i
    const x=u/radius,z=v/length,side=x+z*bias*.35
    const warp=fractal(2.71*x+freq,z*2.49,4,.54)
    let d=hypot(side,z+.089*x)-.12*warp
    if(resting){
      d=Math.cbrt(abs(side)**3+abs(z)**3)-.115*warp
    }else if(wide){
      // The muzzle bores ahead of the chest. The two forepaws press a
      // second, shorter notch into the trailing side of the cavity.
      d=min(d,hypot((x-.51)*1.44,z*1.3)-.11*warp,
        hypot((x+.73)*1.79,(abs(z)-.43)*1.92)-.14*warp)
    }else{
      d+=.09*sin(4*side+5*bias)*ramp(.08,-.85,z)
      d-=.13*ramp(.36,.88,z)*ramp(1.05,.32,abs(side))
    }
    const a=fractal(u*.13/sqrt(span),v*.128/sqrt(span),4,.55)+.86*(R()-.5)
    rough[k]=a
    cut[k]=-drop*ramp(1.14,.42,d+.037*a)
    const curl=ramp(.62,.95,d)*ramp(1.67,1,d)
    const rise=(resting?18:wide?14:3.3)*curl*(1.17+.28*warp+.34*a+.37*side)
    loose[k]=max(0,rise)
  }
  // Distribute excavated snow in narrow streams. Keep fresh deposits as
  // a separate mass so the walls can slump without erasing the paw hole.
  const streams=resting?113:wide?237:55
  for(let n=0;n<streams;n++){
    const theta=R()*2*PI,dx=cos(theta),dz=sin(theta)
    const speed=.45+R()**2*(1+.87*max(0,dx))
    const grain=(wide?3.5:1.28)*(1+R()**3*3.4)
    for(let m=0;m<(wide?13:6);m++){
      const gap=(.77+speed*(.21+R()*.77))
      const x=w*.5+(radius*gap*dx+radius*(R()-.5)*.24)*s
      const z=h*.5+(length*gap*dz+length*(R()-.5)*.31)*s
      const r=grain*(.23+R()**2.5)*s,t=r*(.43+.75*R())
      const lift=r*(.19+.44*R())/s/(1+.53*speed)
      for(let j=max(0,floor(z-t));j<min(h,z+t+1);j++){
        for(let i=max(0,floor(x-r));i<min(w,x+r+1);i++){
          const k=j*w+i,d=1-((x-i)/r)**2-((z-j)/t)**2+.13*rough[k]
          if(d>0)loose[k]+=lift*sqrt(d)
        }
      }
    }
  }
  // Move only loose mass down gradients above the angle of repose.
  const slope=.78/s
  for(let step=0;step<(wide?24:11);step++){
    next.set(loose)
    for(let j=1;j<h-1;j++)for(let i=1;i<w-1;i++){
      const k=j*w+i,load=loose[k]
      if(load<=.001)continue
      const b=cut[k]+load-slope
      for(const q of [k-1,k+1,k-w,k+w]){
        const fall=b-cut[q]-loose[q]
        if(fall<=0)continue
        const transfer=min(load*.25,fall*.17)
        next[k]-=transfer
        next[q]+=transfer
      }
    }
    const tmp=loose;loose=next;next=tmp
  }
  for(let k=0;k<cut.length;k++){
    const cap=resting?25:wide?28:7.8
    const pack=cap*Math.tanh(loose[k]/cap)
    cut[k]+=pack+rough[k]*ramp(0,1.8*span,pack)*.69*sqrt(span)
  }
  return {w,h,s,alt:cut,wide,rough}
}

// Transfer snow down steep faces as the head lifts. The longer steps
// transport the sliding mass. Short steps break up the leading edge and
// let the last grains settle against each other. Every transfer is paired.
function slump(p){
  const {w,h,s,alt,rough}=p
  const temp=new Float32Array(alt.length),surface=new Float32Array(alt.length)
  const rubble=new Float32Array(alt.length)
  // The flow leaves a layer of crumbled snow on the newly exposed slope.
  // Large fragments cluster where the lip was highest before the slide.
  for(let j=130;j<h-130;j++)for(let i=159;i<w-159;i++){
    const k=j*w+i
    const x=(i-w*.5)/s,z=(j-h*.5)/s
    const bank=fractal(x*.045,z*.049,4)+rough[k]*.11
    const crumbs=fractal(x*.16,z*.165,3)+rough[k]*.28
    rubble[k]=max(0,alt[k])*.18+max(0,bank+.13)**2*2.7+crumbs*1.27+rough[k]*.36
  }
  let step=0
  return count=>{
    for(let n=0;n<count;n++,step++){
      const d=[10,4,13,3,8,2,11,1][step%8]
      const limit=d*.45/s
      temp.set(alt)
      for(let j=130;j<h-130;j++)for(let i=159;i<w-159;i++){
        const k=j*w+i
        const edge=limit*(1+.11*rough[k])
        const a=alt[k]-alt[k+d],b=alt[k]-alt[k+w*d]
        const x=.196*(max(0,a-edge)+min(0,a+edge))
        const z=.196*(max(0,b-edge)+min(0,b+edge))
        temp[k]-=x+z
        temp[k+d]+=x
        temp[k+w*d]+=z
      }
      alt.set(temp)
    }
    const amount=ramp(0,16,step)
    for(let k=0;k<alt.length;k++){
      const fall=ramp(0,2.4,abs(alt[k]))
      const dust=fall*rubble[k]+.22*max(0,-alt[k])
      surface[k]=alt[k]+amount*dust
    }
    return {...p,alt:surface}
  }
}
