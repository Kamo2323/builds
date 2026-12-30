import * as T from 'three'
import {world,mesh,shader,Batch,U} from './core.js'
import {V,PI,TAU,cos,sin,abs,rnd,mix,min,max,S,cl,top,lip,width,X,exp} from './path.js'
import {N,crag,knoll,rock} from './stone.js'
import {bark,leaves,tree,card,branch,boulder,stones,earth} from './orchard.js'
import {grow} from './forest.js'
export function spruce(B,F,R,root,h,snow,far=false){
 grow(2,root,h,R,far?2:1,1,.75+R()*.29)
}
export function sideBank(s,side){
 return 14.5+3.3*N(s*.046,side*3)+1.4*N(s*.113,side*.5)+1.76*sin(s*.086)+side*(3.25*sin(.054*s)+1.73*cos(.084*s))+S(620,764,s)*4+S(817,936,s)*104
}
export function height(j,s,side){
 const rise=max(-6,j)
 const frost=S(587,696,s)
 let fine=N(j*.485,s*.287)*.336+N(j*.81,s*.621)*.125
 let wide=crag(s*.041,j*.072+side*.4)
 let level=mix(.43,.64,frost)*rise+wide*min(3.,.7+max(0,j)*.172)+fine
 let high=S(13,93,j)*(54+56*frost+54*crag(s*.014,j*.021))+S(24,181,j)*max(0,130*crag(s*.0047,j*.008))
 let roll=S(445,591,s)*S(920,771,s)
 return -.046+level*(1.-S(56,144,j))+(high*.654*roll+12)*S(18,73,j)*S(146,102,j)
}
export function valley(){
 const R=rnd(3421)
 for(let side of [-1,1]){
  for(let start=453;start<902;start+=37){
   let A=new Batch(),F=new Batch(),B=new Batch(),K=new Batch(),G=new Batch()
   G.grid(109,92,(u,v)=>{
    let s=start+37*v,j=-9+u*u*153,y=height(j,s,side)-S(464,453,s)*19.-S(116,142,j)*11
    let frost=S(588,681,s+y*.74+N(s*.17,j*.23)*13)
    let ao=(.49+.43*S(0,3,y))*(.8+.41*N(s*.065,j*.12))
    G.vertex([X(s)+side*(sideBank(s,side)+j),y,-s],u,v,[ao,ao,ao,frost])
   },side<0)
   G.draw(earth)
   for(let i=0;i<195;i++){
    let s=start+R()*37,j=R()*13-5
    let x=X(s)+side*(sideBank(s,side)+j)
    let p=V(x,height(j,s,side)-.24,-s)
    let d=.089+R()**3*.83
    let snow=S(587,675,s+R()*12)
    if(i<55)boulder(K,R,p,V(d,d*(.74+R()*.48),d*1.474),[.85,.812,.717,snow],6)
    if(j>.8&&i<122)for(let k=0;k<4;k++){
     let size=.83+d*.79
     let pt=p.clone().add(V((R()-.5),size*.27,(R()-.5)))
     let c=[.551+.36*snow,.122+.78*snow,.009+snow,.42]
     card(F,pt,R()*TAU,R()*1.28-.7,size,size,c,(snow>.6?12:4)+(4*R()|0))
    }
   }
   for(let row=0;row<9;row++){
    for(let i=0;i<7;i++){
     let s=start+(i+R())*37/7,j=2.86+row*6.79+R()*4
     if(s<523&&row===0)j+=2.25
     if(side==-1&&s>445&&s<564&&row<2)j+=8.7
     if(side==1&&s>529&&s<638&&row<2)j+=7.6
     if(s>627&&s<681)j+=2.5
     if(s>843&&j>19)continue
     let x=X(s)+side*(sideBank(s,side)+j)
     const frost=S(597,691,s+N(s*.16,j*.035)*31+j*.48)
     let root=V(x,height(j,s,side)-.846,-s)
     let size=.79+R()*.91
     if(R()<frost*.99+.073)grow(2,root,(8.21+R()*14)*size*.74,R,row>1?2:row>0?1:0,1,.8+R()*.24)
     else grow(1,root,size*(7.88+R()*5.1),R,row===0?0:row<=2?1:2,1,1.07)
    }
   }
   A.draw(bark);F.draw(leaves);K.draw(stones)
   B.grid(122,73,(u,v)=>{
    let s=start+37*u,frost=S(583,685,s),length=42+frost*48,m=crag(s*.0144,side*7)
    let h=length*(1.034+m*.451)*(.89+.11*S(720,580,s))*(1.-S(783,910,s))*S(453,526,s)
    let y=v*h-8,k=crag(s*.041,y*.037),bend=N(s*.0071,y*.021)
    let j=41+v*38+6*crag(s*.053,y*.081)+k*9+m*8+bend*14+S(.75,1,v)*33
    let x=X(s)+side*(sideBank(s,side)+j)
    B.vertex([x,y+k*4.97-S(.76,1,v)*(h+4)-side*.11*h*S(670,793,s),-s],u,v,[.81,.787,.739,frost])
   },side>0)
   B.draw(rock)
  }
 }
}
