import {grooming} from './grooming.mjs'
import {snowOnFur} from './coat-snow.mjs'
import {min,max,sqrt,sin,cos,abs,exp,pow,PI,floor,ceil,round,hypot,atan2,clamp,mix,ramp,add,sub,times,ma,dot,unit,lerp,cross,rad,sample,curve,basis,along,vector,point,compose,seed} from './math.mjs'
const tau=2*PI
const cream=[244,232,210],coal=[39,29,31],black=[16,12,16],rust=[190,65,21],copper=[227,103,30],grey=[128,93,76]
const bell=(a,b)=>exp(-(a*a)/(b*b))
const tone=(c,k)=>times(c,k/255)
export function buildModel(){
  const R=seed(92577),ice=snowOnFur()
  const base=[],tri=[],coat=[],joints=[],bind={}
  let strands=0
  function group(name,n){
    bind[name]=joints.length
    for(let i=0;i<=n;i++)joints.push([name,i/n])
    joints.push([name,1])
  }
  group('coat',35);group('neck',23);group('brush',39)
  for(let front=0;front<2;front++)for(let d of [-1,1])group('leg'+front+d,29)
  for(let front=0;front<2;front++)for(let d of [-1,1])group('paw'+front+d,1)
  group('skull',1);group('ear1',1);group('ear-1',1);group('vole',1)
  const bones=new Float32Array(joints.length*16)
  const flick=grooming()
  function matrices(pose,f){
    const skull=pose.bone('skull')[1],yaw=pose.yaw*rad
    const twist=abs(skull[2]*cos(yaw)-skull[0]*sin(yaw))
    for(let i=0;i<joints.length;i++){
      const [name,u]=joints[i],a=pose.bone(name,u)
      // Tuck the ruff behind the jaw at the occipital joint when the
      // fox turns its head independently of its shoulders.
      if(name==='neck'){
        const tuck=ramp(.31,.98,twist)*ramp(.04,.64,u)
        a[0]=ma(a[0],skull,-47*tuck)
        a[3]=times(a[3],1-.17*tuck)
      }
      let k=i*16
      for(let j=0;j<4;j++){
        bones.set(a[j],k);k+=4
      }
      flick(f,name,u,bones,k-16)
    }
    return bones
  }
  function shell(name,n,m,F,hairs=0,mat=0,nBones=1){
    const first=base.length/16
    for(let y=0;y<=n;y++)for(let j=0;j<m;j++){
      const u=y/n,a=tau*j/m
      const [pos,N,c,dir,len,width]=F(u,a)
      base.push(...pos,bind[name]+u*nBones,...N,mat,...tone(c,hairs?.83:1),0,0,0,0,R())
      if(y){
        let i=first+y*m+j,k=first+y*m+(j+1)%m
        tri.push(i,k,i-m,k,k-m,i-m)
      }
    }
    for(let j=0;j<hairs;j++){
      const u=R(),a=tau*R(),[p,N,c,dir,len,width]=F(u,a)
      if(len<.1)continue
      strands++
      // Neighboring hairs share a follicle direction and pigment. A shorter,
      // dense undercoat supports long dark and silver-tipped guard hairs.
      const brush=name==='brush',body=name==='coat',long=body||brush||name==='neck'
      const warp=sin(a*7-u*29)*.65+sin(u*37+a*11)*.4
      const tuft=sin(a*23+u*41+warp*2)*.49+sin(a*37-u*59+warp)*.32+sin(a*75+u*91)*.19
      const fleck=sin(a*13-u*24+warp)*sin(a*33+u*53-warp)*.45+
        sin(a*49-u*17+2*warp)*.26+sin(a*82+u*151+tuft*1.6)*.29
      const guard=R()<(long?.153:.081)
      const k=(guard?1.14+.21*R():.64+.54*R())*(1+tuft*(long?.146:.067))
      const bent=ma(add(dir,[(R()-.5)*.37,(R()-.5)*.41+.166*fleck,(R()-.5)*.46-.18*warp]),N,.23*tuft)
      const strand=times(unit(bent),len*k)
      const pigment=R(),r=R()
      const silver=guard&&pigment>.68
      const dark=guard&&pigment<.47
      const mottled=(.807+.36*r+.085*tuft+.133*fleck+.022*warp)*(dark?.77:1)
      let color=tone(c,mottled)
      if(silver)color=lerp(color,[1,.86,.64],.14+.21*r)
      const root=ma(p,N,-.81*R())
      // The integer portion selects tip shading and the fraction breaks up clumps.
      const grain=R()+(silver?1:dark?2:0)
      const thick=width*(.72+R()*.53)
      const bone=bind[name]+u*nBones
      const frost=ice.load(name,u,a,bone,root,N,strand)*.99
      if(long&&guard){
        const spring=ma(times(strand,.63),N,len*(.055+.083*fleck))
        const base=ma(root,spring,.91)
        const tip=sub(add(root,strand),base)
        const band=lerp(color,[.96,.736,.47],clamp(.045+.106*fleck+.078*tuft)*(dark?.41:1))
        const end=dark?times(color,.926):silver?lerp(color,[.99,.878,.679],.103):color
        coat.push(...root,bone,...N,frost,...band,thick,...spring,grain%1+3)
        coat.push(...base,bone,...N,frost-round(.91*hypot(...spring)),...end,thick*.69,...tip,grain)
      }else coat.push(...root,bone,...N,frost,...color,thick,...strand,grain)
    }
  }
  function ellipsoid(name,C,axes,color,mat=0,n=12,m=18,rot=basis([0,0,0]),hairs=0,fuzz=1){
    shell(name,n,m,(u,v)=>{
      let a=(u-.5)*PI
      const D=[sin(a),cos(a)*cos(v),cos(a)*sin(v)]
      let pos=add(C,vector(rot,D.map((x,i)=>x*axes[i])))
      let N=unit(vector(rot,D.map((x,i)=>x/axes[i])))
      return [pos,N,typeof color==='function'?color(D):color,add(N,[-.6,-.4,0]),fuzz,1]
    },hairs,mat)
  }
  function line(name,points,r,c,mat=0,taper=.14){
    let shape=curve(points)
    shell(name,points.length*3,6,(t,a)=>{
      let C=shape(t),b=along(C,sub(shape(t+.002),shape(t-.002)),[.04,.061,1])
      let N=vector(b,[0,cos(a),sin(a)])
      return [ma(C,N,r*mix(1,taper,t)),N,c]
    },0,mat)
  }
  function tubular(name,n,rings,strands,paint){
    shell(name,n,36,(u,v)=>{
      let [ry,rz]=sample(rings,u,true)
      let c=cos(v),s=sin(v)
      const N=unit([(sample(rings,u-.008)[0]-sample(rings,u+.008)[0])/5.6,c*rz/max(.1,ry),s])
      let p=[0,c*ry,s*rz]
      if(name==='coat'){
        // The contour under the lumbar spine rises between the haunch and
        // the rib cage. The shoulder blade slopes back towards the spine.
        const waist=bell(u-.424,.12),gut=ramp(.12,-.98,c)
        const ribs=bell(u-.683,.166)
        const ridge=u-.799+.088*c,scapula=bell(ridge,.066)*bell(c-.11,.61)
        const flank=bell(u-.31,.067)*bell(c+.2,.55)
        p[1]+=(14.5*waist-6*ribs)*gut
        p[2]+=s*(6.1*scapula-4.9*flank-5.8*waist+3.1*ribs)
        N[0]+=s*s*(scapula*ridge*6.37-waist*(u-.424)*2.1)
      }
      if(name==='neck'){
        p[1]-=8.4*bell(u-.31,.26)*ramp(-.14,-.96,c)
        p[2]+=s*3.1*bell(u-.46,.18)*bell(c+.38,.45)
      }
      return [p,N,...paint(u,c,s,N)]
    },strands,0,n)
  }
  tubular('coat',35,[[0,1,1],[.064,43,41],[.169,64,56],[.31,68,61],[.49,62,54],[.61,66,59],[.78,72,61],[.9,62,54],[1,1,1]],102000,(u,c,s,N)=>{
    const coat=bell(u-.31,.29)
    let C=lerp([164,51,14],[223,84,21],.47+.4*u)
    C=lerp(C,[213,146,78],coat*(.53+.25*c))
    C=lerp(C,[143,103,84],ramp(.02,.81,c)*coat*.69)
    C=lerp(C,[100,50,32],ramp(.78,1,c)*(.18+.36*coat))
    C=lerp(C,[246,145,54],bell(u-.72-.065*c,.079)*bell(c+.03,.61)*.59)
    C=lerp(C,[122,38,16],bell(u-.81-.047*c,.072)*bell(c-.1,.61)*.49)
    C=lerp(C,cream,ramp(-.57,-.95,c)*(.48+u*.38))
    C=lerp(C,[245,130,45],bell(c-.46,.26)*bell(u-.56,.41)*.38)
    C=lerp(C,[93,39,26],bell(c+.24,.36)*bell(u-.54,.27)*.34)
    const fall=.51-.33*coat+.15*sin(u*13+s)
    return [C,add(times(N,.55),[-.85,-fall,.07*s]),13+6*(1-u)+6*abs(s),1.27]
  })
  tubular('neck',23,[[0,42,41],[.19,68,56],[.46,65,56],[.77,50,46],[1,17,17]],42600,(u,c,s,N)=>{
    let C=lerp([168,48,13],[232,106,32],.37+.49*u)
    C=lerp(C,[124,42,18],bell(u-.39,.24)*bell(c-.36,.4)*.52)
    C=lerp(C,[251,144,42],bell(u-.37,.35)*bell(c-.8,.2)*.34)
    C=lerp(C,cream,ramp(-.21,-.73,c-.21*u+.073*sin(11*u+3*s)))
    const fall=ramp(-.14,-.94,c)
    return [C,add(times(N,.64),[-.89,-.29+fall*.26,.12*s]),16+12*bell(u-.45,.26),1.43]
  })
  tubular('brush',39,[[0,20,20],[.085,35,34],[.24,41,40],[.52,46,46],[.72,41,39],[.87,32,28],[.953,18,19],[1,1,1]],65800,(u,c,s,N)=>{
    let C=lerp([159,62,20],[230,154,79],.33+.32*c)
    C=lerp(C,[89,53,43],.24*bell(u-.47,.19)+.54*bell(u-.715,.14)+.46*bell(c+1,.39))
    C=lerp(C,[42,28,28],bell(u-.24,.119)*ramp(.06,-.81,c)*.83)
    C=lerp(C,[83,50,45],ramp(-.14,-.83,c)*bell(u-.57,.33)*.33)
    C=lerp(C,[255,246,233],ramp(.68,.827,u+.028*sin(s*13)+.037*c+.021*sin(s*29+c*12)))
    return [C,add(times(N,.52),[1,.1+.15*sin(16*u+s*7),0]),(22+12*bell(u-.56,.41))*(1+.064*sin(c*12+u*21)),1.38]
  })
  for(let front=0;front<2;front++)for(let d of [-1,1]){
    let rings=front?[[0,28,21],[.13,29,25],[.26,19,17],[.38,16,15],[.55,13,12],[.71,12,12],[.82,13,14],[.92,14,16],[.976,11,15],[1,3,6]]:[[0,43,31],[.13,43,32],[.25,31,25],[.39,20,17],[.5,17,14],[.7,12,12],[.83,13,13],[.94,14,17],[.977,11,15],[1,4,8]]
    tubular('leg'+front+d,29,rings,front?7400:9400,(u,c,s,N)=>{
      let C=lerp(front?[175,59,16]:[193,106,51],[57,33,26],ramp(front?.12:.23,front?.29:.42,u+.035*c))
      C=lerp(C,[35,29,30],ramp(.42,.71,u))
      C=lerp(C,[91,69,55],.45*ramp(.68,.94,u)*ramp(-.56,.74,c))
      if(d<0)C=times(C,.79)
      return [C,add(times(N,.42),[1,0,0]),mix(front?13:16,4,ramp(.21,.57,u)),1.27]
    })
  }
  for(let front=0;front<2;front++)for(let d of [-1,1]){
    let paw='paw'+front+d
    for(let i=0;i<4;i++){
      let m=i-1.5,tip=[4.2-abs(m)*3.2,-1,m*7.2]
      ellipsoid(paw,tip,[11.7-abs(m)*1.3,10.6,5.2],[42,34,32],0,7,9,basis([0,0,0]),120,4)
      ellipsoid(paw,[tip[0]+2,-7,tip[2]],[5.3,2.9,3.8],[37,28,30],0,6,8)
    }
  }
  // Section along the sagittal plane. Each station gives crown, palate and half breadth.
  const cranium=[[-56,1,-1,1],[-49,24,-24,24],[-36,36,-31,36],[-20,43,-30,41],[0,42,-30,40],[19,36,-28,34],[32,29,-26,29],[46,13,-24,23],[55,4,-25,18],[66,-2,-27,15],[82,-9,-28,14],[94,-13,-29,10],[103,-20,-25,4]]
  const mandible=[[-40,-17,-32,23],[-22,-17,-42,33],[5,-21,-45,29],[30,-24,-42,23],[56,-29,-41,18],[76,-32,-41,14],[89,-33,-40,11],[98,-30,-35,7]]
  const skullSections=(x)=>sample(cranium,x,true)
  const cheek=(x,y)=>bell(x+2,29)*bell(y+9,26)
  function flesh(x,v){
    let [top,low,breadth]=skullSections(x)
    const a=cos(v),b=sin(v)
    let y=mix(low-7,top+9,(a+1)*.5)
    let orbital=bell(x-38,12)*bell(y-12,9)
    let brow=bell(x-29,17)*bell(y-24,8)
    let whisker=bell(x-81,17)*bell(y+26,10)
    const arch=bell(x-19,17)*bell(y+1,13)
    let breadth2=breadth+4+cheek(x,y)*15+arch*6-orbital*5.5+brow*4.9+whisker*5.8
    // Narrow the nasal bridge independently of the pads over the canines.
    breadth2-=bell(x-68,24)*ramp(-22,0,y)*3.3
    return [x,y,breadth2*b]
  }
  shell('skull',80,72,(u,v)=>{
    let x=mix(-56,102,u),pos=flesh(x,v),y=pos[1],z=pos[2]
    let N=unit(cross(sub(flesh(x,v+.003),flesh(x,v-.003)),sub(flesh(x+.05,v),flesh(x-.05,v))))
    const orbit=bell(x-38,12)*bell(y-12+.16*(x-38),8)
    const tear=bell(x-51,18)*bell(y-7+.89*(x-46),5.2)
    const liner=bell(x-26,15)*bell(y-14-.045*(x-30),3.4)
    const flecks=1.5*sin(6*v+x*.26)+.83*cos(x*.61-v*8)
    const pad=bell(x-79,17)*bell(y+24,13)
    const red=bell(x-22,30)*bell(y-4,14)
    let C=lerp(rust,copper,.46+.36*bell(x-29,31))
    C=lerp(C,[131,62,27],.46*red+.46*bell(x-51,21)*bell(y+3,11))
    C=lerp(C,[239,153,67],bell(x-17,25)*bell(y-28,16)*.57)
    C=lerp(C,[239,145,54],bell(x-73,17)*bell(y+6,13)*.44)
    // The white sideburns run upwards behind the zygoma, then narrow to a
    // dark crease under each eye before opening onto the whisker pads.
    const boundary=5-.26*(x+6)-7*bell(x-47,17)-6*bell(x-94,8)
    const white=ramp(4,-6,y-boundary+flecks)*ramp(-34,-6,x)
    C=lerp(C,lerp([239,219,182],cream,clamp(.4+.6*white)),max(white,.87*pad))
    C=lerp(C,[44,23,20],clamp(1.16*orbit+.88*tear+.67*liner))
    C=lerp(C,[255,217,150],bell(x-28,14)*bell(y-23+.05*(x-32),5)*.86)
    C=lerp(C,[97,50,33],bell(x-3,18)*bell(y-16,9)*.58)
    C=lerp(C,[60,35,25],bell(x-93,9)*bell(y+18,6)*.8)
    const ruff=cheek(x,y)
    let len=mix(15,3.8,ramp(-15,49,x))+18*ruff+6*white*bell(x-5,24)
    const flare=bell(y+4,15)*bell(x-3,23)
    const dir=add(times(N,.51),[-1,.15+.17*sin(x*.077)-.66*ruff+.31*flare+.21*clamp(y/15),z*(.004+.005*flare)])
    return [pos,N,C,dir,len*(1-.97*orbit),.96]
  },48700,0)
  shell('skull',32,36,(u,v)=>{
    const x=mix(-40,98,u),[top,low,breadth]=sample(mandible,x,true)
    let p=[x,mix(low-3,top,(cos(v)+1)*.5),(breadth+2)*sin(v)]
    let n=unit([.11,cos(v),sin(v)])
    return [p,n,lerp(cream,grey,ramp(-.51,.59,cos(v))*.43),add(n,[-1.42,-.58,0]),mix(11,1.5,u),1.01]
  },5100)
  // Leather narrows toward the philtrum. Nostrils sit in the upper wings.
  shell('skull',25,44,(t,v)=>{
    const a=(t-.5)*PI,y=sin(a),x=cos(v)*cos(a),z=sin(v)*cos(a)
    const W=14.1*(.94+.34*y)
    const wing=bell(abs(z)-.7,.26)*bell(y-.06,.24)
    const p=[101+10.7*x-4.1*wing,9.5*y-21.8-1.6*bell(z,.28),W*z]
    const N=unit([x,y-.16*abs(z),z+.21*sin(11*z)*wing])
    return [p,N,lerp([15,12,16],[68,59,61],ramp(.25,1,y)),[0,0,0],0,0]
  },0,1)
  line('skull',[[110,-23,0],[109,-31,0],[98,-36,0]],.83,[8,6,9])
  for(let d of [-1,1]){
    ellipsoid('skull',[108,-21,d*9],[3.26,2.53,2.42],[3,3,6],0,10,19,basis([0,0,0],d*.61))
    line('skull',[[103,-22,d*12],[107,-24,d*9],[109,-23,d*7]],.64,[7,5,8],0,.44)
    // Trace the lip where the lower jaw actually meets the muzzle. Keep
    // the corner beneath the cheek hair, even in a three-quarter view.
    const lip=[]
    for(let x=32;x<=100;x+=4){
      const [roof,palate]=skullSections(x)
      const [top,low,breadth]=sample(mandible,x,true)
      let a=palate-7,b=top,z=0
      for(let j=0;j<10;j++){
        const y=.5*(a+b)
        const v=Math.acos(clamp(2*(y-palate+7)/(roof-palate+16)-1,-1,1))
        z=flesh(x,v)[2]
        const jaw=(breadth+2)*sqrt(max(0,1-(2*(y-low+3)/(top-low+3)-1)**2))
        if(z<jaw)a=y
        else b=y
      }
      lip.push([x,(a+b)*.5,d*(z+1.1)])
    }
    line('skull',lip,1.21,[43,26,23],0,.86)
    const eyeRot=basis([0,0,0],-d*.71,-.115,0)
    const E=[38,12,d*27.5]
    const ep=(x,y,z)=>add(E,vector(eyeRot,[x,y,d*z]))
    // Amber iris and dark vertical pupil under a sloping upper lid.
    shell('skull',68,58,(u,v)=>{
      const x=23.8*u-11.9,h=pow(max(0,sin(u*PI)),.73)
      const y=6.04*h*cos(v)+.42*h,z=6.2*h*sin(v)
      const N=unit(vector(eyeRot,[x/18,y/5,d*z/5]))
      const angle=atan2(y,x-1.6)
      const radius=hypot((x-1.6)*.84,y)
      const pupil=ramp(1.09,.86,hypot((x-1.64)/3.35,y/6.09))
      const fibres=sin(37*angle)+.69*sin(24*angle)+.21*cos(83*angle)
      let C=lerp([112,55,18],[241,166,53],clamp(.46-.079*y+.14*fibres))
      C=lerp(C,[27,15,12],ramp(4.78,6.28,radius))
      C=lerp(C,[9,8,11],pupil)
      C=lerp(C,[92,114,143],ramp(.65,5.7,y)*.63)
      C=times(C,1-.48*ramp(3.21,5.83,y))
      return [ep(x,y,z),N,C,[0,0,0],0,0]
    },0,2)
    ellipsoid('skull',ep(2.52,2.51,5.72),[1.32,.98,.79],[255,246,217],3,7,9,eyeRot)
    ellipsoid('skull',ep(-.9,2.2,5.83),[.53,.62,.56],[187,220,251],3,6,9,eyeRot)
    line('skull',[ep(-15,-1,1),ep(-9,3.3,3),ep(-3,5.8,3.8),ep(5,5.3,3.9),ep(11,-.8,3),ep(14,-4,1)],1.41,[23,15,17],2,.77)
    line('skull',[ep(-11,-1,1),ep(-3,-5.2,3.1),ep(4,-5.7,3),ep(12,-1,1.6)],1.03,[37,21,17],2,.74)
    for(let j=0;j<20;j++){
      const x=62+R()*28,y=-21-R()*10,z=19+(85-x)*.165
      ellipsoid('skull',[x,y,d*z],[.85,.56,.7],grey,0,4,6)
      const a=-R()*40-9,b=R()*41-27,k=23+R()*39
      line('skull',[[x,y,z*d],[x+a*.31,y+b*.48+4,(z+k*.46)*d],[x+a-.32*k,y+b,(z+k)*d]],.385,R()<.49?[63,47,38]:[183,153,119],0,.21)
    }
    for(let j=0;j<6;j++){
      let x=25+j*1.6,v=R()*17,z=d*(26+R()*7)
      line('skull',[[x,23,z],[x+5,35,z+d*10],[x+6+R()*12,35+v*.48,z+d*17]],.21,j%2?grey:[194,163,137])
    }
    const ear='ear'+d
    shell(ear,33,40,(t,v)=>{
      const a=cos(v),b=sin(v),w=sample([[0,27],[.18,29],[.46,24],[.79,13],[.94,6],[1,.44]],t,true)[0]
      const z=d*(t*13+1.9*sin(t*PI))+b*w
      const cup=ramp(.21,.83,a)*ramp(.93,.68,t)*ramp(.02,.24,t)
      const rim=bell(a-.29,.38)*ramp(.91,.57,t)
      const x=-7*t*t+a*w*.65-min(.86*w,15)*cup-z*d*.16+4*rim
      const p=[x,74*t,z]
      const n=unit([a,.27+.33*cup,b*(.72-1.11*cup)])
      let C=lerp([97,44,23],[23,18,22],ramp(.02,.46,t))
      const fuzz=ramp(-.17,.23,a)*ramp(.95,.74,t)
      C=lerp(C,lerp([189,91,36],[255,224,177],ramp(-.04,.26,a)),fuzz)
      C=lerp(C,lerp([38,19,20],[148,67,48],ramp(.34,.83,t)),cup)
      C=lerp(C,cream,ramp(.43,.17,t)*ramp(-.11,.61,a)*.79)
      C=lerp(C,[22,18,21],ramp(.85,.96,t))
      const lock=rim*ramp(.18,.37,t)
      return [p,n,C,add(times(n,.41),[.33,1,-b*(.5+.71*lock)]),4.3+8*lock+3.3*cup+6.6*fuzz*ramp(.58,.27,t),1.15]
    },8100)
  }
  const voleStart=tri.length,hairStart=coat.length/16
  ellipsoid('vole',[-5,-19,0],[16,26,14],D=>lerp([83,58,44],[185,160,119],ramp(.42,-.75,D[0])),0,16,18,basis([0,0,0],0,-.39),2600,4)
  ellipsoid('vole',[8,-39,0],[12,14,11],D=>lerp([95,69,55],[181,156,117],ramp(.15,-.8,D[1])),0,12,16,basis([0,0,0]),950,3)
  for(let d of [-1,1]){
    ellipsoid('vole',[6,-32,d*9],[5,6,3],[152,105,86])
    ellipsoid('vole',[6.8,-33,d*10],[3.6,4.2,2.4],[94,61,58])
    ellipsoid('vole',[14.6,-41.7,d*9.85],[.67,.66,.54],[249,224,193],1,6,8)
    for(let j=0;j<5;j++){
      const end=[24-j*2,-54+j*3,d*(15+1.9*j)]
      line('vole',[[16,-47,d*5.5],[21,-46,d*11],end],.3,[184,155,119],0,.21)
    }
    for(let j=-1;j<2;j++)line('vole',[[-21,-28,15*d],[-24+j*1.6,-30,d*15],[-25+j*1.8,-32,d*16]],.69,[175,112,92],0,.26)
    ellipsoid('vole',[14,-42,d*8],[2,2,2],black,1)
    line('vole',[[-8,-17,9*d],[-19,-26,15*d],[-24,-30,15*d]],2.49,[138,87,74],0,.56)
  }
  ellipsoid('vole',[18,-49,0],[3,2,3],[48,33,33])
  line('vole',[[-8,1,0],[-30,-12,4],[-39,-34,3],[-37,-51,0],[-46,-59,-6]],2.36,[107,66,49],0,.28)
  // Lay adjacent follicles next to each other for coherent GPU reads.
  // Sort by joint and by the azimuth of the surface normal in its frame.
  // The vole joints come last, preserving the draw boundary before the catch.
  const fur=new Float32Array(coat.length),counts=new Uint32Array(joints.length*32)
  const keys=new Uint16Array(coat.length/16)
  for(let i=0;i<keys.length;i++){
    const j=i*16,k=floor(coat[j+3])*32+min(31,floor((atan2(coat[j+6],coat[j+5])+PI)*32/tau))
    keys[i]=k
    counts[k]++
  }
  let offset=0
  for(let i=0;i<counts.length;i++){
    const n=counts[i]
    counts[i]=offset
    offset+=n*16
  }
  for(let i=0;i<keys.length;i++){
    const key=keys[i]
    let k=counts[key]
    for(let j=i*16;j<i*16+16;j++)fur[k++]=coat[j]
    counts[key]=k
  }
  return {strands,grains:ice.grains,skin:new Float32Array(base),indices:new Uint32Array(tri),fur,voleStart,hairStart,bones,matrices}
}
