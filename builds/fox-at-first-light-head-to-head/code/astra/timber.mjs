import {Layer,min,max,sqrt,sin,cos,abs,exp,PI,floor,round,hypot,clamp,mix,ramp,grad,tint,plus,offset,seed,noise,fractal} from './raster.mjs'

// A fir is built in whorls about a slightly bowed leader. The weight on
// each radial bough sets both its sag and how much snow it still carries.
function fir(p,R,x,y,h,air,cover,lit,wood){
  const scale=h/254,lean=h*(R()-.56)*.102,arc=h*.014*(R()-.5)
  const width=h*(.101+R()*.106),strata=round(13+R()*14+min(9,h*.025))
  const blue=wood?[122,156,190]:[137,167,197]
  const bark=grad([40,41,49],blue,air)
  const needles=grad(grad([13,32,49],[35,66,74],R()),blue,air)
  const cold=grad([89,121,160],[175,202,225],air)
  const warm=grad([195,210,220],[255,205,137],lit)
  const gap=R()*.29,thin=.73+.38*R()
  const at=t=>x+lean*(1-t)+arc*sin(t*8)
  const branches=[]
  for(let i=0;i<strata;i++){
    const t=(i+.28+R()*.61)/strata,phi=i*2.39996+.51*R()
    const n=3+floor(3*R()+t)
    const length=width*(.054+1.06*t**thin)*(.71+.53*R())
    for(let b=0;b<n;b++){
      const direction=phi+(b+R()*.58)*2*PI/n
      const u=cos(direction),v=sin(direction)
      if(R()<gap*t&&t>.08)continue
      const span=length*(.56+.53*R())
      const snow=clamp(cover*(.45+R()*.98)-t*.14)
      const sag=span*(.11+.69*R()+snow*.31)-scale*2.5
      const energy=clamp((u*.92-v*.47)*.76+.18+(R()-.5)*.51)
      branches.push({x:at(t),y:y-h*(1-.955*t),u,v,span,energy,snow,sag,t})
    }
  }
  branches.sort((a,b)=>a.v*a.span-b.v*b.span)
  function leader(){
    for(let i=0;i<14;i++){
      const t=i/14,T=t+1/14
      const r=scale*(.48+3.46*t)
      p.line(at(t),y-h+h*t,at(T),y-h+h*T,r,r+.55,bark)
      p.line(at(t)+r*.67,y-h+h*t,at(T)+r*.76,y-h+h*T,r*.29,r*.31,grad(bark,warm,.39))
    }
  }
  let drawn=false
  for(const b of branches){
    if(!drawn&&b.v>0){leader();drawn=true}
    const {x,y,u,v,sag,span,energy,snow,t}=b
    let a=x,g=y
    const n=max(3,round(4+span*.179)),curl=span*(.16+.48*R())
    const sun=clamp((1-t*.54)*energy*(.35+.65*lit))
    const color=grad(needles,[177,129,76],sun*.73)
    const cap=grad(cold,warm,clamp(.24+sun+.14*R()))
    const weight=scale*(.68+R()*1.23)
    const lay=R()<snow
    for(let j=1;j<=n;j++){
      const s=j/n,r=.79+.35*sin(s*PI)-.45*s
      const X=x+span*(s*u+.069*v*sin(s*PI*2))
      const Y=y+s*(sag+.15*v*span)-curl*s**3
      p.line(a,g,X,Y,weight*(1-.7*s)+.29,.35,bark)
      for(let d=-1;d<=1;d+=2){
        const len=(1.87+span*(.117+.24*R()))*r
        const dx=(.18*u+d*(.19+.65*abs(v)))*len
        const dy=len*(.48+R()*.58)+.78*scale
        const c=offset(color,(R()-.49)*23)
        p.line(a,g,a+dx,g+dy,weight*.86+.39,.17,c,.96)
        for(let l=0;l<5;l++){
          const f=R(),U=a+dx*f,V=g+dy*f
          const length=(1.3+scale*R()*4.6)*(1-.59*f)
          const light=sun*R()*ramp(-.87,.67,d*.41-u*.1)
          const tip=grad(c,[204,176,112],light*.73)
          p.line(U,V,U+(R()-.43)*length*1.77,V+length*(.24+R()),.44+.35*scale,.14,tip,.96)
        }
      }
      if(lay&&R()>.089||R()<snow*.29){
        const depth=scale*(.79+snow*2.1)*(.68+.65*R())*r
        const lift=.56*depth
        const c=offset(cap,noise(a*.36,g*.23)*12)
        p.line(a,g,X,Y,depth*1.26+.2,depth*.94,cold,.89)
        p.line(a,g-lift,X,Y-lift,depth*.89,depth*.57,c,.98)
        if(sun>.35)p.line(a,g-depth,X,Y-depth,.58*depth,.1,warm,sun)
        if(depth>1.3){
          const f=.23+.58*R()
          p.oval(mix(a,X,f),mix(g,Y,f)-.85*depth,depth*1.11,depth*.81,c,.91,.58)
        }
      }
      a=X;g=Y
    }
  }
  p.line(at(0),y-h+4*scale,at(0)-scale,y-h-5*scale,.66*scale,.13,needles)
}

