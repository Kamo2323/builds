import {min,max,sqrt,sin,cos,abs,exp,pow,PI,floor,ceil,round,hypot,atan2,clamp,mix,ramp,add,sub,times,ma,dot,unit,lerp,cross,rad,sample,curve,basis,along,vector,point,compose} from './math.mjs'
export function camera(f){
  if(f<144)return [67.2*f/143,0,1+.04*f/143,0]
  if(f<275){
    const shift=sample([[132,-4.8],[144,0],[168,15.36],[192,86.4],[216,191],[245,249.6]],f,true)[0]
    return [-shift,0,1,1]
  }
  if(f<445){
    const travel=clamp((f-383)/61)
    return [201.6*travel**(Math.log(96/201.6)/Math.log(36/61)),0,1,2]
  }
  // Apply the push to the framed composition so its center stays fixed.
  const zoom=1+.06*(f-445)/183
  return [-115.2*zoom,35*zoom,zoom,3]
}
// The camera rotates and trucks sideways. Translation and dolly are
// stronger at short range. Keep the principal landmarks on their marks.
export function views(f){
  const [pan,tilt,zoom,shot]=camera(f)
  const clearing=shot===1||shot===3
  const depth=clearing?[0,.14,.49,1]:[.22,.47,.74,1]
  return depth.map(d=>{
    const distance=clearing?1+.28*d:d
    const scale=1/(1+(1/zoom-1)*distance)
    const lateral=clearing?1+.21*d:.28+.72*d
    const shift=shot===3?pan:pan*lateral
    return [shift*scale/zoom,tilt*scale/zoom,scale,0]
  })
}
export function onScreen(f,x,y){
  let [u,v,s]=camera(f)
  return [960+(x-960)*s+u,540+(y-540)*s+v]
}
export function onGround(f,x,y){
  let [u,v,s]=camera(f)
  return [960+(x-960-u)/s,540+(y-540-v)/s]
}
// Hip location, scale and yaw, spine and skull landmarks, four angles along the tail.
const listen=[
 [0,551,842,1,5,157,218,162,315,235,2,7,5,25,30,17,5],
 [13,551,842,1,5,159,218,163,318,236,4,8,5,24,29,17,3],
 [29,558,842,1,4,155,220,147,345,173,-8,3,7,9,10,7,1],
 [39,562,842,1,4,152,221,141,350,146,-12,1,8,1,1,0,-2],
 [50,562,842,1,4,154,220,143,350,149,-11,0,8,2,0,0,3],
 [58,556,842,1,4,158,218,164,309,232,3,-47,6,11,7,10,3],
 [66,553,842,1,4,158,216,169,290,244,6,-65,5,20,19,14,9],
 [77,553,842,1,4,158,216,167,292,242,5,-58,6,20,22,17,7],
 [84,551,842,1,6,157,218,165,315,240,1,19,6,20,20,16,5],
 [91,550,842,1,8,157,218,164,293,234,-3,89,6,19,21,17,6],
 [100,550,842,1,8,157,218,164,291,232,-4,91,6,17,21,19,7],
 [106,550,842,1,8,157,218,164,291,232,-5,89,6,18,21,18,9],
 [117,551,842,1,5,156,217,162,320,219,-8,14,6,21,23,17,8],
 [126,552,842,1,4,147,222,136,331,174,-24,3,9,18,25,24,8],
 [143,551,842,1,4,102,220,84,334,109,-38,3,12,11,16,15,2]]
