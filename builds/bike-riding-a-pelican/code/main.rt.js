// Joins eye and ride into one camera move. window.seek(t) draws the film at time t (seconds).
(function(){
 var $=function(i){return document.getElementById(i)},W=960,H=540,EC=[960,548],root=$('film'),XU=$('XU'),XO=$('XO'),WP=$('WP'),WC=$('WC'),clip=$('Wcc'),lay=[].slice.call(WC.children).map(function(e){return{e:e,D:+e.getAttribute('data-d')}});
 var ZEND=2.36,DW=ZEND/(1-.36),SEND=486/14.5,mode='';
 EYE.init();RIDE.init();
 function order(m){if(m===mode)return;mode=m;if(m==='push'){root.insertBefore(WP,XU)}else{root.insertBefore(WP,XO)}WP.setAttribute('clip-path',m==='portal'?'url(#Wclip)':'none');if(m!=='portal')WP.removeAttribute('clip-path')}
 function show(e,v){e.style.display=v?'':'none'}
 window.state=function(t){t=((t%TL.DUR)+TL.DUR)%TL.DUR;var S={t:t};
  var x=M.inv(TL.dive[0],TL.dive[1],t);var zc0=.13*M.ss(1.5,4.9,t);S.z=t<TL.ride?zc0+(ZEND-zc0)*M.ss(0,1,Math.pow(x,1.75)):0;
  var p=M.inv(TL.push[0],TL.push[1],t);p=M.sss(0,1,Math.pow(p,.92));S.p=p;S.s=Math.exp(Math.log(SEND)*p);S.sig=t<TL.ride?1:S.s*14.5/486;
  return S};
 window.seek=function(t){var S=state(t);t=S.t;var sg=S.sig,E;
  if(t<TL.ride){order('portal');
   E={z:Math.max(1e-6,S.z),feath:1-M.ss(.45,.8,S.z),skin:1,ball:1,vig:1-M.ss(.1,1,S.z),dark:0}}
  else if(t<TL.macro[0]){order('full');E=null}
  else{var f=M.inv(.30,.86,sg);E={grow:1,z:0,sig:sg,feath:f,skin:M.ss(.075,.17,sg),ball:M.ss(.075,.17,sg),vig:M.ss(.5,1,f),dark:1-M.ss(TL.wake[0],TL.wake[1],t)};order(f>=.999?'portal':'push')}
  var e=null,sx=0,sy=0;if(S.p>0&&mode!=='portal'){e=RIDE.eye(t);var q=M.sss(0,1,M.inv(TL.push[0],TL.push[1]-.9,t));sx=M.lerp(e.x,EC[0],q);sy=M.lerp(e.y,EC[1],q);if(E){E.dx=sx-EC[0];E.dy=sy-EC[1]}}
  show(XU,!!E);if(E){EYE.update(t,E)}else{show(XO,false);show($('Xvig'),false)}
  // world
  var vis=!(mode==='portal'&&E&&E.dark>=.999);show(WP,vis);if(!vis)return;
  RIDE.update(t);
  var w=1,ox=W,oy=H,px=W,py=H,cam=[0,0],zc=0;
  if(mode==='portal'){var zz=t<TL.ride?S.z:0,po=EYE.portal(t,E.z),ps=E.z>0?1:E.sig,k=zz/ZEND;k=k*k*(3-2*k);
   clip.setAttribute('cx',(EC[0]+(po.x-EC[0])*ps).toFixed(2));clip.setAttribute('cy',(EC[1]+(po.y-EC[1])*ps).toFixed(2));clip.setAttribute('r',Math.min(6000,po.r*ps).toFixed(2));
   w=.36*DW/(DW-zz)*(zz>0?1:ps);px=M.lerp(1095,W,k);py=M.lerp(575,H,k);ox=M.lerp(EC[0],W,k);oy=M.lerp(EC[1],H,k)}
  else if(S.p>0){zc=1-1/S.s;cam=[e.x-W-(sx-W)/S.s,e.y-H-(sy-H)/S.s]}
  WC.setAttribute('transform','translate('+ox.toFixed(3)+' '+oy.toFixed(3)+') scale('+w.toFixed(5)+') translate('+(-px).toFixed(3)+' '+(-py).toFixed(3)+')');
  for(var i=0;i<lay.length;i++){var L=lay[i],D=L.D;if(D-zc<.012){L.e.style.display='none';continue}L.e.style.display='';var s=D/(D-zc);L.e.setAttribute('transform','translate('+W+' '+H+') scale('+s.toFixed(5)+') translate('+(-W-cam[0]/D).toFixed(4)+' '+(-H-cam[1]/D).toFixed(4)+')')}
 };
 seek(0);
 if(!window.__manual&&!/manual/.test(location.hash)){var t0=performance.now();(function f(n){seek((n-t0)/1000);requestAnimationFrame(f)})(t0)}
})();