function apron(p,x,y,s,key,light){
  const w=s*1.61,h=s*.167
  for(let i=max(0,round((x-w+320)*p.s));i<min(p.w,round((x+w+320)*p.s));i++){
    const X=i/p.s-320,u=(X-x)/w
    const crest=y-(1-u*u)*h*(1.12+.25*fractal(X/29,key,4))
    const base=y+(.73+.32*noise(X/31,key))*h
    for(let j=round((crest+60)*p.s);j<(base+60)*p.s;j++){
      const v=(j/p.s-60-crest)/max(1,base-crest)
      const side=ramp(-.71,.89,u+.25*noise(X/31,key+6)-v)
      const col=grad([120,155,201],[253,225,182],light*(.21+.79*side))
      const alpha=ramp(1,.52,abs(u))*ramp(.98,.13,v)
      p.pixel(3*(j*p.w+i),offset(col,(.23-v)*34),alpha)
    }
  }
}

// A patch of russet seed heads, fine red stems and rime behind the fallen
// trunks. Project their shadows onto the long slope to the left.
function alder(p,R,x,y,h,light){
  const root=grad([50,67,86],[141,67,25],light)
  const frost=grad([158,188,216],[255,222,166],light)
  const sun=grad([130,88,58],[234,146,49],light)
  function shoot(x,y,len,theta,r,l){
    for(let j=0;j<5;j++){
      theta+=(R()-.5)*.69
      const X=x+sin(theta)*len*.2,Y=y-cos(theta)*len*.2
      const t=mix(r,.13,(j+1)*.2)
      p.line(x,y,X,Y,t+.21,t,root,.94)
      if(R()<.72)p.line(x+.24,y-t,X+.27,Y-t,t*.52,.14,frost,.86)
      if(l>0&&R()<.52)shoot(X,Y,len*(.26+R()*.32),theta+(R()-.5)*2.22,t*.73,l-1)
      if(!l&&R()>.61){
        const d=R()>.5?1:-1
        p.line(X,Y,X+2.7*d,Y+4.8,1.36,.1,sun,.94)
        p.oval(X,Y,1.08,.94,frost,.87)
      }
      x=X;y=Y
    }
  }
  for(let j=0;j<11;j++){
    const a=R()-.5,X=x+a*h*.46,H=h*(.46+.63*R())
    p.line(X,y,X-H*1.92,y+.24*H,1.47,.16,[67,104,155],.43)
    shoot(X,y,H,a*1.96,1.47,2)
  }
  apron(p,x,y+5,h*.45,x,light)
}