const leap=[
 [144,605,852,.68,3,88,218,75,333,111,-32,2,11,9,11,10,2],
 [180,605,852,.68,3,88,218,75,333,111,-32,2,11,9,11,10,2],
 // The chest starts up while the haunches are still loading.
 [182,598,852,.68,3,68,215,59,330,92,-34,2,17,7,5,0,-12],
 [185,605,852,.68,3,78,185,173,273,263,7,1,7,14,7,-4,-21],
 [189,630,856,.7,3,155,126,351,183,456,24,1,-7,23,10,1,-17],
 [194,692,870,.735,3,398,156,576,237,658,17,2,-6,23,25,23,1],
 [199,774,886,.765,3,616,187,733,300,779,-2,1,12,11,16,27,34],
 [204,882,902,.79,3,740,211,796,331,769,-24,2,38,19,10,9,16],
 [207,950,911,.79,3,788,200,801,306,725,-46,3,66,41,26,6,-13],
 [210,1020,923,.79,4,816,193,763,272,660,-62,2,63,31,26,9,-17],
 [214,1122,938,.8,4,787,154,647,213,534,-78,3,51,-6,12,19,2],
 [219,1250,958,.815,4,647,107,449,147,328,-85,2,26,-64,-43,-21,8],
 [224,1357,981,.835,4,371,89,184,130,101,-87,2,16,-87,-93,-94,-80],
 [228,1362,981,.835,4,192,63,-7,79,-120,-88,2,21,-104,-117,-114,-98],
 [233,1346,981,.835,4,213,83,3,106,-122,-85,3,27,-121,-134,-124,-110],
 [240,1328,981,.835,4,156,99,-27,146,-150,-81,7,25,-54,-64,-79,-111],
 [244,1305,981,.835,4,141,117,-26,172,-134,-77,6,29,-13,-22,-31,-45],
 [247,1302,981,.835,4,137,123,-25,176,-134,-76,6,29,-8,-16,-24,-35],
 [257,1290,981,.835,4,139,140,-15,186,-125,-72,4,27,-4,-16,-31,-42],
 [268,1283,981,.835,4,145,143,-11,196,-120,-72,3,24,19,22,17,1],
 [274,1284,981,.835,4,141,143,-15,194,-127,-72,3,24,21,24,21,9]]
const catchPose=[
 [275,1130,814,1.08,4,144,148,-12,200,-121,-72,3,24,21,24,21,9],
 [280,1128,814,1.08,4,169,154,10,215,-96,-66,4,28,12,18,22,11],
 [284,1133,814,1.08,4,137,151,-17,213,-119,-71,4,22,22,25,19,13],
 [288,1114,814,1.08,5,155,176,25,263,-62,-66,6,22,26,23,11,4],
 [291,1101,814,1.08,6,159,190,74,304,19,-40,8,19,27,22,12,2],
 [293,1100,814,1.075,8,161,205,97,332,105,-29,13,15,29,22,13,1],
 [297,1105,814,1.064,33,164,211,185,304,258,18,52,5,26,26,15,4],
 [302,1176,812,1.025,87,157,218,171,310,246,2,97,5,24,22,19,7],
 [306,1247,811,1.02,145,162,211,163,306,235,-4,157,6,22,19,15,10],
 [311,1290,811,1.02,173,157,211,164,298,238,-5,173,8,28,26,18,5],
 [323,1290,811,1.02,173,158,211,164,298,237,-5,174,8,29,27,17,4],
 [338,1290,811,1.02,174,155,212,156,312,202,-9,174,8,26,23,14,3],
 [360,1290,811,1.02,173,158,210,164,304,233,-4,172,7,25,26,18,8],
 [365,1290,811,1.02,173,158,210,164,303,236,-3,172,7,26,26,18,8],
 [392,1290,811,1.02,173,158,210,164,303,236,-3,172,7,27,26,18,8],
 [396,1280,811,1.02,173,155,215,155,319,204,-12,174,7,25,26,18,6],
 [406,1255,841,1.16,161,154,223,135,338,165,-15,169,9,16,16,9,2],
 [419,1242,883,1.35,180,146,224,132,343,148,-18,180,10,3,2,6,8],
 [428,1138,884,1.35,183,148,223,135,341,155,-14,187,9,7,5,3,3],
 [435,1026,872,1.31,190,150,221,141,338,161,-12,203,9,11,7,5,4],
 [440,919,854,1.26,218,153,220,149,332,184,-9,237,7,17,12,7,4],
 [444,829,838,1.23,235,155,220,151,327,197,-9,254,6,20,14,8,4]]
const exit=[
 [445,977,942,.704,250,146,217,146,312,204,-7,249,7,18,16,10,4],
 [470,919,851,.535,249,146,217,146,312,204,-7,245,7,18,16,10,4],
 [505,838,818,.421,246,146,217,146,312,204,-7,246,7,18,16,10,4],
 [550,723,751,.348,244,146,217,146,312,204,-7,243,7,18,16,10,4],
 [590,634,723,.28,249,146,217,146,312,204,-7,251,7,18,16,10,4],
 [628,588,717,.246,250,146,217,146,312,204,-7,247,7,18,16,10,4]]
