// Eye runtime. EYE.update(t, {sig, z, skin, feath}) ; EYE.portal(t,z) -> {x,y,r} in screen px
var EYE=(function(){
 var C=[960,548],RP=226,RL=486,TAU=Math.PI*2,$=function(i){return document.getElementById(i)},n={},fe=[],balls=[],spk=[],re=[],tab=[];
 var N=8,DEP=[];for(var i=0;i<N;i++)DEP.push(1.035+.244*i);        // depth of each barrel ring
 var RR=[];for(i=0;i<N;i++)RR.push(RP-1-i*2.2);                    // radius at rest
 // wheel speed (deg/s): slow tick, spin up, hold through the dive, slow down again for the loop
 function sp(t){var up=M.ss(TL.spin[0],TL.spin[1],t),dn=1-M.ss(15.2,17.3,t);return Math.min(up,dn)}
 var BASE=20,acc=0,H=1/240;tab=[0];for(i=1;i<=TL.DUR/H;i++){acc+=sp((i-.5)*H)*H;tab.push(acc)}
 var need=Math.ceil((acc*430+BASE*TL.DUR)/360)*360-BASE*TL.DUR,MAX=need/acc;
 function ang(t){var x=t/H,k=Math.min(tab.length-2,Math.floor(x));return BASE*t+MAX*M.lerp(tab[k],tab[k+1],x-k)}
 function vel(t){return BASE+MAX*sp(t)}
 function gaze(t){ // small darts, zero at the loop point
  var a=M.sss(TL.saccade,TL.saccade+.09,t)-M.sss(3.45,3.55,t),b=M.sss(.62,.69,t)-M.sss(1.12,1.2,t),c=M.sss(17.15,17.22,t)-M.sss(17.6,17.68,t);
  return[9*a-5*b+4*c,-5*a+2*b-2*c]}
 function dil(t){ // pupil size
  var beat=.012*Math.sin(TAU*t*1/1.5)*(1-M.ss(4.2,4.8,t))*(t<9?1:M.ss(16,17,t));
  return 1+beat-.10*M.pulse(t,2.2,.9,1.3)+.13*M.ss(TL.dilate[0],TL.dilate[1],t)*(t<9?1:0)+.05*M.pulse(t,1.75,.12,.4)}
 function blink(t){var b=TL.blink;return M.ss(b[0],b[1],t)*(1-M.sss(b[2],b[3],t))}
 function init(){['Xfeath','Xskin','Xball','Xtread','Xfib','Xshad','Xspin','Xcrisp','Xblur','Xhub','Xchain','Xballs','Xdark','Xgaze','Xpup','Xwake','Xhi','Xlsh','Xlids','Xlds','Xlup','Xllp','Xlum','Xllm','XU','XO','Xvig','Xglow','Xfbg','Xstk','Xstkw'].forEach(function(k){n[k]=$(k)});
  for(var i=0;i<N;i++)n['t'+i]=$('Xt'+i);
  fe=[].map.call(document.querySelectorAll('.Xfe'),function(e,i){var p=e.getAttribute('data-p').split(' ').map(Number);return{e:e,x:p[0],y:p[1],a:p[2],k:p[3],th:p[4],ph:(i*2.399)%TAU}});
  balls=[].slice.call(document.querySelectorAll('.Xbl'));re=[].slice.call(document.querySelectorAll('.Xre'));spk=[].slice.call(document.querySelectorAll('.Xsp'))}
 function h(i,k){var x=Math.sin(i*127.1+k*311.7)*43758.5453;return x-Math.floor(x)}
 // sparks thrown off the chain while it runs fast. positions are pure functions of t
 function sparks(t){var on=t>2&&t<6;for(var i=0;i<spk.length;i++){var b=2.3+3.0*Math.pow(i/spk.length,.72),L=.26+.5*h(i,1)*h(i,6)+.12,u=t-b,e=spk[i];if(!on||u<0||u>L){e.style.display='none';continue}
   e.style.display='inline';var th=(i%5<3?1.75:-1.05)+(h(i,3)-.5)*.12,vt=-(700+1250*h(i,4)),vr=-60+760*Math.pow(h(i,5),1.5);
   var P=function(s){s=Math.max(0,s);var k=s*(1-.45*s);return[C[0]+Math.cos(th)*(276+vr*k)-Math.sin(th)*vt*k,C[1]+Math.sin(th)*(276+vr*k)+Math.cos(th)*vt*k+620*s*s]};
   var p=P(u),q=P(u-.045),d='M'+q[0].toFixed(1)+' '+q[1].toFixed(1)+'L'+p[0].toFixed(1)+' '+p[1].toFixed(1);for(var j=0;j<3;j++)e.children[j].setAttribute('d',d);e.setAttribute('opacity',(1-M.ss(.45,1,u/L)).toFixed(3))}}
 function rot(a){return'rotate('+a.toFixed(3)+' '+C[0]+' '+C[1]+')'}
 function sc(s){return'translate('+C[0]+' '+C[1]+') scale('+s.toFixed(5)+') translate('+-C[0]+' '+-C[1]+')'}
 function ringR(i,z,d){return z>=DEP[i]-.004?1e4:Math.min(1e4,RR[i]*d*DEP[i]/(DEP[i]-z))}
 function portal(t,z){var g=gaze(t),d=dil(t),k=z>0?Math.max(0,1-z*2):1;return{x:C[0]+g[0]*k,y:C[1]+g[1]*k,r:ringR(N-1,z,d)-1}}
 function show(e,v){e.style.display=v?'':'none'}
 function update(t,S){var d=dil(t),g=gaze(t),b=blink(t),z=S.z||0,a=ang(t),v=vel(t),i;
  var sig=z>0?1/Math.max(.02,1-z):S.sig,plane=z<.975;
  var off='translate('+(S.dx||0).toFixed(2)+' '+(S.dy||0).toFixed(2)+') ';n.XU.setAttribute('transform',off+sc(z>0?1:S.sig));n.XO.setAttribute('transform',off+sc(Math.min(sig,50)));
  // parts on the iris plane are scaled individually in the dive, so the barrel can keep its own perspective
  var ps=z>0?sc(Math.min(sig,45)):'',sh=z>0&&!plane;
  var k=z>0?Math.max(0,1-z*2):1;
  show(n.Xfeath,S.feath>.002&&!sh);n.Xfeath.style.opacity=S.grow?1:S.feath.toFixed(3);show(n.Xskin,S.skin>.002&&!sh);
  n.Xfbg.setAttribute('opacity',M.ss(.86,1,S.feath).toFixed(3));n.Xskin.setAttribute('opacity',S.skin.toFixed(3));
  var sq=1-.018*b;n.Xfeath.setAttribute('transform',ps);n.Xskin.setAttribute('transform',ps+sc(sq));
  n.Xball.setAttribute('opacity',(S.ball==null?1:S.ball).toFixed(3));
  n.Xball.setAttribute('transform','translate('+(g[0]*k).toFixed(2)+' '+(g[1]*k).toFixed(2)+')');
  for(i=0;i<n.Xball.children.length;i++){var c=n.Xball.children[i];if(c.id.slice(0,2)==='Xt'&&c.id!=='Xtread')break;
   if(c.id==='Xballs'||c.id==='Xdark')continue;if(!c._w){c._w=1;c._t=c.getAttribute('transform')||''}
   c.style.display=sh?'none':'';if(c.id!=='Xhub'&&c.id!=='Xtread'&&c.id!=='Xspin')c.setAttribute('transform',ps+c._t)}
  n.Xtread.setAttribute('transform',ps+rot(a));n.Xspin.setAttribute('transform',ps+rot(a));n.Xshad.setAttribute('transform',rot(a));
  var bl=M.ss(60,300,v);n.Xcrisp.setAttribute('opacity',(1-.62*bl).toFixed(3));show(n.Xblur,bl>.01);n.Xblur.setAttribute('opacity',bl.toFixed(3));n.Xshad.setAttribute('opacity',(.5*(1-.85*bl)).toFixed(3));
  n.Xglow.setAttribute('opacity',(bl*.3).toFixed(3));show(n.Xstkw,bl>.01);n.Xstk.setAttribute('opacity',(bl*.95).toFixed(3));n.Xstk.setAttribute('transform',rot(-58*(t-3)));sparks(t);n.Xfib.setAttribute('transform',sc(1+(d-1)*.35));n.Xhub.setAttribute('transform',ps+sc(d));
  n.Xchain.setAttribute('transform',rot(-a*.25));                      // chain runs the other way, whole turns only (see main)
  // barrel
  for(i=0;i<N;i++){var R=ringR(i,z,d),e=n['t'+i],nx=i<N-1?ringR(i+1,z,d):1;show(e,nx<1300);if(nx<1300){e.setAttribute('transform',sc(Math.min(R,2700)/RP)+rot(i===6?-a*.06-40:0))}}
  var r0=ringR(2,z,d),r1=ringR(3,z,d),bo=r1<1500;show(n.Xballs,bo);if(bo){r0=Math.min(r0,r1*1.6);var w=(r0-r1)/2,m=r1+w;for(i=0;i<24;i++){var th=(i*15+a*.5)/360*TAU;balls[i].setAttribute('cx',(C[0]+Math.cos(th)*m).toFixed(2));balls[i].setAttribute('cy',(C[1]+Math.sin(th)*m).toFixed(2));balls[i].setAttribute('r',Math.min(w*.96,m*.125).toFixed(2))}
   // rings deeper than the bearing must sit above the balls
   if(n.Xballs.nextSibling!==n.t3)n.Xball.insertBefore(n.Xballs,n.t3)}
  n.Xdark.setAttribute('r',Math.min(3000,ringR(N-1,z,d)+1).toFixed(1));
  // over
  show(n.XO,z<.8&&S.over!==0);var fo=1-M.ss(.22,.66,z);n.XO.setAttribute('opacity',(fo*(S.ball==null?1:S.ball)).toFixed(3));
  n.Xgaze.setAttribute('transform','translate('+(g[0]*k).toFixed(2)+' '+(g[1]*k).toFixed(2)+')');n.Xpup.setAttribute('transform',sc(d));
  n.Xwake.setAttribute('opacity',(S.dark||0).toFixed(3));
  n.Xhi.setAttribute('transform','translate('+(-g[0]*.35).toFixed(2)+' '+(-g[1]*.35).toFixed(2)+')');
  n.Xlsh.setAttribute('transform','translate(0 '+(b*330).toFixed(1)+')');
  // lids
  show(n.Xlids,b>.001);if(b>.001){var x0=C[0]-RL-12,x1=C[0]+RL+12,U=M.lerp(-RL-70,100,b),uc=M.lerp(-120,38,b),L=M.lerp(RL+60,100,M.clamp(b*1.04)),lc=M.lerp(150,38,b);
   var q=function(c,m){return'M'+x0+' '+(C[1]+c).toFixed(1)+'Q'+C[0]+' '+(C[1]+2*m-c).toFixed(1)+' '+x1+' '+(C[1]+c).toFixed(1)};
   var pu=q(uc,U),pl=q(lc,L);n.Xlup.setAttribute('d',pu+'V-400H'+x0+'Z');n.Xllp.setAttribute('d',pl+'V1600H'+x0+'Z');
   n.Xlum.setAttribute('transform','translate(0 '+((U-100)*.9).toFixed(1)+')');n.Xllm.setAttribute('transform','translate(0 '+((L-100)*.9).toFixed(1)+')');
   n.Xlds.setAttribute('d',pu+pl);for(i=0;i<re.length;i++)re[i].setAttribute('d',pu+pl)}
  // plumage
  if(S.feath>.002&&!sh){var gust=M.pulse(t,1.3,.18,.8);for(i=0;i<fe.length;i++){var F=fe[i],w2=2.1*Math.sin(TAU*(t*3/18)+F.th*.07+F.ph*.25)+1.2*Math.sin(TAU*(t*8/18)+F.ph)+gust*3.5*Math.sin(F.ph+t*14);var gr=S.grow?M.ss((8-F.k)*.085,(8-F.k)*.085+.3,S.feath):1;F.e.style.display=gr<.02?'none':'';F.e.setAttribute('transform','translate('+F.x+' '+F.y+') rotate('+(F.a+w2).toFixed(2)+')'+(gr<1?' scale('+gr.toFixed(3)+')':''))}}
  show(n.Xvig,S.vig>.002);n.Xvig.setAttribute('opacity',S.vig.toFixed(3))}
 return{init:init,update:update,portal:portal,ang:ang,vel:vel,C:C}})();