function woodline(p,third){
  const R=seed(third?5918:8716)
  const groups=third?[[77,462,298],[548,411,286],[746,411,136],[1280,433,143],[1548,427,313],[2034,396,239]]:
    [[-21,422,301],[439,425,285],[614,448,163],[1128,428,139],[1420,410,319],[1657,452,200],[2118,433,341]]
  for(let [x,y,h] of groups){
    const l=ramp(20,1520,x)
    for(let n=0;n<5;n++){
      const u=x+(R()-.5)*199,v=y+R()*43-32,H=h*(.4+R()*.56)
      fir(p,R,u,v,H,.57+.14*R(),.46+.32*R(),.31+.46*l,true)
      apron(p,u,v+5,H*.33,u,l)
    }
  }
  p.blur(1.43,718)
  for(const [x,y,h] of groups){
    const l=.27+.72*ramp(135,1480,x)
    p.line(x,y,x-1.42*h,y+h*.147,h*.052,h*.021,[75,106,158],.29)
    fir(p,R,x,y,h,.31+.13*R(),.53+.31*R(),l,true)
    apron(p,x,y+8,h*.43,x,l)
  }
  for(let [x,y,h] of [[85,450,78],[318,463,114],[598,460,55],[738,442,61],[1051,434,75],
    [1272,459,98],[1532,479,125],[1746,441,71],[2070,444,93]]){
    const u=third?x*1.13-133:x
    alder(p,R,u,y,h,.29+.65*ramp(130,1520,x))
  }
  p.blur(.84,712)
}
function timberline(p){
  const R=seed(6574)
  // The clearing sits above the edge of another stand. Old leaders rise
  // through the inversion near the valley floor, with young trees below.
  const hazy=seed(3553)
  for(let i=0;i<83;i++){
    const u=hazy()*2570-325
    const h=(112+hazy()*108)*(.69+.31*ramp(64,832,abs(u-963)))
    const y=645+19*noise(u/103,22)+47*hazy()
    fir(p,hazy,u,y,h,.57+.14*hazy(),.28+.29*hazy(),.19+.44*ramp(240,1704,u),false)
  }
  for(let i=0;i<p.w;i++){
    const x=i/p.s-320
    const rim=498+29*sin(x/166+2)+28*fractal(x/153,51,3)
    const tint=grad([160,193,229],[255,214,177],ramp(400,1812,x)*.58)
    for(let j=round((rim-30)*p.s);j<min(p.h,(rim+146)*p.s);j++){
      const y=j/p.s-60,local=(y-rim+16*noise(x/51,y/19))*.021
      const swirl=fractal((x-.72*y)/124,y/19,4)
      const cloud=ramp(-.47,.84,swirl+.43*noise(x/107,6))
      p.pixel(3*(j*p.w+i),tint,exp(-local*local)*(.106+cloud*.239))
    }
  }
  // Form a saddle between projecting spurs. Leave a clear sight line to the
  // distant valley and break the skyline with a few isolated tall leaders.
  const groups=[[-143,345,14],[94,255,9],[303,227,7],[467,176,6],[754,129,4],
    [1178,146,3],[1402,237,9],[1587,286,9],[1781,327,16],[2088,319,17]]
  for(let i=0;i<2;i++){
    for(let [x,h,count] of groups){
      const light=.23+.73*ramp(98,1827,x)
      for(let n=0;n<count;n++){
        const X=x+R()*219-109,Y=654+R()*59+19*sin(X*.0043)
        const height=h*(.59+.47*R())*(i===0?1:.91)
        fir(p,R,X,Y,height,i===0?.34:.133,(i===0?.32:.44)+R()*.27,light,false)
      }
    }
    if(i===0)p.blur(.62)
  }
}
export function timber(name){
  const p=new Layer()
  if(name==='range')timberline(p)
  else woodline(p,name==='catch')
  p.save(name+'Timber')
}
