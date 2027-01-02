import {min,max,sqrt,sin,cos,abs,exp,pow,PI,floor,ceil,round,hypot,clamp,mix,ramp,grad,tint,plus,offset,seed,noise,fractal} from './raster.mjs'
function stem(p,R,x,y,h,slope){
  const n=19,lean=R()-.56,thin=R()<.42
  const head=!thin&&R()>.18
  const color=grad([78,54,46],[185,117,43],R()*.77)
  const green=grad(color,[170,130,86],R())
  const tip=grad([229,147,51],[255,238,156],R())
  const b0=(.54+.46*R())*(.008*h+.42)
  let prev=[x,y],shadow=[x,y]
  for(let i=1;i<=n;i++){
    const u=i/n,angle=slope+u*lean*1.7+.065*noise(y,9*u)
    const end=[prev[0]+sin(angle)*h/n,prev[1]-cos(angle)*h/n]
    const b=(1-u*(thin?.81:.56))*b0+.12
    const light=ramp(.03,.61,u)+.16*noise(u*8,x)
    const tint=grad(green,tip,.36*light)
    const shade=[end[0]-(y-end[1])*2.68,y+(y-end[1])*.49]
    p.line(...shadow,...shade,b*1.63,b*1.41,[84,112,162],.23*(1-u*.68))
    p.line(...prev,...end,b,b*.92,tint,.95)
    p.line(prev[0]+b*.57,prev[1],end[0]+b*.58,end[1],b*.28,b*.21,tip,.72)
    if(i===n&&head){
      // A frost-glazed seed head has paired scales with fine awns.
      const length=(.13+R()*.18)*h,side=R()>.5?1:-1
      let q=end
      for(let j=0;j<13;j++){
        const f=j/13,d=(j%2?1:-1),t=angle+f*.39*side
        const next=[q[0]+sin(t)*length/13,q[1]-cos(t)*length/13]
        const extent=length*(.23+R()*.15)*(1-.66*f)
        const theta=t+d*(.13+.38*R())
        const a=[q[0]+sin(theta)*extent,q[1]-cos(theta)*extent]
        const c=grad(color,tip,(d>0?.46:.02)+.52*R())
        p.line(...q,...next,b*.94,b*.72,tip)
        p.line(...q,...a,.54+b*.86,.31,c)
        p.line(...a,a[0]+sin(theta)*extent*.71,a[1]-cos(theta)*extent*.71,.23,.09,tip)
        if(R()>.52)p.oval(a[0]+.31,a[1],.71,.56,[255,249,230],.86)
        q=next
      }
    }
    prev=end;shadow=shade
  }
  p.oval(x,y,3.8*b0,1.66*b0,[66,89,132],.53,.92)
  p.oval(x+2*b0,y+1,b0*3,b0*1.6,[254,235,209],.53,.91)
}
// Wind deposits an uneven layer over the larger drifts. Resolve the porous
// surface here so the small shadows stay in place as the camera travels.
function powderBed(p,wide){
  const {s,w,h,cover}=p
  const start=floor((wide?630:569)*s),n=h-start
  const depth=new Float32Array(w*n),dunes=new Float32Array(w*n),rng=seed(wide?1883:9024)
  for(let j=0;j<n;j++){
    const y=(j+start)/s-60
    for(let i=0;i<w;i++){
      const x=i/s-320,k=j*w+i
      const wind=y+.096*x+fractal(x*.006,y*.011,3)*6
      const drift=fractal(x*.009,wind*.029,3,.43)
      const v=wind+.85*drift+.57*noise(x*.113,y*.24)
      const crease=fractal(x*.014,v*.097,4,.46)
      const clumps=fractal(x*.069,v*.23,4,.56)
      const grains=fractal(x*.31,y*.54,3,.63)
      // The breeze packs the exposed ridges. Small tufts of fresh powder
      // remain rougher in the lee of the ridge and flatten into the hollows.
      const soft=ramp(-.97,.91,drift+.22*clumps)
      const ridge=.96*crease-.66*abs(crease-.3)
      // Wind pulls a thin cap of fresh snow over older, rounded drifts.
      // Build a broad slope on the windward side and an abrupt lee face.
      const flow=fractal(x*.0091,(wind+.095*x)*.027,3,.4)+.065*clumps
      const bank=ramp(-.19,.25,flow)*ramp(1.63,.19,flow)
      const raised=fractal(x*.023,(v+.049*x)*.073,3,.47)
      const scallop=ramp(-.19,.32,raised)*ramp(1.17,.23,raised)
      const mass=6.9*bank*(.56+.48*soft)+scallop*(.93+2.55*soft)
      dunes[k]=mass
      depth[k]=ridge*(.25+soft*.64)+(.57+.65*soft)*
        (.61*clumps+.43*grains+.24*(rng()-.5))+.37*drift+.64*mass
    }
  }
  const rays=[1,2,4,7,12,19,30].map(d=>[d,d-round(d*(wide?.23:.176))*w])
  for(let j=8;j<n-7;j++){
    const y=(j+start)/s-60,focus=ramp(544,842,y)
    if(!focus)continue
    for(let i=10;i<w-30;i++){
      const u=(j+start)*w+i
      if(cover[u]<.998)continue
      const k=j*w+i,b=u*3,q=depth[k]
      const beam=ramp(141,237,p.p[b])
      // Sample the local horizon from the crystal toward the sun. Wide
      // occluders dim the direct light while blue sky fills tiny cavities.
      let horizon=-1
      for(const [d,offset] of rays){
        const slope=(depth[k+offset]-q-.205*d)/(1+.22*d)
        if(slope>horizon)horizon=slope
      }
      const normal=(depth[k-1]-depth[k+1])+.29*(depth[k+w]-depth[k-w])
      const shade=ramp(-.15,.85,horizon)
      const sky=q-.25*(depth[k-w]+depth[k-1]+depth[k+1]+depth[k+w])
      const turn=Math.tanh(normal*.85)
      const factor=.09+focus*.91
      const scatter=(turn*9.1+sky*11.3+(q-.64*dunes[k])*3.2)*(.73+.32*beam)
      const slope=(dunes[k-7+w]-dunes[k+7-w])*.16+(dunes[k+6*w]-dunes[k-6*w])*.043
      const face=Math.tanh(slope)
      const direct=(.24-shade)*(8.3+16.8*beam)+face*(8.8+15.3*beam)
      const spark=rng()**74*max(0,turn+.39)*(72+beam*92)
      const brightness=(scatter+spark)*factor
      p.p[b]+=brightness+direct*factor
      p.p[b+1]+=brightness*.95+direct*factor*.81
      p.p[b+2]+=brightness*.89+direct*factor*.42
    }
  }
}
// A narrow band of high frequencies survives the lens at the plane of
// focus. Limit the response to local contrast to avoid rings at shadows.
function crystals(p){
  const {w,h,s}=p
  const field=p.p
  const start=floor((597+60)*s)
  const green=new Float32Array(w*(h-start))
  for(let k=0;k<green.length;k++)green[k]=field[3*(k+start*w)+1]
  for(let j=3;j<h-start-3;j++){
    const y=j/s+597
    const gain=ramp(598,777,y)*(1-.24*ramp(992,1120,y))
    for(let i=3;i<w-3;i++){
      const k=j*w+i,q=k+w*start
      if(p.cover[q]<1)continue
      const x=green[k]
      const near=.25*(green[k-1]+green[k+1]+green[k-w]+green[k+w])
      const far=.25*(green[k-3-w]+green[k+3+w]+green[k+2-3*w]+green[k-2+3*w])
      const edge=clamp(x-near,-14,18),relief=clamp(x-far,-24,24)
      const sparkle=ramp(12,37,x-near)*ramp(148,234,x)
      const crisp=(.63*edge+.41*relief+sparkle*19)*gain
      field[q*3]+=crisp
      field[q*3+1]+=crisp*.93
      field[q*3+2]+=crisp*.84
    }
  }
}
// A few ledges catch the sun at grazing angles where the wind has scoured
// the surface. Broken edges soften as they recede from the focus plane.
function ripples(p,R){
  const {s,w,h}=p
  for(let n=0;n<380;n++){
    const x0=R()*2670-338,y0=654+R()*498
    const width=23+R()**2*204,depth=.46+R()**2*7.7
    const strength=.046+.34*R()**1.8
    const rise=(R()-.56)*.14-.108
    for(let i=max(0,ceil((x0+320-width)*s));i<min(w,(x0+320+width)*s);i++){
      const x=i/s-320,dx=x-x0,t=dx/width
      const warp=fractal(x*.033,n,4,.58)*.84+fractal(x*.008,y0*.14,3)*2.1
      const y=y0+dx*rise+warp+3*t*t
      const b=1-t*t,step=depth*b*(.81+.38*noise(x/18,n))
      const q=strength*ramp(600,961,y0)*b*ramp(-.63,.43,noise(x/33,n)+.18*warp+.11)
      const j0=(y+60)*s
      for(let j=max(0,floor(j0-step*s));j<min(h,j0+step*s*3);j++){
        const f=(j-j0)/s/max(.05,step)
        const a=q*(f<0?ramp(-1,0,f):ramp(3,0,f))
        if(a<=.001)continue
        const k=(j*w+i)*3
        const c=p.p.subarray(k,k+3)
        const tone=f<0?plus(c,[38,33,23]):tint(c,.87+.065*ramp(.04,1.3,f))
        p.pixel(k,tone,a)
      }
    }
  }
}
export function crust(p,name){
  const wide=name==='range',R=seed(wide?653:5372)
  const {s,w,h}=p
  powderBed(p,wide)
  ripples(p,R)
  crystals(p)
  for(let k=0;k<20000;k++){
    let x=R()*2560-320,y=R()*496+650
    let size=.19+R()**6*.84
    let light=p.p[3*(min(h-1,round((y+60)*s))*w+min(w-1,round((x+320)*s)))]
    let a=(.13+R()*.6)*ramp(640,980,y)*ramp(100,220,light)
    p.oval(x,y,size*1.7,size,[255,253,237],a)
  }
  let patches=wide?[[78,683,46],[1742,656,39],[1875,679,57],[2061,746,43],[2044,1027,82],[57,1123,93],[-61,892,37]]:[[76,632,56],[199,589,31],[1291,571,29],[1689,677,49],[1821,705,56],[1952,722,48],[1893,1027,67],[1728,1051,36],[-164,972,81]]
  for(let [x,y,t] of patches){
    const clumps=2+floor(R()*4)
    for(let n=0;n<clumps;n++){
      const u=x+(R()-.5)*t*2.7,v=y+R()*27,h=t*(R()*.87+.34),slope=R()*.63-.51
      for(let j=0;j<3+R()*5;j++){
        const split=(R()-.5)
        stem(p,R,u+split*18,v+R()*3,h*(.18+R()*.99),slope+split*1.29)
      }
    }
  }
}
