import {min,max,sqrt,sin,abs,exp,pow,ceil,round,clamp,mix,ramp,grad,tint,plus,offset,seed,noise,fractal} from './raster.mjs'
import {ridgeLight} from './ridge-light.mjs'
// A transect runs from the remote crest, down a rib or gully and out
// onto the apron. Each pair is horizontal position and drop from the sky.
const ridges=[
  [-360,305,-360,407,-360,512],[-163,224,-207,348,-241,496],
  [-88,174,-138,279,-167,443],[-34,187,-81,332,-92,483],
  [28,168,-9,284,-36,431],[53,154,29,314,17,475],
  [82,113,44,212,20,390],[96,108,59,188,47,341],
  [134,165,148,340,155,479],[160,171,207,285,230,438],
  [175,201,226,333,246,477],[222,210,239,319,265,448],
  [237,251,251,349,279,463],[302,370,278,475,291,558],
  [328,276,308,397,310,525],[378,219,322,368,330,476],[392,179,344,320,348,492],
  [417,166,366,337,353,458],[450,99,405,255,396,374],
  [476,109,442,267,441,429],[493,157,449,333,454,469],
  [517,106,464,232,472,368],[533,85,477,244,489,415],
  [551,75,491,155,506,317],[576,52,508,133,541,269],
  [619,122,625,306,637,443],[645,142,677,256,697,369],
  [662,169,688,282,728,437],[680,152,701,299,751,414],
  [699,221,748,339,801,459],[735,238,764,318,820,414],[748,260,796,359,838,468],
  [805,341,828,428,855,508],
  [852,268,842,347,868,479],[888,231,864,342,879,470],[919,157,883,291,889,415],
  [946,146,927,327,920,465],[970,159,947,302,930,436],[1004,139,972,259,938,404],
  [1021,91,985,211,952,339],[1053,109,1029,260,991,428],
  [1089,77,1040,195,1000,331],[1124,55,1063,220,1038,419],
  [1148,26,1082,132,1052,295],[1160,32,1091,154,1068,319],[1190,-3,1105,98,1088,250],
  [1223,9,1159,162,1126,316],[1244,53,1198,206,1189,379],[1276,66,1234,204,1274,332],
  [1304,111,1288,277,1372,467],[1351,107,1340,202,1451,330],
  [1377,128,1433,271,1534,368],[1397,184,1478,328,1586,439],
  [1435,194,1509,301,1635,397],[1556,298,1593,380,1671,465],
  [1690,222,1690,342,1692,431],[1950,301,1950,411,1940,500],
  [2280,355,2280,468,2280,560]
]
// The lower spurs cross the saddles at different depths.
const spurs=[
  [-360,334,-360,409,-360,587],[-117,226,-181,343,-189,478],
  [-31,179,-34,253,-65,382],[40,229,71,310,139,446],
  [65,239,124,359,176,478],[116,257,162,352,218,427],
  [151,265,231,350,312,435],[244,307,307,412,359,515],
  [290,321,349,379,378,436],[390,357,402,472,419,581],
  [445,358,452,395,478,510],[586,277,480,358,489,464],
  [635,309,562,406,530,501],[688,286,599,380,577,452],
  [747,284,631,367,615,475],[806,257,731,376,674,463],
  [862,274,803,361,711,480],[933,235,863,339,761,411],
  [981,259,929,389,882,507],[1043,291,1028,366,977,438],
  [1076,282,1120,386,1142,489],[1226,361,1197,429,1202,515],
  [1282,318,1294,389,1286,462],[1331,307,1322,405,1323,486],
  [1452,243,1397,339,1337,435],[1555,218,1460,307,1387,451],
  [1610,233,1581,383,1502,449],[1656,181,1601,277,1557,362],
  [1810,227,1815,368,1790,442],[2280,359,2280,484,2280,576]
]
function horizon(p){
  const {w,h,s}=p
  for(let j=0;j<h;j++){
    const y=j/s-60,sky=grad([36,84,151],[255,204,171],ramp(-113,315,y))
    for(let i=0;i<w;i++){
      const x=i/s-320,glow=exp(-((x-2090)**2/670000+(y-266)**2/180000))
      p.pixel(3*(j*w+i),grad(sky,[255,246,208],glow*.91))
    }
  }
  for(let layer=0;layer<3;layer++){
    for(let i=0;i<w;i++){
      const x=i/s-320,top=249+layer*52+fractal(x/102+44,layer*4,7,.54)*41
      let col=grad([152,145,179],[255,188,153],clamp(.21+x/3200+noise(x/80,layer)*.26))
      for(let j=round((top+60)*s);j<680*s;j++)p.pixel(3*(j*w+i),offset(col,(j/s-top)*.09-layer*14))
    }
  }
}
function transect(rows,z){
  const t=min(1,z/138),u=clamp((z-138)/242)
  return rows.map(([x,y,a,b,c,d])=>[
    mix(x,a,t)+(c-a)*u,mix(y,b,t)+(d-b)*u+max(0,z-380)*.93
  ])
}
function relief(p,rows,near){
  const {w,s}=p,R=seed(3742)
  // Extra depth samples keep the striations narrow on nearly vertical walls.
  const steps=near?1:2,density=steps*s,line=steps*w
  const D=ceil((near?479:576)*density),field=new Float32Array(w*D)
  for(let j=0;j<D;j++){
    const z=j/density-16,profile=transect(rows,max(0,z))
    let l=1
    for(let i=0;i<w;i++){
      const x=i/s-320,k=j*w+i
      const surge=fractal(x*.014+7,z*.019,4,.5)
      const u=x+surge*7+fractal(x*.058,z*.049,5,.55)*3.2
      while(l<profile.length-1&&u>profile[l][0])l++
      while(l>1&&u<profile[l-1][0])l--
      const [a,b]=profile[l-1],[c,d]=profile[l]
      const face=(d-b)/(c-a)
      const level=b+(u-a)*face
      const root=mix(rows[l-1][0],rows[l][0],(u-a)/(c-a))
      const rift=mix(u,root,.73)+9*noise(x*.011,z*.014)
      const flute=abs(fractal(rift*.046,z*.009,6,.51))
      const bedding=fractal(x*.028,(level+.32*x+4*surge)*.149,4,.46)
      const flake=fractal(x*.24+34,z*.23,3,.48)
      const stone=(.78+.22*ramp(.21,1.3,abs(face)))*(1-.41*ramp(156,353,level))
      const talus=ramp(12,82,z)
      let y=level+min(0,z)*-2.8+fractal(x*.031,z*.023+44,5,.54)*(near?5.3:4.3)
      y+=stone*((flute-.46)*(6+18*talus)+bedding*1.8+flake*1.4)
      field[k]=y
    }
  }
  // Sweep a shadow ray backwards over the ridge to the low eastern sun.
  const penumbra=new Float32Array(w*D)
  for(let j=0;j<D;j++)for(let i=w-1;i>=0;i--){
    const k=j*w+i
    const at=k+1-min(steps-1,j)*w
    const limit=i===w-1?999:mix(penumbra[at],penumbra[at-(j>=steps?w:0)],.52*steps-(steps-1))
    penumbra[k]=min(field[k],limit+.34/s)
  }
  const bounce=ridgeLight(field,penumbra,w,D,s,steps,near)
  function slope(k,n){
    const u=(field[k+n]-field[k-n])*s/(2*n)
    const v=(field[k+n*line]-field[k-n*line])*s/(2*n)
    return 1/sqrt(1+u*u+v*v)
  }
  for(let i=14;i<w-14;i++){
    const x=i/s-320
    let last=570
    for(let j=D-1-4*steps;j>=4*steps;j--){
      const k=j*w+i,y=field[k],z=j/density-16
      if(y>=last)continue
      const dx=(field[k+1]-field[k-1])*s*.5,dz=(field[k+w]-field[k-w])*density*.5
      const ny=1/sqrt(1+dx*dx+dz*dz)
      const gx=(field[k+4]-field[k-4])*s/8,gz=(field[k+line*4]-field[k-line*4])*s/8
      const sy=1/sqrt(1+gx*gx+gz*gz)
      const sun=clamp((dx+.34-.52*dz)*ny),cast=1-ramp(.01,2.1,y-penumbra[k])
      const outlook=clamp((gx+.34-.52*gz)*sy)
      const powder=fractal(x*.096,z*.074,4)
      const crest=fractal(x*.028,z*.027,3)
      const dip=j<14*steps||j>=D-14*steps?sy:slope(k,14)
      const frost=ny*.21+sy*.35+dip*.44+.073*powder+.080*crest+.125*ramp(133,322,y)
      const alpenglow=near?.1*(1-ramp(195,300,y)):1-ramp(121,266,y+fractal(x/157,3.8)*24+13*noise(x*.022,z*.031))
      const light=clamp((.36+.55*sqrt(sun)+.36*outlook)*cast+.20*outlook)
      const air=grad(near?[135,158,196]:[147,167,210],[249,191,169],ramp(720,2240,x)*.59)
      const haze=near?.26+.68*ramp(232,405,y+noise(x/179,3)*18):.05+.87*ramp(112,349,y+noise(x/179,3)*18)
      const energy=bounce(i,j)
      const bounceGain=energy.map((a,k)=>clamp(sqrt(a/[.325,.397,.578][k]),.46,1.52))
      // Snow settles on the outcrops and on the shelves between tilted beds.
      for(let b=max(0,round((y+60)*s));b<round((last+60)*s);b++){
        const Y=b/s-60,tilt=Y+.33*x+15*noise(x*.011,Y*.013)
        const fracture=fractal(x*.049,tilt*.23,4,.52)
        const seam=fractal(x*.017,tilt*.084,4,.52)
        const debris=fractal(x*.263,Y*.174,3,.54)
        const snow=ramp(.36,.51,frost+.116*fracture+.074*seam+.055*debris+.06*alpenglow-(near?.26:0))
        let col=near?grad([49,64,103],[121,150,194],snow):grad([40,40,67],[166,188,227],snow)
        col=tint(col,.63+.35*sy+.23*ny+.09*powder+.12*crest+.055*fracture+.05*debris)
        for(let l=0;l<3;l++)col[l]*=mix(1,bounceGain[l],.73)
        const peach=grad([212,78,56],[255,133,83],snow)
        const bright=grad(peach,[255,226,164],clamp(sun*.67+outlook*.43+.12*seam)*(.46+.54*snow))
        col=grad(col,[248,126,133],alpenglow*(.064+.148*snow+.14*outlook))
        col=grad(col,bright,alpenglow*light)
        col=plus(col,[33,9,2],alpenglow*light*(.43+.57*snow))
        col=grad(col,air,haze)
        p.pixel(3*(b*w+i),offset(col,(R()-.5)*8+6*debris))
      }
      last=y
    }
  }
}
// Sunlit windblown snow peels from the crest toward the left.
function spindrift(p,x,y,length,weight){
  const {s,w}=p
  for(let i=round((x-length+320)*s);i<(x+339)*s;i++){
    const u=i/s-320,t=(x-u)/length
    const top=y-32*t+26*t*t+noise(u*.041,y)*t*9
    for(let j=max(0,round((top+8)*s));j<(top+112)*s;j++){
      const v=j/s-60,h=v-top
      const wisp=fractal(u/35,v/11,5,.57)
      const band=(h+wisp*6)/(6+14*abs(t))
      const cloud=exp(-band*band)*ramp(-.1,.03,t)*ramp(.97,0,t)
      const opacity=weight*cloud*clamp(.7+wisp*.46+noise(u*.3,v*.3)*.16)
      p.pixel(3*(j*w+i),grad([255,158,105],[255,232,193],ramp(20,-27,h)),opacity)
    }
  }
}
function alpine(p){
  horizon(p)
  relief(p,ridges,false)
  spindrift(p,96,109,91,.38)
  spindrift(p,575,52,137,.49)
  spindrift(p,1191,-3,142,.52)
  spindrift(p,1350,106,88,.31)
  relief(p,spurs,true)
  const {w,s}=p
  for(let i=0;i<w;i++){
    const x=i/s-320,base=356+32*sin(x*.009)+noise(x/153,6)*17
    const light=grad([168,189,228],[255,208,184],ramp(360,1900,x)*.8)
    for(let j=round((base-44)*s);j<(base+169)*s;j++){
      const y=j/s-60,swirl=fractal(x*.008,y*.047,5,.53)
      const mist=exp(-(((y-base+swirl*13)/40)**2))*(.21+.085*swirl)
      p.pixel(3*(j*w+i),light,mist)
    }
  }
}
export function spruce(p,R,x,y,h,c,light,snow,detail){
  const w=h*(.096+R()*.12),dx=h*(R()-.5)*.11
  let tip=x+dx,top=y-h
  p.line(x,y,tip,top,h*.019,.16,c)
  let n=ceil(min(60,h*.71+4))
  for(let j=n;j>=1;j--){
    let t=j/n,v=top+h*t*.92,u=x+dx*(1-t),b=w*(.15+.93*t)*(.63+R()*.42)
    for(let d=-1;d<=1;d+=2){
      let len=b*(.38+R()*.62),a=u+len*d,e=v+len*(.25+R()*.66)
      const tone=grad(c,light,(d>0?.49:.08)*R())
      p.line(u,v,a,e,max(.31,len*.25),.11,tone)
      if(detail&&len>2.2){
        for(let l=0;l<7;l++){
          const f=R(),X=mix(u,a,f),Y=mix(v,e,f)
          p.line(X,Y,X+len*d*.17,Y+len*(R()*.56-.14),len*.092,.19,tone)
        }
      }
      if(R()<snow)p.line(u,v-h*.011,a,e-h*.009,max(.27,len*.134),.21,grad(tone,light,.36+R()*.49),.79)
    }
  }
}
// Corridors of exposed snow run down the sides of each spur. The same
// coordinates determine where firs are rooted and how tall they can grow.
function chute(x,y,l){
  const slant=l%2?.76:-.7
  const u=x+y*slant+37*noise(x/101,y/82+l)
  const v=y+26*noise(x*.012,l+y*.009)
  const g=fractal(u/97,l*11+v/167,4,.46)
  return ramp(.32,.82,g+.12*noise(u/11,y/19))*(.4+.6*ramp(0,4,l))
}
function forest(far,middle,close){
  const R=seed(743)
  for(let l=0;l<10;l++){
    const p=l<4?far:l<7?middle:close
    let f=l/9
    let base=336+f*334+82*(1-f)**2
    const crossing=(l%2?1:-1)*(.034+f*.036)
    const ridge=x=>base+(41+16*f)*fractal(x/391+31,1.58*l,5)
      +43*sin(x/281+l*1.4)-abs(x-952)*(.06+.059*f)+(x-936)*crossing
    const shade=grad([126,149,186],[19,41,69],pow(f,.8))
    const bright=grad([237,193,186],[126,156,182],f)
    const m=6+f*f*79
    for(let i=0;i<p.w;i++){
      const x=i/p.s-320,y=ridge(x)
      const exposure=ramp(-.3,.57,(ridge(x+41)-ridge(x-41))/82)
      const ledge=grad([126,159,199],[251,203,175],exposure**2*.63)
      for(let j=round((y+60)*p.s);j<p.h;j++){
        const d=j/p.s-60-y
        const twig=noise(x*.143,d*.081)
        const cover=noise((x-.3*d)*.038,d*.041+l)*.089+.063*twig
        const c=grad(shade,bright,clamp(.042+.088*exposure+cover))
        const opening=chute(x,d+y,l)*(.6+.25*twig+.14*exposure)
        p.pixel((j*p.w+i)*3,grad(c,ledge,opening))
      }
    }
    const rows=max(5,ceil(124/(.53*m)))
    for(let row=0;row<rows;row++){
      for(let x=-330;x<2260;x+=.6+(R()+.3)*m*(row<5?.122:.263)){
        const y=ridge(x)+row*m*.53+R()*m*.48
        if(y>740+m*1.35)continue
        const glade=fractal((x+y*.6)/67,l+y*.015,3)
        const gap=chute(x,y,l)
        const h=m*(.32+R()*.79)*(1+.3*noise(x*.04,l))*(1+.29*glade)*(1-.73*gap)
        const exposure=ramp(-.3,.66,(ridge(x+35)-ridge(x-35))/70)
        if(gap>.16&&R()<gap*.97)continue
        const col=grad(shade,bright,clamp(R()*.225+.17*exposure-.074*glade+.08*noise(x*.02,l+y*.045)))
        const beam=ramp(.12,.79,noise((x+y*2.35)*.0057,l))*(.23+.77*exposure)
        const lit=grad(bright,[255,200,143],beam*.96)
        spruce(p,R,x,y,h,grad(col,lit,beam*.129),lit,.087+.3*f+.18*beam,l>=7)
      }
    }
    const glow=grad([184,203,228],[141,178,215],f)
    for(let j=round(239*p.s);j<800*p.s;j++){
      const y=j/p.s-60
      for(let i=0;i<p.w;i++){
        const x=i/p.s-320
        const air=y-base+sin(x/191+l)*21+noise(x/149,l)*35-crossing*(x-937)
        const hollow=fractal((x+.45*y)*.006,l*37+y*.026,3)
        const mist=ramp(-76,79,air+38*hollow)
        const warmth=ramp(920,2200,x)*.88
        p.pixel((j*p.w+i)*3,grad(glow,[255,210,175],warmth),mist*(.16+.29*(1-f)))
      }
    }
  }
  const p=close,near=seed(1172)
  for(let i=0;i<520;i++){
    let x=near()*2620-339,edge=abs(x-980)/1080
    let y=681+noise(x/174,10)*30+near()*33
    let tall=(71+near()*88)*(.74+edge*.51)
    spruce(p,near,x,y,tall,grad([21,45,73],[67,98,118],near()),[155,179,211],.29,true)
  }
  // Nearer trees interrupt the long bands of haze toward the valley floor.
  const outskirts=seed(4782)
  for(let [center,h,count] of [[-60,295,10],[210,242,6],[389,161,4],[1314,174,5],[1582,248,7],[1771,217,5]]){
    for(let j=0;j<count;j++){
      const x=center+outskirts()*175-88,y=644+outskirts()*41
      const frost=grad([129,157,191],[241,192,139],ramp(970,1920,x)*.76)
      const col=grad([18,37,64],[56,84,108],outskirts())
      spruce(p,outskirts,x,y,(.51+.61*outskirts())*h,col,frost,.33,true)
    }
  }
  // Keep the sunlit cliffs sharp above the haze on the distant tree line.
  const extent=round(490*far.s),stride=far.w*3
  const peaks=far.p.slice(0,extent*stride)
  far.blur(.46,760)
  for(let j=0;j<extent;j++){
    const keep=.77*ramp(490,300,j/far.s)
    for(let i=j*stride;i<(j+1)*stride;i++)far.p[i]=mix(far.p[i],peaks[i],keep)
  }
  middle.blur(.7,790)
  close.blur(.46,790)
}
export function range(far,middle,close){
  alpine(far)
  console.log('Peaks')
  forest(far,middle,close)
  console.log('Valley')
}