// Paw landings in the grove, in panorama pixels before the camera pan.
const footfalls=[
  [1248,1239,1057,548],
  [1322,1321,1175,824],
  [1084,937,627,365],
  [1015,1008,816,502]
]
export const landings=[445,469,493,517,541,565,589,613,637]
export function flight(f){return Math.max(0,sin(PI*clamp(((f-445)%24-4)/18)))}
export function pose(f){
  const shot=f<144?0:f<275?1:f<445?2:3
  const keys=[listen,leap,catchPose,exit][shot]
  let [x,g,s,yaw,hip,sx,sy,hx,hy,pitch,look,bend,...tail]=sample(keys,f,true)
  const elevation=[.084,.11,.08,.157][shot]
  const walking=ramp(394,401,f)*ramp(445,444,f)
  const phase=(f-395)*2*PI/22.6
  const run=(f-445)*PI/12,air=flight(f)
  const shake=k=>sin((f-324-k)*.935)*ramp(323+k,329+k,f)*ramp(357+k,350+k,f)
  let roll=0,bodyRoll=0,sway=0
  const stand=shot===0?ramp(142,126,f):shot===2?ramp(286,301,f):0
  hip+=18*stand;sy+=22*stand;hy+=22*stand
  if(shot===0||shot===2){
    tail=tail.map((a,i)=>a+(i<2?5:3)*stand)
    if(shot===2)hx-=12*stand
  }
  if(shot===0){
    hy+=sin(f*.129)*1.3;sy+=sin(f*.148)*1.5
    roll=9*ramp(92,103,f)*ramp(116,109,f)
    sway=sin(f*.052)*11
  }
  if(shot===2){
    hip+=walking*sin(phase*2)*9
    sy+=walking*sin(phase*2+2.55)*9+sin(f*.12)*1.6
    hy+=walking*sin(phase*2+1.6)*11
    look+=shake(0)*26;roll=shake(.7)*39
    pitch+=shake(.2)*9;sy+=shake(2)*11;hip+=shake(5)*6
    bodyRoll=shake(3)*20;sway=shake(7)*33+walking*8*sin(phase)
    tail=tail.map((a,i)=>a-14*shake(5+i*.94))
  }
  if(shot===3){
    let high=air*air
    hip+=high*63-27*cos(run-.76)
    sy+=high*67-25*cos(run+1.2)
    hy+=high*63-17*cos(run+1)
    pitch+=12*sin(run)
    bend+=19*cos(run)
    yaw+=sin(run*.5)*3
    tail=tail.map((a,i)=>a-15*sin(run-.69*i))
    sway=13*sin(run*.5)
  }
  const facing=basis([0,0,0],yaw*rad)
  const H=[0,hip,0],S=[sx,sy,0],C=[hx,hy,shot===2?shake(1)*53:0]
  const local=(p)=>vector(facing,p)
  const world=(p)=>[x+p[0]*s,-g+p[1]*s,p[2]*s]
  const project=(p)=>[p[0],-p[1]+elevation*p[2]]
  const skull=basis(local(C),look*rad,pitch*rad,roll*rad)
  const spine=unit(sub(S,H)),up=cross([0,0,1],spine)
  const backbone=curve([ma(H,spine,-68),ma(H,spine,-21),ma(lerp(H,S,.15),up,bend*.44),ma(lerp(H,S,.47),up,bend),ma(lerp(H,S,.79),up,bend*.45),S,ma(S,spine,48)])
  const throat=curve([ma(S,unit(sub(S,C)),22),lerp(S,C,.21),ma(lerp(S,C,.57),up,5),lerp(S,C,.91),ma(C,unit(sub(C,S)),18)])
  let brush=[ma(H,spine,-28)]
  let curl=shot===2?39*ramp(300,314,f)*ramp(412,396,f)+33*ramp(433,445,f):0
  for(let i=0;i<4;i++){
    let a=tail[i]*rad,b=(sway*(i+1)/4+curl*(i+1)/3+6*sin(f*.08-i*.9))*rad
    brush.push(ma(brush[i],[-cos(a)*cos(b),-sin(a),sin(b)*cos(a)],i===0?68:76))
  }
  let paths={coat:backbone,neck:throat,brush:curve(brush)}
  const paws=[],contact=[]
  const jumpFeet=[
    [180,-14,-47,234,-47],[185,-36,-46,209,-5],[189,-80,-39,188,198],[191,-101,-14,195,297],
    [194,-124,176,218,467],[198,-122,351,228,577],[203,-82,498,232,607],
    [207,-38,535,238,579],[212,-2,523,237,480],[217,45,391,178,247],
    [221,77,293,151,106],[224,118,180,146,-7],[229,106,108,97,-142],
    [235,33,217,101,-170],[242,-86,107,116,-171],[251,-64,-41,145,-174],
    [274,-40,-48,159,-165]]
  for(let front=0;front<2;front++)for(let d of [-1,1]){
    let z=d*(front?34:37),hipPoint=add(front?S:H,[0,0,z])
    let fx=front?sx-5+d*33:-19-d*34,fy=-48
    let folded=0,angle=-6
    if(shot===1){
      let step=sample(jumpFeet,f,true)
      fx=step[front*2]+d*(front?19:17);fy=step[front*2+1]+d*6
      folded=ramp(186,194,f)*ramp(225,214,f)
      angle=front?-86*folded:-58*ramp(188,194,f)
    }
    if(shot===2){
      if(front){
        fy+=-122*ramp(295,288,f)+72*ramp(288,295,f)*ramp(304,296,f)
        fx-=71*ramp(295,286,f)
      }
      fy+=75*ramp(292,301,f)*ramp(312,302,f)*(.5+.5*d*cos((f-302)*.55))
      const cycle=(f-395)/22.6+(front?.12:.35)+(d===1?.5:0)
      const i=floor(cycle),a=cycle-i
      const rise=sin(PI*clamp(a/.46))
      if(walking){
        const anchors=footfalls[paws.length]
        const plant=mix(anchors[i],anchors[i+1]??anchors[i],ramp(0,.46,a))
        const ankleX=((plant+camera(f)[0]-x)/s+sin(yaw*rad)*(z+4*d))/cos(yaw*rad)
        const center=front?sx:0
        fx=mix(fx,center+clamp(ankleX-center+(front?-4:7),-113,113),walking)
      }
      fy+=rise*124*walking
      angle-=rise*32*walking
    }
    if(shot===3){
      fx=(front?sx:0)+(front?1:-1)*77*sin(run+1.4+d*.17)
      fy=-48+air*179+(front?1:-1)*sin(run)*25
      angle-=air*36
    }
    let ankle=[fx,fy+17,z+d*5]
    let joint=lerp(hipPoint,ankle,.46),wrist=lerp(hipPoint,ankle,.79)
    const length=hypot(fx-hipPoint[0],fy-hipPoint[1])
    let flex=clamp((252-length)/126)
    if(front){
      joint[0]-=16+flex*22;wrist[0]+=folded*42-2
      joint[1]+=folded*12;wrist[1]+=folded*25
    }else{
      joint[0]+=32+flex*27;wrist[0]-=13+flex*19;wrist[1]+=13
      if(stand>0){
        hipPoint[0]-=19*stand
        joint[1]+=14*stand
        wrist[0]=mix(wrist[0],fx-11,stand*.83)
        wrist[1]-=8*stand
      }
    }
    if(shot===1&&f>202){
      // The wrist stays below the rib cage while the shoulders pitch over.
      const tuck=ramp(202,208,f)*ramp(253,243,f)
      const kick=front?0:1.24*d*ramp(225,230,f)*ramp(244,239,f)
      let [jx,jy,wx,wy,ax,ay,toe]=sample(front?[
        [203,140,658,242,655,218,618,-99],
        [207,132,665,217,665,194,629,-116],
        [210,119,632,203,626,183,590,-114],
        [214,63,550,138,518,132,477,-97],
        [219,26,380,58,303,62,254,-84],
        [224,34,123,51,60,48,29,-78],
        [229,-13,-33,3,-97,41,-133,-55],
        [240,21,-76,78,-140,115,-179,-53],
        [251,71,-88,116,-138,154,-182,-39]
      ]:[
        [203,24,610,-96,565,-84,512,-65],
        [207,54,664,-51,628,-34,578,-57],
        [210,44,700,-71,675,-58,609,-54],
        [214,-3,690,-102,650,-78,586,-44],
        [219,-32,569,-148,540,-117,481,-47],
        [224,-55,283,-154,225,-113,176,-38],
        [229,-76,141,-160,99,-122,57,-4],
        [234,-56,167,-161,203,-144,263,54],
        [240,-48,90,-133,89,-118,42,-39],
        [248,16,58,-81,14,-63,-28,-19]
      ],f+kick,true)
      joint=lerp(joint,[jx+d*7,jy+d*3,z+d*8],tuck)
      wrist=lerp(wrist,[wx+d*14,wy+d*4,z+d*8],tuck)
      ankle=lerp(ankle,[ax+d*15,ay+d*6,z+d*7],tuck)
      angle=mix(angle,toe,tuck)
    }
    if(shot===1){
      // The hind legs trail the hips on launch. Split the silhouette of the
      // paws during the fold, then bring the wrists together for entry.
      const drive=ramp(185,193,f)*ramp(202,195,f)
      const stagger=d*ramp(187,194,f)*ramp(front?224:243,front?217:233,f)
      if(!front){
        joint[0]-=drive*28
        wrist[0]+=drive*15
      }
      if(front){
        const split=stagger*ramp(199,206,f)
        wrist[0]+=split*5
        ankle[0]+=split*10
      }
      joint[1]+=stagger*(front?7:13)
      wrist[1]+=stagger*(front?13:19)
      ankle[1]+=stagger*(front?18:15)
      angle+=stagger*(front?8:12)
    }
    let foot=ma(ankle,[cos(angle*rad),sin(angle*rad),0],28)
    let name='leg'+front+d
    paths[name]=curve([hipPoint,joint,wrist,ankle,foot])
    paws.push(world(local(foot)))
    let leg=paths[name],lo=0,hi=1
    for(let i=0;i<7;i++){
      let m=(lo+hi)*.5
      if(leg(m)[1]>5)lo=m
      else hi=m
    }
    contact.push(world(local(leg(hi))))
  }
  const earTwist=(d)=>d*(.59+sin(f*.16+d)*.08)+ramp(44,55,f)*ramp(72,60,f)*.36
  const headPart=(name)=>{
    if(name==='skull')return skull
    if(name==='vole'){
      const bite=point(skull,[85,-43,0])
      return basis(bite,(look+19)*rad,(-10+22*shake(1)+7*walking*sin(phase*2))*rad,shake(1)*.43)
    }
    const d=name.endsWith('-1')?-1:1
    let flick=exp(-(((f-(d===1?10:73))/2.7)**2))+.64*exp(-(((f-371)/2.9)**2))
    const pin=shot===1?ramp(183,190,f)*ramp(203,195,f)*.32:0
    return compose(skull,basis([-14+(d===1?-6:7),24,d*27],earTwist(d),(-.124+pin+flick*.21+ramp(197,215,f)*ramp(295,289,f)*.36),d*(.15+.28*flick)))
  }
  const parts={}
  function bone(name,t){
    if(name.startsWith('paw')){
      const leg=paths['leg'+name.slice(3)]
      return compose(facing,along(leg(.97),sub(leg(1),leg(.93))))
    }
    if(!paths[name])return parts[name]??=headPart(name)
    let fn=paths[name],origin=fn(t),tan=sub(fn(t+.002),fn(t-.002))
    const b=along(origin,tan)
    if(name==='coat'||name==='neck')return compose(facing,compose(b,basis([0,0,0],0,0,bodyRoll*rad*(.58+.42*sin(PI*t)))))
    return compose(facing,b)
  }
  return {x,g,s,yaw,shot,elevation,bone,world,project,paws,contact,head:world(skull[0]),nose:world(point(skull,[106,-23,0])),hip:world(local(H)),shoulder:world(local(S)),tail:brush.map(a=>world(local(a))),spine:world(local(backbone(.5))),blink:exp(-(((f-48)/1.5)**2))+exp(-(((f-320)/1.8)**2))+ramp(324,329,f)*ramp(359,351,f)*.86}
}
