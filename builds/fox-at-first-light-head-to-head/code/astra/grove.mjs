import {spruce} from './range.mjs'
import {barkLight,trunks} from './light.mjs'
import {min,max,sqrt,sin,cos,abs,exp,pow,PI,floor,ceil,round,hypot,clamp,mix,ramp,grad,tint,plus,offset,seed,noise,fractal} from './raster.mjs'
let R
const silver=[222,230,242], ink=[40,43,56], sun=[255,207,136], blue=[91,119,164]
// Follow the local axis of each large branch so its checks run across
// the grain even when it bends. Fade the roughness at branch junctions.
function limb(p,x,y,X,Y,r,t,body){
  const span=hypot(X-x,Y-y),dx=(X-x)/span,dy=(Y-y)/span
  const n=ceil(span*p.s),warm=ramp(320,1800,x)
  for(let i=0;i<n;i++){
    const u=i/n,b=mix(r,t,u)
    const a=sin(PI*u)**.62
    for(let j=-floor(b*p.s);j<=b*p.s;j++){
      const d=j/p.s,q=d/b
      const U=mix(x,X,u)+d*dy,V=mix(y,Y,u)-d*dx
      const grain=fractal(span*u*.21+y,d*.53,3)
      const check=noise(span*u*1.35+x,sqrt(max(0,1-q*q))*1.8+q+grain*.19)
      const side=ramp(-.89,.9,q*dy-.46*q*dx)
      const c=grad(body,grad([94,101,125],[221,171,101],warm),clamp(.07+.38*grain+.72*side))
      const color=grad(c,ink,ramp(.4,.96,check))
      p.at(U,V,color,.51*a)
    }
  }
}
function twigs(p,x,y,theta,len,w,level,col,hanging=false,snow=.25){
  const n=6
  let a=theta,shade=tint(col,.73+R()*.53)
  for(let i=0;i<n;i++){
    a+=(R()-.5)*.51+(hanging?.28*theta/(1+abs(theta)):.018)
    if(hanging)a=mix(a,theta>0?PI:-PI,.07)
    let X=x+sin(a)*len/n,Y=y-cos(a)*len/n,b=w*(1-.82*i/n)
    if(b>3.1){
      // Join rounded limbs at the tip of the previous segment. Extending
      // the new segment backwards over it left a dark cap at each bend.
      const v=min(.42,b*n/len)
      p.line(mix(x,X,v),mix(y,Y,v),X,Y,b,b-w*.82/n,shade,.97)
      p.oval(x,y,b,b,shade,.42,.67)
    }else p.line(x,y,X,Y,b,b-w*.82/n,shade,.97)
    if(b>2.65){
      const high=grad([149,133,126],[235,165,83],ramp(270,1830,x))
      const right=cos(a)*.5+.5,up=abs(sin(a))
      // Layer narrow bands across thick limbs to keep the curve of the
      // branch in the light. The broken rim picks up reflected snow light.
      const taper=b-w*.82/n
      const orient=cos(a)+.72*sin(a)>0?1:-1
      for(let k=-8;k<=8;k++){
        const d=k/9,f=d*orient,z=sqrt(1-f*f)
        const lx=cos(a)*f,ly=sin(a)*f
        const direct=ramp(.21,.98,d-.27*z)
        const c=grad(tint(shade,.68+.23*z+.17*right),high,.68*direct+.072*(1-up))
        p.line(x+b*lx,y+b*ly,X+taper*lx,Y+taper*ly,b*.109,taper*.103,c,.83)
      }
      for(let k=0;k<8;k++){
        const t=k/8,q=mix(x,X,t),v=mix(y,Y,t)
        const z=fractal(q/8,v/9,3)*.51
        p.line(q,v-z*b,q+cos(a)*b*.44,v-b*(z+.3),b*.14,.25,shade,.81)
      }
      if(b>3.1)limb(p,x,y,X,Y,b,taper,shade)
    }
    if(R()<snow&&b>.52&&abs(sin(a))>.63){
      p.line(x,y-b*.95,X,Y-b*.95,b*.56,b*.32,grad(blue,silver,.56+R()*.29),.91)
      if(b>2.7){
        for(let j=0;j<19;j++){
          const t=j/18,u=mix(x,X,t),v=mix(y,Y,t),z=b*(.68+.46*noise(u/11,v/2))
          p.oval(u,v-b*1.24,z*.83,z*.53,grad(silver,[255,235,209],ramp(450,1890,x)),.88)
        }
      }
    }
    if(level>0&&i>0&&R()<.58){
      twigs(p,X,Y,a+(i%2?1:-1)*(.35+R()*.95),len*(.26+R()*.44),b*.61,level-1,col,hanging&&R()<.8,snow)
    }else if(hanging&&R()<.39){
      p.line(x,y,x+R()*3-1.5,y+R()*7,.78+R()*.85,.6,grad([140,72,22],sun,R()),.94)
    }
    x=X;y=Y
  }
}
// Exfoliating bark. A dark inner layer is exposed along the split, then a
// thin outer sheet curls away from the stem and casts a narrow shadow.
function paper(p,y,radius,wiggle,id,w,lit){
  const rand=seed(57203+Math.floor(id*17343))
  for(let n=0;n<y*.135;n++){
    const v=rand()*(y+51)-51,r=radius(v),d=rand()>.5?1:-1
    const f=d*(.07+.88*rand()),off=r*f,span=(.14+.59*rand())*r
    const width=1.2+rand()**1.7*min(9,r*.16)
    const sunward=ramp(.22,.81,f)*lit
    const curl=rand()**2*.63+.03
    const warm=grad([144,161,182],[255,201,131],sunward)
    const pitch=(rand()-.5)*.24
    let a,b
    for(let i=0;i<=ceil(span*p.s);i++){
      const u=i/p.s/span
      const k=sin(u*PI),h=k*k
      const dx=u*span,dy=width*(.23*noise(i*.14,v)-h*curl)
      const upper=v+dy+pitch*dx
      const q=wiggle(upper)+off+d*(dx+curl*width*h)
      const peel=width*k*(.51+.65*noise(i*.121,19+v))
      const hem=upper+peel+width*.24
      const bright=clamp(.24+.44*k+.28*sin(6*u)+.18*noise(dx/7,v))
      if(abs(q-wiggle(upper))>radius(upper)+h*width*.54)break
      const t=width*.22+.31
      if(i){
        p.line(a-1,b+t*.73,q-1,hem+t*.73,t*1.7,t*1.45,[33,32,49],.24*h)
        p.line(a,b,q,hem,t,t*.92,grad(ink,[149,83,43],sunward),.75)
        p.line(q,upper,q,hem-.34,t*.78,t*.91,grad(warm,[255,246,218],bright*(.43+.39*sunward)),.72)
        p.line(a,b-.61,q,hem-.61,.52,.33,grad(silver,[255,233,175],sunward),.87)
      }
      a=q;b=hem
    }
  }
  // Fire-dark, fissured plates dominate near the foot of the stem.
  for(let n=0;n<w*1.34;n++){
    const v=y-rand()**1.55*y*.87,r=radius(v),f=(rand()-.5)*1.78
    const width=(.012+.073*rand()**2)*r,span=(2+rand()*7)*width+3
    let a=wiggle(v)+r*f,b=v
    for(let i=1;i<=9;i++){
      const q=v-i*span/9,u=wiggle(q)+radius(q)*f+width*noise(i*.5,v)
      const m=width*(.2+.63*rand())*sin(PI*(i-.5)/9)
      const c=grad([20,28,47],[105,64,39],lit*ramp(.3,.74,f))
      p.line(a+m,b,u+m,q,m*.81,m*.39,grad(silver,sun,ramp(0,.71,f)),.61)
      p.line(a,b,u,q,m,m*.79,c,.76)
      if(rand()<.43)p.line(a,b,u-5*m,q+3*m,m*.7,.21,c,.68)
      a=u;b=q
    }
  }
}
function scar(p,x,y,h,d,id){
  const S=seed(Math.floor(713*x+id*7232))
  const face=grad([24,28,43],[62,42,30],d===1?.79:.13)
  const lit=grad(silver,sun,d===1?.82:.13)
  const width=h*(.89+.31*S()),height=h*(.41+.38*S())
  for(let i=-1.85*width;i<=1.85*width;i+=1/p.s){
    const u=i/width,t=max(0,1-abs(u)*.54)
    const fracture=noise(i*.51,id)*.21+noise(i*.14,y)*.22
    const top=y-height*(.85-abs(u)*.59+fracture)
    const low=y+height*(1.27*t*t+fracture*.57)
    const c=grad(face,[114,88,68],S()*.49)
    if(low>top)p.line(x+i,top,x+i,low,.86,.54,c,.89)
    p.line(x+i,top,x+i,top-2.8*t,.64,.41,lit,.48)
    if(S()<.46)p.line(x+i,low,x+i-1,low+S()*h*.71*t,.72,.28,face,.71)
  }
  for(const a of [-1,1])for(let n=0;n<11;n++){
    const b=y+height*(S()-.45),k=S()*.91+.39
    p.line(x,b,x+a*width*(1.19+k*.48),b+height*(S()-.57),.48+S()*1.27,.14,face,.67)
  }
  // Successive collars of callus wrap around the dead limb.
  for(let k=0;k<4;k++){
    const r=.45+.21*k+.05*S(),g=grad(face,lit,.14+.32*S())
    let a,b
    for(let i=0;i<50;i++){
      const t=2*PI*i/49,u=cos(t),v=sin(t),kink=noise(t*3,id)*.075
      const X=x+width*(r+kink)*u
      const Y=y+height*((r+kink)*v*.72+.27*u*u-.14*d*u)
      if(i&&noise(t*1.94,x+k*9)>-.47){
        const c=grad(g,lit,ramp(-.1,.98,u-v)*.68)
        p.line(a,b,X,Y,.24+.28*S(),.31,c,.51)
        if(v<-.28)p.line(a,b+.86,X,Y+.86,.57,.45,face,.74)
      }
      a=X;b=Y
    }
  }
}
// A loose strip is still attached at one end. The free edge rolls over,
// revealing the cinnamon-colored reverse side of the white outer paper.
function curls(p,y,radius,axis,id,w,lit){
  const S=seed(floor(id*34552)+373)
  const count=round(5+w*.24)
  for(let n=0;n<count;n++){
    const at=S()*(y+36)-36,r=radius(at),side=S()>.5?1:-1
    const edge=n%5===0
    const offset=side*r*(edge?.89:.02+.64*S())
    const length=r*(.12+.48*S())+2
    const thickness=.49+S()**1.43*min(8.7,r*.194)
    const pitch=(S()-.46)*.26
    const lean=S()>.5?1:-1
    const bend=.3+.68*S(),phase=S()*20
    const coil=.52+.28*S(),height=thickness*(.16+S()*.48)
    const samples=ceil(length*p.s*1.52)
    const light=ramp(-.37,.78,offset/r)*lit
    const shade=grad([38,37,48],[101,55,26],light)
    const paper=grad([202,212,222],[255,227,170],light)
    const points=[]
    for(let i=0;i<=samples;i++){
      const t=i/samples,f=ramp(coil,1,t),a=f*PI*(.51+.7*bend)
      const x=axis(at)+offset+side*length*(min(t,coil)+(1-coil)*sin(a)*.67)
      const curve=bend*t*t*thickness+height*(1-cos(a))
      const Y=at+length*t*pitch+lean*curve
      const fiber=noise(x*.39,at+phase)*.65+noise(x*.094,at)*1.44
      const span=(.16+.93*sin((t*.83+.08)*PI))*thickness*(1-.72*f)*(.95+.22*noise(x*.48,phase))
      const upper=Y+fiber-.51*span,lower=Y+fiber*.55+.49*span
      const glint=clamp(.65+.37*cos(a+phase*.27)+.14*noise(x*.71,phase))
      const rear=grad([83,53,42],[233,160,91],.18+.65*light+.14*sin(phase+t*8))
      const tint=grad(rear,paper,clamp(.5+.51*cos(a)))
      const c=grad(shade,tint,glint)
      const lift=.42+thickness*1.94*t*t
      if(abs(x-lift-axis(Y))<radius(Y)){
        p.line(x-lift,upper+lift*.62,x-lift,lower+lift*.62,1.1,.87,shade,.17)
        p.line(x-lift*.54,upper+lift*.29,x-lift*.54,lower+lift*.29,.68,.86,shade,.42)
      }
      points.push([x,upper,lower,c])
    }
    for(let i=1;i<points.length;i++){
      const [x,t,b,c]=points[i],[X,T,B]=points[i-1]
      p.line(x,t,x,b,.55,.57,c,.88)
      p.line(X,T,x,t,.44,.32,grad(paper,[255,246,210],.56+.31*light),.92)
      p.line(X,B,x,b,.47,.39,shade,.76)
      if(i%4)p.line(x,t+1.1,x,b-.84,.18,.23,paper,.38)
    }
  }
}
function trunk(p,x,y,w,slope,id,bounce,lit=1,gold=false){
  const s=p.s
  const incident=bounce(x,y,w,slope)
  const wiggle=h=>x+slope*(y-h)+w*(noise(id,h/320)*.23+noise(id,h/70)*.04)
  const radius=h=>w*(1-.00034*(y-h)+.18*exp(-abs(y-h)/63)+.04*noise(h/54,id))
  const blots=[]
  for(let k=0;k<ceil((y+80)*1.25);k++){
    const h=R()*(y+85)-85,b=R()*2-1,span=(R()**3*.46+.018)*w
    const t=.32+R()**3*min(3.1,w*.061)
    blots.push([h,b,span,t,R()])
  }
  for(let j=0;j<(y+90)*s;j++){
    const v=j/s-60,u=wiggle(v),r=radius(v)
    const warp=fractal(v/21,id,4)*1.12
    for(let i=max(0,floor((u-r+315)*s));i<=min(p.w-1,(u+r+325)*s);i++){
      const X=i/s-320,q=(X-u+warp)/r
      if(abs(q)>=1)continue
      const z=sqrt(1-q*q),face=q*.99-.3*z
      const small=fractal(X/5,v/4,4,.65),m=fractal(X/18+id,v/35,5)+small*.21
      const streak=fractal(X/14,v/1.94+2.7*z,4,.54)
      const rind=fractal(X/6.1+id*3,v*1.23+z*4.73+small*.23,3,.54)
      const splits=fractal(X/3,v/13+id,4)+fractal(X*.81,v*.083,3)*.51
      let rogue=m+splits*.41+.43*streak+abs(q)*.34+.67*ramp(y-w*4,y,v)
      let scar=ramp(.968,1.38,rogue+.12*sin(v*.05)*q)
      let tone=grad([73,90,116],[188,206,221],.16+.86*z)
      tone=grad(tone,grad([228,150,79],[255,237,192],z),ramp(.03,.44,face)*lit)
      let cast=clamp(.5+.18*m+.14*splits)
      tone=tint(tone,.91+.093*ramp(-.81,.39,q)+.071*noise(X/39,v/96))
      tone=grad(tone,[124,91,67],gold?.56:.19*cast)
      tone=grad(tone,grad([32,32,45],[104,66,33],ramp(.21,.78,face)*lit),scar)
      tone=offset(tone,streak*13+small*9+splits*8+m*8+rind*18+(R()-.5)*16)
      const slit=ramp(.72,1.42,streak*.73+rind*.76+splits*.12)
      tone=grad(tone,grad(ink,[138,74,32],lit*ramp(.13,.74,q)),slit*.71)
      const reflected=clamp(.53-.46*q+.14*m)
      tone=grad(tone,blue,.12*reflected)
      const energy=incident(q,v)
      const weight=.78-.56*lit*ramp(.03,.46,face)
      for(let channel=0;channel<3;channel++){
        const e=energy[channel]/[.447,.495,.607][channel]
        tone[channel]*=mix(1,clamp(sqrt(e),.59,1.31),weight)
      }
      if(gold)tone=plus(tint(tone,.75),[97,59,12],.33+.79*ramp(.28,.99,q))
      if(face>.72)tone=grad(tone,sun,lit*ramp(.72,1.05,face)*.9)
      p.pixel(3*(j*p.w+i),tone)
    }
  }
  for(const [v,b,span,t,u] of blots){
    const r=radius(v),x0=wiggle(v),xx=x0+b*r,k=sqrt(1-b*b),d=min(r*(1-b)*.84,span*k),e=min(r*(1+b)*.84,span*k)
    let c=grad([25,29,43],[127,73,30],ramp(.05,.7,b)*lit)
    if(u<.23)c=grad(blue,sun,ramp(0,.5,b))
    const bent=v+(b-.08)*span*.09
    const curve=v+(b-.08)*span*.042+k*span*.041+sin(u*33)*t*.36
    p.line(xx-e,v,xx,curve,t*.28,t*.73,c,u<.23?.53:.36+u*.48)
    p.line(xx,curve,xx+d,bent,t*.71,t*.14,c,u<.23?.61:.3+u*.58)
    p.line(xx-e,v+t*.45,xx,curve+t*.83,t*.15,t*.23,b>0?sun:silver,.66)
    p.line(xx,curve+t*.82,xx+d*.83,bent+t*.4,t*.23,.13,b>0?sun:silver,.71)
    if(u>.84&&span>r*.14){
      let len=t*3+R()*6
      for(let j=0;j<4;j++){
        let f=j/4
        p.line(xx-e+f*len*.18,v+f*len,xx+d*(1-f*.47),v+f*len+.3*b,t*.76,t*.49,grad(ink,b>.12?sun:silver,.3+f*.79),.91)
      }
      p.line(xx-e,v+len*.83,xx+d*.64,v+len*.88,.72,.28,silver,.86)
    }
  }
  if(!gold)paper(p,y,radius,wiggle,id,w,lit)
  curls(p,y,radius,wiggle,id,w,lit)
  for(let n=0;n<max(2,y*.013);n++){
    let yy=R()*y-30,r=radius(yy),d=R()>.5?1:-1
    let x0=wiggle(yy)+r*d*(.1+R()*.69),h=(.09+R()*.28)*r
    h=min(h,.45*(r-abs(x0-wiggle(yy))))
    scar(p,x0,yy,h,d,id)
    for(let b=0;b<15;b++){
      let m=R()*2-1
      p.line(x0+m*h*.32,yy+m*h,x0+d*h*(.45+R()*.71),yy+h*(m*.39+R()*.53),h*.077,.23,grad(ink,[96,65,41],R()),.69)
    }
    p.oval(x0-h*.04,yy-h*.65,h*.76,h*.21,grad(silver,sun,d>0?.68:.1),.56)
    for(let d of [-1,1]){
      const n=seed(Math.floor(yy*1073+id))
      for(let j=0;j<16;j++){
        let o=yy+h*(n()-.42)*2
        let X=x0+d*h*(n()*1.7)
        p.line(x0,o,X,o+h*.4,.65+n()*.86,.18,grad(ink,[95,69,55],n()),.8)
      }
    }
    if(R()<.51)twigs(p,x0,yy,-1.23*-d,h*(3+R()*9),h*.38,2,[69,52,47])
  }
}
function drift(p,x,y,w,h,t){
  const n=R()*66
  for(let i=max(0,ceil((x+320-w)*p.s));i<min(p.w,(x+320+w)*p.s);i++){
    const u=i/p.s-320,d=(u-x)/w
    const base=y-(u-x)*.047
    const hump=(1-d*d)**1.9
    const top=base-h*hump*(1+fractal(u/28,n)*.18)
    for(let j=round((top+60)*p.s);j<(base+h*.68+60)*p.s;j++){
      const v=j/p.s-60,trail=(v-base)/h,b=(v-top)/h
      const light=ramp(-.36,.74,d-b*.59+.33+.12*noise(u/11,n))
      const c=grad([127,159,209],[249,239,222],light*t+.17)
      const opacity=clamp(1.7*hump+.11)*ramp(.68,.02,trail)
      p.pixel(3*(j*p.w+i),offset(c,noise(u*.64,v*.55)*5),opacity)
    }
  }
}
function log(p,x,y,X,Y,r){
  const q=R()*32
  const incline=(Y-y)/(X-x)
  const exposure=(u)=>ramp(-.4,.46,
    fractal(u*.0071,q,3)*.57+.32*noise(u/34,q)+ramp(545,1770,u)*.66-.18)
  const crest=u=>r*(1.13+.28*noise(u/68,q)+.115*fractal(u/19,q,4)+.036*noise(u/4,q))
    *ramp(0,1.3,min(u-x,X-u)/r)**.32
  for(let i=round((x+320)*p.s);i<round((X+320)*p.s);i++){
    if(i<0||i>=p.w)continue
    let u=i/p.s-320,f=(u-x)/(X-x)
    let v=mix(y,Y,f)+noise(u*.013,q)*r*.24,t=r*(1+noise(u*.05,q)*.14-.21*f)
    const edge=min(u-x,X-u)/r
    const cap=crest(u)
    const face=ramp(-.23,.56,incline+(crest(u-6)-crest(u+6))/12)
    const sun=exposure(u)*(.34+.66*face)
    const lip=-t*.47+fractal(u*.045,q,5)*4+noise(u*.17,q+23)*2
    const rim=grad([213,230,252],[255,227,176],sun)
    for(let j=round((v-t-cap+60)*p.s);j<(v+t+60)*p.s;j++){
      const b=j/p.s-60-v
      const grain=fractal(u*.078,b*.49+noise(u*.065,q),4)
      const peel=fractal(u*.16,b*.062+q,4)+.28*grain
      let c=grad([40,47,63],[138,103,84],clamp(.53+grain*.42))
      c=grad(c,[175,180,185],ramp(.12,.54,peel)*(.57+.36*sun))
      c=tint(c,.67+.33*ramp(lip,lip+.41*r,b)-.32*ramp(.36,.9,b/t))
      if(b<lip){
        const s=clamp((b+t+cap)/max(1,lip+t+cap))
        const contour=fractal(u*.098,b*.173,3)
        const crown=ramp(.04,1.15,s+.057*contour)
        c=grad(rim,[84,125,181],crown)
        c=plus(c,[33,22,11],sun*ramp(.67,.05,s))
        c=offset(c,contour*8+grain*6+noise(u*.73,b*1.04)*8)
      }
      const chip=noise(u*.1,b*.43)*.13+b*incline/r
      if(edge+chip>0)p.pixel(3*(j*p.w+i),offset(c,noise(u*.84,b)*5))
    }
  }
}
function hills(p,third){
  // The clearing behind the grove slopes up on both sides of a shallow draw.
  const n=third?61:31
  for(let i=0;i<p.w;i++){
    const x=i/p.s-320,d=abs(x-(third?901:841))
    const y0=402-105*ramp(135,1300,d)+fractal(x/290,n,4)*38
    for(let j=round((y0+60)*p.s);j<p.h;j++){
      const y=j/p.s-60,grain=fractal(x*.011,y*.083+n,4)
      const hollow=fractal(x*.004,(y+.16*x)*.024+n,4)
      const band=ramp(.21,.89,hollow+.23*grain+.2*sin(x*.02))
      const frost=grad([111,149,193],[202,222,238],.46+.085*grain)
      p.pixel(3*(j*p.w+i),grad(frost,[254,230,190],band*ramp(-120,1930,x)*.77))
    }
  }
}
function depth(p,near){
  // Oblique bands of sunlight cross the blue air between the trees.
  for(let j=0;j<p.h;j++){
    const y=j/p.s-60
    for(let i=0;i<p.w;i++){
      const x=i/p.s-320,ray=x+y*2.35
      const light=ramp(160,1940,x)
      const beam=ramp(.23,.75,fractal(ray/182,near?31:21,4,.46))*(.36+.64*light)
      const veil=clamp(.17+.18*ramp(146,445,y)+.061*noise(x/109,y/131))
      const tint=grad([109,157,205],[253,192,132],light*.54)
      let k=3*(j*p.w+i)
      if(near){
        p.wash(k,tint,veil)
        p.wash(k,[253,210,157],beam*.205)
      }else{
        p.pixel(k,tint,veil+.094)
        p.pixel(k,[255,223,174],beam*.25)
      }
    }
  }
}
function thicket(p,third){
  const center=third?979:929
  for(let i=0;i<78;i++){
    const x=R()*2660-350,y=361+R()*80-abs(x-center)*.047
    const width=3+R()**2*16
    if(abs(x-center)<160&&width>7)continue
    const lean=(R()-.5)*.49,tone=grad([39,64,100],[146,164,188],R()*.72)
    const bright=grad([177,210,233],[253,193,118],ramp(360,1810,x))
    const reach=width*(6+R()*11)
    p.line(x,y,x-reach,y+reach*.169,width*.67,width*.38,[70,103,158],.58)
    if(R()<.21){
      spruce(p,R,x,y,185+R()*370,tone,bright,.45,false)
    }else{
      p.line(x,y,x+lean*567,y-567,width,width*.48,tone)
      p.line(x+.79*width,y,x+.38*width+lean*567,y-567,width*.23,width*.12,bright,.77)
      for(let j=0;j<5;j++){
        const d=R()*371+65
        twigs(p,x+lean*d,y-d,(R()-.5)*2.65,60+R()*109,width*.14,2,tone,false,.43)
      }
    }
    p.oval(x,y,width*1.6,width*.37,[67,98,133],.71,.66)
    p.oval(x+width,y,width*1.1,width*.34,[192,214,238],.92,.5)
  }
  depth(p,true)
  p.blur(2.6,708)
}
function fallen(p,third){
  // A few thickets come out of the same holes and cast shadows to the left.
  for(const [x,y,size] of [[-45,463,89],[253,429,95],[548,460,71],[738,437,42],
    [1092,452,65],[1289,466,89],[1466,471,123],[1708,436,86],[1947,465,99]]){
    const u=third?1.12*x-146:x
    drift(p,u-19,y+6,size*.91,12,.57)
    for(let j=0;j<7;j++){
      const a=R()-.5,h=size*(.35+R()*.69),v=u+a*23
      p.line(v,y,v-h*1.52,y+h*.26,1.63,.32,blue,.58)
      twigs(p,v,y,a*1.71,h,.84+R()*2,3,grad([47,63,95],[130,96,59],R()),false,.61)
    }
    drift(p,u-3,y+8,size*.5,11,.83)
  }
  // Separate snowy lengths expose gaps down to the distant slope.
  const trunks=third?[[-190,556,466,531,29],[556,489,964,562,20],[936,562,1495,515,28],[1611,513,2168,552,22]]:
    [[-205,547,526,507,24],[648,564,983,513,19],[961,568,1430,510,26],[1511,530,2148,559,23]]
  for(let [x,y,X,Y,r] of trunks){
    p.line(x,y+r*.35,X,Y+r*.51,r*.76,r*.72,[70,94,137],.8)
    p.line(x-123,y+34,X-117,Y+34,r*.43,r*.39,[73,98,149],.35)
    log(p,x,y,X,Y,r)
    for(let d of [0,1]){
      const x0=d?X:x,y0=d?Y:y
      p.oval(x0,y0,r*.23,r*.78,[73,51,43])
      p.oval(x0,y0-.13*r,r*.18,r*.56,[135,101,71])
      drift(p,x0+9,y0+r*.84,r*4,r*(.83+.73*R()),.83)
    }
    for(let k=0;k<8;k++){
      const t=R(),a=mix(x,X,t),b=mix(y,Y,t)
      if(k<4)twigs(p,a,b,(R()-.5)*2.8,r*(1.4+R()*2.2),R()*2.3+.8,2,[69,59,57],false,.68)
      drift(p,a,b+r*1.09,r*(R()*3+2),r*(R()+.43),.71+R()*.28)
    }
  }
  p.blur(.76,700)
}
export function grove(p,middle,close,near,third){
  R=seed(third?3310:788)
  for(let j=0;j<p.h;j++)for(let i=0;i<p.w;i++){
    const x=i/p.s-320,y=j/p.s-60
    const b=ramp(400,1650,x)+.24*fractal(x*.004,y*.005,3)
    let c=grad([39,79,128],[185,212,225],ramp(-190,428,y)+.17*noise(x/153,y/147))
    p.pixel((j*p.w+i)*3,grad(c,[250,199,152],clamp(b)*.53))
  }
  for(let l=0;l<3;l++){
    for(let i=0;i<109-l*21;i++){
      const x=R()*2580-330,y=366+R()*44-abs(x-913)*.06,w=(R()*.77+.23)*(6+l*4)
      let a=(R()-.5)*.41,u=x+a*630
      const color=grad([32,57,96],[145,169,200],R()*.62)
      if(i%3===0){
        spruce(p,R,x,y,207+R()*417,color,silver,.27,false)
      }else{
        p.line(x,y,u,y-630,w,w*.43,color)
        if(R()<.67)p.line(x+w*.68,y,u+w*.26,y-630,w*.32,w*.12,grad(silver,sun,ramp(480,1610,x)))
        for(let b=0;b<4;b++){
          let v=R()*507
          twigs(p,x+a*v,y-v,(R()-.5)*3,100+R()*141,w*.18,2,grad(color,[37,57,79],.46),false,.53)
        }
      }
    }
    for(let i=0;i<1290;i++){
      const x=R()*2560-320,y=R()*397-55,b=R()*15+2
      p.oval(x,y,b,b,grad([135,182,232],[255,222,169],ramp(390,1910,x)),R()**2*.42)
    }
    depth(p,false)
    p.blur([5,4,3][l],640)
  }
  hills(p,third)
  p.blur(2.9)
  thicket(middle,third)
  fallen(close,third)
  birches(near,third)
}
export function birches(p,third){
  R=seed(third?3686480629:4219693190)
  const scene=third?'catch':'wood',bounce=barkLight(scene)
  for(let [x,y,w,a] of trunks[scene]){
    twigs(p,x,y,Math.atan(a),480,w*.53,4,[68,62,67],false,.43)
    trunk(p,x,y,w,a,R()*67+.12,bounce,.95)
  }
  for(let i=0;i<55;i++){
    let x=R()*2510-290,y=570+R()*34
    if(!third&&x>375&&x<930)continue
    if(third&&x>805&&x<1430)continue
    const n=40+R()**2*142
    twigs(p,x,y,R()*1.8-.9,n,.43+R()*1.81,3,grad([34,39,54],[157,103,54],R()*.85),false,.19)
  }
  const S=seed(651)
  for(let k=0;k<34;k++){
    let x=S()*2540-320,y=559+S()*39
    let col=grad([41,46,54],[174,108,58],S())
    let a=(S()-.5)*2.1,h=S()*87+22
    twigs(p,x,y,a,h,.73+S(),2,col,false,.4)
    if(S()<.68)twigs(p,x+2,y,a-.38,h*.74,.59+S(),1,col,false,.17)
  }
}
export function golden(p){
  R=seed(3783)
  const bounce=barkLight('range')
  for(let k=0;k<3;k++){
    const [x,y,w,a]=trunks.range[k]
    for(let i=0;i<26;i++){
      let v=R()*550+68,d=R()>.65?1:-1,u=x+v*a
      let l=(.49+R()*.54)*(175+v*.34),w=l*.016
      let angle=d*(.92+R()*.73)
      const c=grad([72,42,36],[245,167,61],R()*.74)
      twigs(p,u,y-v,angle,l,w,4,c,false,.27)
      let X=u+sin(angle)*l,Y=y-v-cos(angle)*l
      for(let j=0;j<8;j++){
        let t=R()
        const A=mix(u,X,t),B=mix(y-v,Y,t)
        p.line(u,y-v,A,B,w,w*(1-.77*t),c)
        twigs(p,A,B,d*(1.66+R()),(R()*.63+.26)*l,1.04,3,grad([100,51,13],[255,187,78],R()),true,.02)
      }
    }
    trunk(p,x,y,w,a,118+k,bounce,1,true)
  }
}
