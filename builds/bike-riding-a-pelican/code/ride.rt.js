// Ride runtime. RIDE.init(), RIDE.update(t), RIDE.eye(t). Needs TL and M from timeline.js.
var RIDE = (function(){
  var DUR=TL.DUR, D=Math.PI/180, TAU=Math.PI*2, N={}, night=-1, dirty=[];
  var lerp=M.lerp, clamp=M.clamp, ss=M.ss;
  function mod(t){t=t%DUR;return t<0?t+DUR:t}
  function w(n,t,ph){return Math.sin(TAU*n*t/DUR+(ph||0))}            // n whole cycles per loop
  function n1(x){return (Math.round(x*10)/10)+''}
  function n2(x){return (Math.round(x*100)/100)+''}
  function n3(x){return (Math.round(x*1000)/1000)+''}
  function cr(p,closed){var n=p.length,k=1/6,g=function(i){return closed?p[(i+n)%n]:p[clamp(i,0,n-1)]},s='M'+n1(p[0][0])+' '+n1(p[0][1]),m=closed?n:n-1;
    for(var i=0;i<m;i++){var a=g(i-1),b=g(i),c=g(i+1),d=g(i+2);s+='C'+n1(b[0]+(c[0]-a[0])*k)+' '+n1(b[1]+(c[1]-a[1])*k)+' '+n1(c[0]-(d[0]-b[0])*k)+' '+n1(c[1]-(d[1]-b[1])*k)+' '+n1(c[0])+' '+n1(c[1])}
    return s+(closed?'Z':'')}
  function crAt(p,u){var n=p.length-1,x=clamp(u,0,1)*n,i=Math.min(n-1,Math.floor(x)),t=x-i,g=function(j){return p[clamp(j,0,n)]},a=g(i-1),b=g(i),c=g(i+1),d=g(i+2);
    var q=function(k){return .5*((2*b[k])+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t)};return[q(0),q(1)]}
  // 2x3 matrices [a b c d e f]
  function mul(m,n){return[m[0]*n[0]+m[2]*n[1],m[1]*n[0]+m[3]*n[1],m[0]*n[2]+m[2]*n[3],m[1]*n[2]+m[3]*n[3],m[0]*n[4]+m[2]*n[5]+m[4],m[1]*n[4]+m[3]*n[5]+m[5]]}
  function tr(x,y){return[1,0,0,1,x,y]}
  function rot(a,x,y){var c=Math.cos(a*D),s=Math.sin(a*D);x=x||0;y=y||0;return[c,s,-s,c,x-c*x+s*y,y-s*x-c*y]}
  function ap(m,p){return[m[0]*p[0]+m[2]*p[1]+m[4],m[1]*p[0]+m[3]*p[1]+m[5]]}
  function ms(m){return'matrix('+[n3(m[0]*1),n3(m[1]),n3(m[2]),n3(m[3]),n2(m[4]),n2(m[5])].join(' ')+')'}
  function msf(m){return'matrix('+m.map(function(v){return v.toFixed(5)}).join(' ')+')'}

  // ---------------------------------------------------------------- clocks
  // travel: 0..1 over the loop, faster during the surge, whole tiles at the end
  var T_=[],TN=DUR*240;
  function surge(t){t=mod(t);return ss(TL.snap,TL.snap+.55,t)*(1-ss(TL.white[2]+.1,TL.white[2]+1.5,t))}
  (function(){var s=0;T_.push(0);for(var i=0;i<TN;i++){s+=1+3.1*surge((i+.5)/240);T_.push(s)}for(i=0;i<=TN;i++)T_[i]/=s})();
  function travel(t){t=mod(t);var x=t*240,i=Math.min(TN-1,Math.floor(x));return lerp(T_[i],T_[i+1],x-i)}
  // wingbeats: [start, length, depth]. Between beats the bird glides.
  var BEATS=[[.35,1.5,.75],[1.95,1.45,.85],[4.3,1.4,.9],[5.75,1.35,1],[7.15,1.1,.8],[8.25,.62,1.08],[8.87,.6,1.1],[9.47,.6,1.1],[10.07,.66,1.1],[10.73,.95,1],[11.75,1.4,.9],[13.9,1.6,.75],[16.0,1.5,.7]];
  var GL=3;
  function key(a,b,u){u=clamp(u);return a+(b-a)*(.5-.5*Math.cos(Math.PI*u))}
  function beat(t){t=mod(t);for(var i=0;i<BEATS.length;i++){var b=BEATS[i];if(t>=b[0]&&t<b[0]+b[1])return{p:(t-b[0])/b[1],a:b[2]}}return{p:0,a:0}}
  function flap(t){var b=beat(t),p=b.p,a=b.a,g=GL+1.6*w(5,t,.4);if(!a)return g;
    var up=GL+(12-GL)*a,dn=GL-(GL+43)*a;return p<.2?key(g,up,p/.2):p<.56?key(up,dn,(p-.2)/.36):key(dn,g,(p-.56)/.44)}
  function fold(t){var b=beat(t);return b.a?Math.max(0,Math.sin(Math.PI*clamp((b.p-.55)/.42)))*b.a:0}     // wrist flex on the upstroke
  function drive(t){var b=beat(t);return b.a?Math.max(0,Math.sin(Math.PI*clamp((b.p-.18)/.42)))*b.a:0}    // load on the downstroke

  // ---------------------------------------------------------------- pose
  var SNAP=TL.snap;
  function kick(t){t=mod(t);var d=t-SNAP;return d<0||d>3?0:Math.exp(-d*3.2)*Math.sin(Math.min(1,d/.1)*Math.PI/2)}   // sharp attack, decays
  function ring_(t,fr,dk){t=mod(t);var d=t-SNAP;return d<0||d>3.5?0:Math.exp(-d*dk)*Math.sin(TAU*fr*d)}
  function pose(t){
    var fl=flap(t-.07),s=surge(t),k=kick(t);
    var by=.34*(fl-GL)+7*w(4,t,.6)+5*w(7,t,2)-12*s, bx=11*w(3,t,1)+26*s-20*k, br=.055*(fl-GL)+.9*w(5,t,.3)-2.2*s-2.5*k;
    var Bm=mul(tr(bx,by),rot(br,950,640));
    var hy=.14*(flap(t-.16)-GL)+5*w(4,t,.1)-9*s-9*k, hx=9*w(3,t,.6)+34*s-30*k, hr=1.3*w(4,t,1.2)-.6*w(9,t)-1.5*s-6*k+3*ring_(t,2.2,2.4);
    var Hm=mul(tr(hx,hy),rot(hr,1310,380));
    // the bike posts a beat behind the bird, like a jockey
    var pl=flap(t-.24)-flap(t-.07), post=-.20*Math.abs(pl)-3*Math.max(0,w(11,t))*(1+1.2*s), lift=-9.5*(ss(SNAP,SNAP+.16,mod(t))*(1-ss(SNAP+.45,SNAP+1.25,mod(t))));
    var ba=-17+.10*pl+1.1*w(6,t,.9)+2.5*s+lift;
    var Km=mul(Bm,mul(tr(742,508+post),mul(rot(ba),[.98,0,0,.98,0,0])));
    return{B:Bm,H:Hm,K:Km,s:s,k:k}}

  // ---------------------------------------------------------------- wings: 3D rig around frame A's pose
  var KX=-.535,KY=.465;                       // screen = (x + KX z, -u + KY z); z>0 is toward the viewer
  function pj(v){return[v[0]+KX*v[2],-v[1]+KY*v[2]]}
  function rx(v,a){var c=Math.cos(a*D),s=Math.sin(a*D);return[v[0],v[1]*c+Math.abs(v[2])*s,(v[2]<0?-1:1)*(Math.abs(v[2])*c-v[1]*s)]}
  function bone(dx,dy,z){return[dx-KX*z,KY*z-dy,z]}
  var WG=[
    {S:[1075,560],b:[bone(90,-135,-230),bone(125,-163,-215),bone(150,-112,-185)],f:[20,38,84],J:[[1075,560],[1165,425],[1290,262],[1440,150]]},
    {S:[1108,628],b:[bone(-24,114,245),bone(-99,100,215),bone(-185,83,178)],f:[-8,6,76],J:[[1108,628],[1084,742],[985,842],[800,925]]}];
  function norm(v){var m=Math.hypot(v[0],v[1],v[2]);return[v[0]/m,v[1]/m,v[2]/m]}
  WG.forEach(function(g){g.sp=g.b.map(norm)});
  function wingAt(g,t){
    var a0=flap(t),a1=flap(t-.05)*1.04,a2=flap(t-.105)*1.12,a3=flap(t-.15)*1.18,fo=fold(t),dr=drive(t-.05);
    a0-=0;var R=[a0,a1,a2];
    var b=g.b.map(function(v,i){var q=rx(v,R[i]);if(i==2){q=[q[0]-70*fo,q[1],q[2]*(1-.22*fo)]}if(i==1)q=[q[0]+26*fo,q[1],q[2]*(1-.10*fo)];return q});
    var J=[g.S],i,p;for(i=0;i<3;i++){p=pj(b[i]);J.push([J[i][0]+p[0],J[i][1]+p[1]])}
    return{J:J,a:[a0,a1,a2,a3],fo:fo,dr:dr,arm:[J[0],J[1],J[2]],hand:[J[2],[(J[2][0]+J[3][0])/2,(J[2][1]+J[3][1])/2],J[3]]}}
  function dir3(fa,sp,tw){var c=Math.cos(fa*D),s=Math.sin(fa*D);return[-c+sp[0]*s,sp[1]*s+tw*c,sp[2]*s]}
  function across(fa,sp){var c=Math.cos(fa*D),s=Math.sin(fa*D);return[s+sp[0]*c,sp[1]*c,sp[2]*c]}
  function featherPose(g,W,q){
    var hand=q.seg,u=q.u,base=crAt(hand?W.hand:W.arm,u);
    var fa=hand?lerp(g.f[1],g.f[2],Math.pow(u,.85)):lerp(g.f[0],g.f[1],Math.pow(u,1.3));
    var sp=hand?g.sp[2]:(u<.5?g.sp[0]:g.sp[1]);
    var al=hand?lerp(W.a[2],W.a[3],u):lerp(W.a[0],W.a[1],u)*(g===WG[1]?ss(-.15,.6,u):1);
    var fa2=fa+(hand?(6*W.dr-13*W.fo)*u:0);
    var d0=pj(dir3(fa,sp,0)),d1=pj(dir3(fa2,rx(sp,al),-.10*W.dr*(hand?1:u)));
    var L0=Math.hypot(d0[0],d0[1]),L1=Math.hypot(d1[0],d1[1]);
    var da=Math.atan2(d0[0]*d1[1]-d0[1]*d1[0],d0[0]*d1[0]+d0[1]*d1[1])/D;
    var c0=pj(across(fa,sp)),c1=pj(across(fa2,rx(sp,al)));
    var w0=Math.abs(d0[0]*c0[1]-d0[1]*c0[0])/L0,w1=Math.abs(d1[0]*c1[1]-d1[1]*c1[0])/L1;
    var sx=clamp(L1/L0,.45,1.3),sy=clamp(w1/Math.max(.2,w0),.34,1.45);
    return[base[0]+q.ox,base[1],q.a+da,sx,sy]}

  // ---------------------------------------------------------------- neck
  var NK=[[1130,600],[1205,565],[1262,505],[1262,430],[1292,372],[1345,348]],NW_=[92,82,62,50,44,42],NB=[0,0,.22,.62,.94,1];
  function neckFrame(S,t){var p=crAt(S,t),a=crAt(S,Math.max(0,t-.02)),b=crAt(S,Math.min(1,t+.02)),dx=b[0]-a[0],dy=b[1]-a[1],m=Math.hypot(dx,dy)||1,x=t*(NW_.length-1),i=Math.min(NW_.length-2,Math.floor(x));return{p:p,n:[-dy/m,dx/m],w:lerp(NW_[i],NW_[i+1],x-i),a:Math.atan2(dy,dx)/D}}

  // ---------------------------------------------------------------- night palette
  function hx(c){if(c.length==4)c='#'+c[1]+c[1]+c[2]+c[2]+c[3]+c[3];var n=parseInt(c.slice(1),16);return[n>>16,n>>8&255,n&255]}
  function hs(a){return'#'+a.map(function(v){return Math.round(clamp(v,0,255)).toString(16).padStart(2,'0')}).join('')}
  var CL=['#061226','#123052','#2f5f88','#6fa3c4','#bcdcee','#f4fbff'].map(hx),HR=['#020813','#0b2036','#21486a','#5b8cb0','#b4d4e8','#f2faff'].map(hx);
  function rp(c,t){t=clamp(t)*(c.length-1);var i=Math.min(c.length-2,Math.floor(t)),k=t-i;return[0,1,2].map(function(j){return lerp(c[i][j],c[i+1][j],k)})}
  function nightOf(c,kind){var a=hx(c),l=(.3*a[0]+.59*a[1]+.11*a[2])/255,mx=Math.max(a[0],a[1],a[2]),mn=Math.min(a[0],a[1],a[2]),sat=mx?(mx-mn)/mx:0;
    if(kind=='c')return hs(rp(CL,Math.pow(clamp((l-.2)/.8),1.75)));
    var cool=rp(HR,Math.pow(l,1.45)),mu=[a[0]*.86,a[1]*.70,a[2]*.82+16],k=clamp((sat-.40)/.30)*.90;
    return hs([0,1,2].map(function(i){return lerp(cool[i],mu[i],k)}))}

  function nums(e){return e.getAttribute('data-w').split(',').map(Number)}
  function all(c){return Array.prototype.slice.call(document.querySelectorAll('.'+c))}
  function init(){
    var id=function(i){return document.getElementById(i)};
    'Rday Rnight Rb1 Rb2 Rb3 Rjn Rhead Rhead2 Rnkf Rnkp Rbike Rpouch Rwr Rwf Rcba Rcbp Rcfa Rcfp Rring Rchain Rsa Rsa0 Rsa1 Rsa2 Rsb Rsb0 Rsb1 Rsb2 Rbeam Rbeamw Rispk Rscr Rmotes Rsts Rlfs Rwin Rwout Rwc Rwh Rfl Rvig'.split(' ').forEach(function(k){N[k]=id(k)});
    N.wf=all('Rw').map(function(e){var d=nums(e);return{e:e,w:d[0],seg:d[1],u:d[2],a:d[3],ox:d[4]}});
    N.ed=[all('Re0'),all('Re1')];
    ['Rn','Rtail','Rcrest','Rfr','Rscroll','Rmote','Rst','Rlf','Rtw'].forEach(function(c){N[c]=all(c).map(function(e){return{e:e,d:nums(e)}})});
    ['Rrein','Rwisp','Rin','Rout','Rss','Rrays'].forEach(function(c){N[c]=all(c)});
    N.wr=N.Rwr.firstElementChild;N.wfr=N.Rwf.firstElementChild;
    // colours that change at night
    var add=function(e,at,kind){var v=e.getAttribute(at);if(v&&/^#[0-9a-f]{3,6}$/i.test(v))dirty.push([e,at,v,nightOf(v,kind)])};
    Array.prototype.forEach.call(document.querySelectorAll('[id^="Rp"] stop'),function(s){if(/^Rp[ck]\d/.test(s.parentNode.id))add(s,'stop-color','c')});
    Array.prototype.forEach.call(document.querySelectorAll('[id^="Rh"] stop'),function(s){add(s,'stop-color','h')});
    Array.prototype.forEach.call(id('Rhero').querySelectorAll('[fill^="#"],[stroke^="#"]'),function(e){if(e.closest('#Rbeamw')||e.closest('#Reye'))return;add(e,'fill','h');add(e,'stroke','h')});
    night=-1}
  function isNight(t){return t>=TL.white[1]&&t<15.72?1:0}
  function set(e,a,v){e.setAttribute(a,v)}

  var SC1=[[232,-178],[180,-212],[110,-216],[40,-252],[-40,-246],[-118,-292]],SC2=[[232,-172],[170,-188],[100,-180],[30,-206],[-50,-190],[-140,-214]];
  function scarf(id,C,w0,w1,t,ph,s,k){
    var n=34,pts=[],dist=travel(t),i,u,p,A=[],B_=[];
    for(i=0;i<=n;i++){u=i/n;p=crAt(C,u);var wave=u*u*(17+9*s)*Math.sin(u*7.2-TAU*(22*dist+3*t/DUR)+ph)+u*8*Math.sin(u*13-TAU*(38*dist)+ph*2);
      pts.push([p[0]-u*46*s+u*34*k,p[1]+wave+u*(26*s)-u*u*30*k])}
    for(i=0;i<=n;i++){u=i/n;var a=pts[Math.max(0,i-1)],b=pts[Math.min(n,i+1)],dx=b[0]-a[0],dy=b[1]-a[1],m=Math.hypot(dx,dy)||1,wd=lerp(w0,w1,u)*(1+.26*Math.sin(u*13-TAU*20*dist+ph));A.push([pts[i][0]-dy/m*wd,pts[i][1]+dx/m*wd]);B_.push([pts[i][0]+dy/m*wd,pts[i][1]-dx/m*wd])}
    set(N[id],'d',cr(A.concat(B_.reverse()),true));
    [.3,0,-.4].forEach(function(q,j){set(N[id+j],'d',cr(pts.map(function(p,i){var u=i/n;return[p[0],p[1]+q*lerp(w0,w1,u)*1.3+Math.sin(i*.33+j)*2]})))})}

  function slack(t){t=mod(t);                                       // 1 = loose, 0 = taut
    var d=t-SNAP;if(d<-.5)return 1+.10*w(8,t,.5);if(d<0)return 1+.10*w(8,t,.5)+.55*ss(-.5,-.06,d);if(d<.07)return lerp(1.55,-.04,d/.07);
    return -.04+(1+.10*w(8,t,.5)+.04)*ss(.9,3,d)+.16*Math.exp(-d*4.5)*Math.sin(d*38)}
  function reins(t,p){
    // the rein runs bar -> under the jaw -> bit, so it never crosses the face even when taut
    var a=ap(p.K,[322,-184]),g=ap(p.H,[1330,401]),b=ap(p.H,[1448,386]),sl=slack(t),d=mod(t)-SNAP,pts=[],n=22,i,u,e;
    var wv=d>=0&&d<1.1?Math.exp(-d*4)*26:0;
    for(i=0;i<=n;i++){u=i/n;e=Math.sin(Math.PI*u);var o=sl*50*4*u*(1-u)+wv*e*Math.sin(u*13-d*46)+sl*5*e*w(16,t,-u*5);pts.push([a[0]+(g[0]-a[0])*u,a[1]+(g[1]-a[1])*u+o])}
    for(i=1;i<=5;i++){u=i/5;pts.push([g[0]+(b[0]-g[0])*u,g[1]+(b[1]-g[1])*u+(8+7*clamp(sl))*Math.sin(Math.PI*u)])}
    var s=cr(pts);N.Rrein.forEach(function(e){set(e,'d',s)})}

  // ---------------------------------------------------------------- whiteout
  function hash(i,k){var x=Math.sin(i*127.1+k*311.7)*43758.5453;return x-Math.floor(x)}
  var WI=TL.white;
  function white(t){
    var i,a=WI[0]-.35,on=t>a&&t<WI[1],of=t>=WI[1]&&t<WI[2]+.75;
    set(N.Rwin,'display',on?'inline':'none');set(N.Rwout,'display',of?'inline':'none');
    var fl=1-ss(.025,.2,Math.abs(t-WI[1]));set(N.Rfl,'display',fl>0?'inline':'none');set(N.Rfl,'opacity',n3(fl));  // hides the day to night swap
    if(on){var q=(t-a)/(WI[1]-a);
      N.Rin.forEach(function(e,i){var st=hash(i,1)*.5,u=(q-st)/(1-st);if(u<=0){set(e,'display','none');return}
        // a cloud wall: far puffs first, sweeping in from the right and growing past the lens
        var z=1/lerp(.55,3.1,Math.pow(u,1.7)),lane=(i%9)/8-.5,x=960+(lane*1500+(hash(i,5)-.5)*420)*Math.min(1.5,.75/z)+lerp(1500,0,Math.pow(clamp(u*1.35),.62)),y=590+((hash(i,3)-.46)*900)*Math.min(1.5,.75/z),s=(1.7+1.5*hash(i,4))/z;
        set(e,'display','inline');set(e,'opacity',n2(clamp(u*4)));set(e,'transform','translate('+n1(x)+' '+n1(y)+') rotate('+n1((hash(i,6)-.5)*40)+') scale('+n3(s*1.25)+' '+n3(s)+')')});
      set(N.Rwc,'opacity',n3(ss(.84,1,q)))}
    if(of){var v=(t-WI[1])/(WI[2]-WI[1]),o=Math.pow(clamp((v-.10)/.9,0,2.4),1.55),R=o*1180,cx=1000,cy=500,pts=[];
      for(i=0;i<40;i++){var an=i/40*TAU,rr=Math.max(0,R-170)*(1+.16*Math.sin(an*3+1)+.10*Math.sin(an*5+v*2)+.06*Math.sin(an*9));pts.push([cx+Math.cos(an)*rr*1.12,cy+Math.sin(an)*rr*.86])}
      set(N.Rwh,'d','M-300 -300H2220V1380H-300Z'+(R>174?cr(pts.reverse(),true):''));set(N.Rwh,'opacity',n3(1-ss(1.15,1.7,v)));
      N.Rout.forEach(function(e,i){var an=(i%32+.5*hash(i,1)+(i>31?.5:0))/32*TAU,layer=i>31?1:0,rr=R*(1+.16*Math.sin(an*3+1)+.10*Math.sin(an*5+v*2))*(layer?1.28:1.02)+layer*120+26+900*hash(i,9)*(1-ss(0,.55,v));
        var s=(1.5+1.5*hash(i,4))*(1.55+.8*o+layer*.4);
        set(e,'opacity',n2(ss(0,.10,v)*(1-ss(1.35,2.1,v+.3*hash(i,7)))));
        set(e,'transform','translate('+n1(cx+Math.cos(an)*rr*1.12)+' '+n1(cy+Math.sin(an)*rr*.86)+') rotate('+n1((hash(i,6)-.5)*60+v*14*(hash(i,8)-.5))+') scale('+n3(s)+')')})}}

  var WISP=[[1.3,1.35,1170,4.6],[3.1,1.6,1190,5.2],[6.9,1.15,1130,5.4],[11.1,1.2,1160,5.0],[12.9,1.5,1200,4.4]];  // centre time, crossing time, y, scale

  function update(t0){
    var t=mod(t0),p=pose(t),nt=isNight(t),tv=travel(t),i,q;
    if(nt!==night){night=nt;for(i=0;i<dirty.length;i++)dirty[i][0].setAttribute(dirty[i][1],dirty[i][2+nt]);set(N.Rday,'display',nt?'none':'inline');set(N.Rnight,'display',nt?'inline':'none');set(N.Rscr,'display',nt?'none':'inline')}
    var ry='rotate('+n2(2.4*w(2,t))+' 812 372)';N.Rrays.forEach(function(e){set(e,'transform',ry)});
    N.Rscroll.forEach(function(o){set(o.e,'transform','translate('+n2(-2400*((tv*o.d[0])%1))+' 0)')});
    // body, joints
    var bm=msf(p.B);set(N.Rb1,'transform',bm);set(N.Rb2,'transform',bm);set(N.Rb3,'transform',bm);
    var hm=msf(p.H);set(N.Rhead,'transform',hm);set(N.Rhead2,'transform',hm);
    var W=[wingAt(WG[0],t),wingAt(WG[1],t)];
    for(i=0;i<N.wf.length;i++){q=N.wf[i];var o=featherPose(WG[q.w],W[q.w],q);set(q.e,'transform','translate('+n1(o[0])+' '+n1(o[1])+') rotate('+n2(o[2])+') scale('+n3(o[3])+' '+n3(o[4])+')')}
    for(i=0;i<2;i++){var J=W[i].J,h=W[i].hand[1],e=cr([J[0],J[1],J[2],h,J[3]]);N.ed[i].forEach(function(x){set(x,'d',e)})}
    var fl=flap(t-.12)-GL;
    N.Rtail.forEach(function(o,i){set(o.e,'transform','translate('+o.d[0]+' '+o.d[1]+') rotate('+n2(o.d[2]+(i-4)*(.10*-fl*.35+1.2*p.s)+1.5*w(7,t,i*.5)+1.3*p.s*w(31,t,i))+')')});
    // neck
    var S=NK.map(function(c,i){var a=ap(p.B,c),b=ap(p.H,c),k=NB[i];return[lerp(a[0],b[0],k),lerp(a[1],b[1],k)]}),l=[],r=[];
    for(i=0;i<=24;i++){var fr=neckFrame(S,i/24);l.push([fr.p[0]+fr.n[0]*-fr.w,fr.p[1]-fr.n[1]*fr.w]);r.push([fr.p[0]+fr.n[0]*fr.w,fr.p[1]+fr.n[1]*fr.w])}
    var nd=cr(l.concat(r.reverse()),true);set(N.Rnkf,'d',nd);set(N.Rnkp,'d',nd);
    var memo={};N.Rn.forEach(function(o){var d=o.d,f=memo[d[0]]||(memo[d[0]]=neckFrame(S,d[0]));set(o.e,'transform','translate('+n1(f.p[0]+f.n[0]*f.w*d[1]+d[3])+' '+n1(f.p[1]+f.n[1]*f.w*d[1]+d[4])+') rotate('+n1(f.a+180+d[2]+1.6*w(9,t,d[0]*9))+')')});
    var jm=mul(p.B,rot((Math.atan2(p.H[1],p.H[0])-Math.atan2(p.B[1],p.B[0]))/D*.2,1150,610));set(N.Rjn,'transform',msf(jm));
    N.Rcrest.forEach(function(o){var d=o.d;set(o.e,'transform','translate('+d[0]+' '+d[1]+') rotate('+n2(d[2]+3.4*w(10,t,d[3]*.55)+(1.4+2.2*p.s)*w(34,t,d[3]*.9)-(d[3]-5)*1.3*p.s+9*p.k)+')')});
    // pouch swings from the jaw line
    var sw=.010*(flap(t-.2)-GL)*-1+.03*w(6,t,.5)+.17*ring_(t,2.6,2.2)+.10*p.s*w(27,t)*.35, sv=1+.0022*(flap(t-.1)-GL)*-1+.025*w(8,t)+.14*ring_(t,3.1,2.4)-.05*p.s;
    set(N.Rpouch,'transform',msf([1,.0,sw,sv,-sw*400,400-sv*400]));
    // bike
    set(N.Rbike,'transform',msf(mul(inv(p.B),p.K)));set(N.Rbeamw,'transform',msf(p.K));
    var wa=360*13*tv,ca=360*5*tv+60;set(N.wr,'transform','rotate('+n2(wa)+')');set(N.wfr,'transform','translate(296 0) rotate('+n2(wa+5)+')');
    set(N.Rring,'transform','rotate('+n2(ca)+')');set(N.Rcfa,'transform','rotate('+n2(ca)+')');set(N.Rcba,'transform','rotate('+n2(ca+180)+')');
    var cx=Math.cos(ca*D)*48,cy=Math.sin(ca*D)*48;set(N.Rcfp,'transform','translate('+n2(121+cx)+' '+n2(20+cy)+') rotate('+n2(17+6*w(5,t))+')');set(N.Rcbp,'transform','translate('+n2(121-cx)+' '+n2(20-cy)+') rotate('+n2(17+6*w(5,t,2))+')');
    set(N.Rchain,'stroke-dashoffset',n2(-ca*D*30%6));
    scarf('Rsa',SC1,9,24,t,0,p.s,p.k);scarf('Rsb',SC2,7,20,t,1.9,p.s,p.k);
    N.Rfr.forEach(function(o){var d=o.d;set(o.e,'transform','translate('+d[0]+' '+d[1]+') rotate('+n1(10+(8+26*p.s)*(1+.5*w(13,t,d[2]*.6))*.8)+')')});
    reins(t,p);
    set(N.Rispk,'transform','rotate('+n2(360*tv)+' 1350 339)');
    // headlight
    var on=ss(SNAP+.06,SNAP+.16,t)*(1-ss(15.3,15.7,t)),fk=t>SNAP+.16&&t<SNAP+.34?.35+.65*Math.abs(Math.sin((t-SNAP)*60)):1;
    set(N.Rbeam,'opacity',n3(on*fk*(nt?.92:.95)*(1+.03*w(40,t))));set(N.Rbeamw,'display',on>0?'inline':'none');
    // screen-space dressing
    N.Rmote.forEach(function(o){var d=o.d,x=(d[0]-2100*tv*d[2]*1+4200)%2100;x=((d[0]-2100*((tv*d[2]*2)%1))+2100)%2100-90;set(o.e,'cx',n1(x));set(o.e,'cy',n1(d[1]+16*w(3+d[2],t,d[3])))});
    set(N.Rmotes,'opacity',nt?'.55':'1');
    var so=ss(SNAP+.05,SNAP+.4,t)*(1-ss(TL.white[2]+.3,TL.white[2]+1.3,t));set(N.Rsts,'display',so>0?'inline':'none');
    if(so>0){set(N.Rsts,'opacity',n3(so*(nt?.6:.8)));N.Rst.forEach(function(o){var d=o.d;set(o.e,'transform','translate('+n1(((d[0]-3600*d[2]*(t-SNAP))%3400+6800)%3400-1100)+' '+d[1]+') scale('+n2(.6+.7*so)+' 1)')})}
    var lo=t>SNAP&&t<TL.white[2]+2.2;set(N.Rlfs,'display',lo?'inline':'none');
    if(lo)N.Rlf.forEach(function(o){var d=o.d,i=d[0],s0=SNAP+.05+i*.15+(i>6?1.5:0),u=(t-s0)/(1.5+d[1]);if(u<0||u>1){set(o.e,'display','none');return}
      set(o.e,'display','inline');var z=.55+1.5*d[2];set(o.e,'opacity',n2(Math.min(1,u*8)*(1-ss(.8,1,u))));
      set(o.e,'transform','translate('+n1(980-1500*z*Math.pow(u,1.25)+60*Math.sin(u*9+i))+' '+n1(620+(i%3-1)*90*u*z+260*u*u*z+50*Math.sin(u*7+i*2))+') rotate('+n1(u*620*(i%2?1:-1)+i*50)+') scale('+n2(z*(.5+.5*Math.abs(Math.cos(u*8+i))))+' '+n2(z*.6)+')')});
    N.Rwisp.forEach(function(e,i){var c=WISP[i],d=t-c[0];if(d>DUR/2)d-=DUR;if(d<-DUR/2)d+=DUR;var u=d/c[1];if(Math.abs(u)>1){set(e,'display','none');return}
      set(e,'display','inline');set(e,'transform','translate('+n1(960-2100*u)+' '+c[2]+') scale('+c[3]+' '+n2(c[3]*.62)+')')});
    if(nt){N.Rtw.forEach(function(o){set(o.e,'opacity',n2(.55+.45*w(o.d[0]*3,t,o.d[1])))});
      [[10.75,1500,90,158,950],[11.7,420,40,28,760],[12.35,1780,250,152,900],[13.2,1250,60,164,700]].forEach(function(c,i){var u=(t-c[0])/.62,e=N.Rss[i];if(u<0||u>1){set(e,'display','none');return}
        set(e,'display','inline');set(e,'opacity',n2(Math.sin(Math.PI*u)));set(e,'transform','translate('+n1(c[1]+Math.cos(c[3]*D)*c[4]*u)+' '+n1(c[2]+Math.sin(c[3]*D)*c[4]*u)+') rotate('+(c[3]+180)+')')})}
    white(t);
    set(N.Rvig,'opacity',n3(ss(5,6.5,t)*(1-ss(14.2,15.4,t))*(1-.85*ss(9.25,9.6,t)*(1-ss(10.25,10.7,t)))))}
  function inv(m){var d=m[0]*m[3]-m[1]*m[2];return[m[3]/d,-m[1]/d,-m[2]/d,m[0]/d,(m[2]*m[5]-m[3]*m[4])/d,(m[1]*m[4]-m[0]*m[5])/d]}
  function eye(t){var H=pose(mod(t)).H,e=ap(H,[1350,339]);return{x:e[0],y:e[1],a:Math.atan2(H[1],H[0])/D}}
  return{init:init,update:update,eye:eye,travel:travel,flap:flap,surge:surge,isNight:isNight}
})();
