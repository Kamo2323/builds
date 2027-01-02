struct Scene {
  // screen X, snow line, scale and elevation
  stage:vec4f,
  // frame, shot, blink and snow coverage
  action:vec4f,
  camera:vec4f, // pan, tilt, zoom, height of the irradiance grid
  // segments of the shadow caster
  shadow:array<vec4f,30>,
  view:array<vec4f,4>,
}
@group(0) @binding(0) var<uniform> scene:Scene;
@group(0) @binding(1) var<storage, read> bones:array<mat4x4f>;
@group(0) @binding(2) var linear:sampler;
@group(0) @binding(3) var panorama:texture_2d<f32>;
@group(0) @binding(4) var diffuse:texture_2d<f32>;
@group(0) @binding(5) var distanceView:texture_2d<f32>;
@group(0) @binding(6) var stand:texture_2d<f32>;
@group(0) @binding(7) var understory:texture_2d<f32>;
@group(0) @binding(8) var birches:texture_2d<f32>;
@group(0) @binding(9) var impressions:texture_2d<f32>;
@group(0) @binding(10) var timber:texture_2d<f32>;
fn hash(p:vec2f)->f32{
  var z=fract(vec3f(p.xyx)*vec3f(.1031,.1030,.0973));
  z+=dot(z,z.yzx+33.33);
  return fract((z.x+z.y)*z.z);
}
fn noise(p:vec2f)->f32{
  let i=floor(p);let a=fract(p);let t=a*a*(3.-2.*a);
  return mix(mix(hash(i),hash(i+vec2f(1,0)),t.x),mix(hash(i+vec2f(0,1)),hash(i+vec2f(1,1)),t.x),t.y);
}
fn screen(p:vec2f)->vec2f{return p/vec2f(960,-540)+vec2f(-1,1);}
@vertex fn backVertex(@builtin(vertex_index) n:u32)->@builtin(position) vec4f{
  let v=array<vec2f,3>(vec2f(-1,-1),vec2f(-1,3),vec2f(3,-1));
  return vec4f(v[n],.99,1);
}
fn field(uv:vec2f)->vec2f{
  return (uv-vec2f(960,540)-scene.camera.xy)/scene.camera.z+vec2f(960,540);
}
// In the higher view both the visible surface and rays hitting that
// surface must follow the same shift of the ridge of snow.
fn bankOffset(y:f32)->f32{
  return select(0.,54.,scene.action.y>2.5)*smoothstep(340.,568.,y)*(1.-smoothstep(629.,1100.,y));
}
fn snowUV(q:vec2f)->vec2f{
  return (q+vec2f(320,60+bankOffset(q.y)))/vec2f(2560.,1200.);
}
@group(1) @binding(0) var shadowMap:texture_depth_2d;
@group(1) @binding(1) var shadowTest:sampler_comparison;
const SUN=vec3f(.780399,.265336,-.566);
// Reserve headroom up to 1.6 for direct sunlight in the 10-bit target.
fn expose(c:vec3f,a:f32)->vec4f{return vec4f(c*.625,a);}
fn sunlight(p:vec3f)->vec3f {
  let a=normalize(vec3f(-SUN.z,0.,SUN.x));
  let b=cross(a,SUN);
  let u=p-vec3f(0.,scene.shadow[0].x,0.);
  return vec3f(dot(u,a)/536.,dot(u,b)/682.,.5-dot(u,SUN)/2450.);
}
fn shadow(p:vec3f,r:f32)->f32 {
  let t=sunlight(p);
  if(max(abs(t.x),abs(t.y))>.992||t.z>1.||t.z<0.){return 0.;}
  let uv=t.xy*vec2f(.5,-.5)+.5;
  let refdepth=t.z-.00145;
  let e=vec2f(.00078,.00034)*r;
  let v=vec2f(-e.y,e.x);
  return 1.-.25*(textureSampleCompareLevel(shadowMap,shadowTest,uv+e,refdepth)+
    textureSampleCompareLevel(shadowMap,shadowTest,uv-e,refdepth)+
    textureSampleCompareLevel(shadowMap,shadowTest,uv+v,refdepth)+
    textureSampleCompareLevel(shadowMap,shadowTest,uv-v,refdepth));
}
fn projectView(uv:vec2f,cam:vec4f,dy:f32)->vec2f {
  let xy=(uv-vec2f(960,540)-cam.xy)/cam.z+vec2f(1280,600+dy);
  return xy/vec2f(2560.,800.);
}
fn over(near:vec4f,far:vec3f)->vec3f {
  return near.rgb+(1.-near.a)*far;
}
@fragment fn back(@builtin(position) pos:vec4f)->@location(0) vec4f{
  let q=field(pos.xy);
  let dy=bankOffset(q.y);
  let coord=snowUV(q);
  var snow=textureSampleLevel(panorama,linear,coord,0);
  // Soften the crest behind the plane of focus without blurring footprints.
  if(q.y>385. && q.y<668.){
    let h=vec2f(.89/2560.,1.23/1200.);
    let w=vec2f(h.x,-h.y);
    let rim=textureSampleLevel(panorama,linear,coord+h,0)+textureSampleLevel(panorama,linear,coord-h,0)
      +textureSampleLevel(panorama,linear,coord+w,0)+textureSampleLevel(panorama,linear,coord-w,0);
    snow=mix(snow,rim*.25,.83*(1.-smoothstep(588.,668.,q.y)));
  }
  var c=snow.rgb;
  if(snow.a<.99999){
    let distant=textureSampleLevel(distanceView,linear,projectView(pos.xy,scene.view[0],dy),0).rgb;
    let mid=textureSampleLevel(stand,linear,projectView(pos.xy,scene.view[1],dy),0);
    let low=textureSampleLevel(understory,linear,projectView(pos.xy,scene.view[2],dy),0);
    let near=textureSampleLevel(birches,linear,projectView(pos.xy,scene.view[3],dy),0);
    let clear=scene.action.y==1. || scene.action.y==3.;
    let treeCam=select(mix(scene.view[1],scene.view[2],.54),mix(scene.view[2],scene.view[3],.38),clear);
    let trees=textureSampleLevel(timber,linear,projectView(pos.xy,treeCam,dy),0.);
    var woods=over(mid,distant);
    if(clear){woods=over(trees,over(low,woods));}else{woods=over(low,over(trees,woods));}
    if(!clear){
      // Low shafts are visible in the mist between the two stands. The
      // foreground trunks and snow cut the rays off at their own depth.
      let local=(pos.xy-scene.view[1].xy-vec2f(960,540))/scene.view[1].z+vec2f(960,540);
      let intercept=local.y+.323*local.x;
      let fan=intercept+.000027*(local.x-1900.)*(intercept-597.);
      let canopy=noise(vec2f(fan*.012,41.))+.38*noise(vec2f(fan*.038,77.))
        +.14*noise(vec2f(fan*.094,1.));
      let beam=smoothstep(.49,1.22,canopy);
      let depth=.11+.89*smoothstep(-250.,1820.,local.x);
      let haze=smoothstep(83.,535.,local.y)*(.74+.26*noise(local*vec2f(.0039,.013)));
      let cool=mix(woods*vec3f(.758,.864,.938),vec3f(.511,.683,.858),haze*.19);
      let scatter=vec3f(1.,.787,.485)*depth*(.029+.231*beam);
      woods=cool+scatter*(1.-woods*.42);
    }else{
      // The clear sky and the conifers pick up different amounts of the
      // warm scattering near the valley floor.
      let height=projectView(pos.xy,scene.view[0],dy).y;
      let floorMist=exp(-pow(abs((height-.59)*11.8),2.));
      let warmth=vec3f(1.,.834,.608)*smoothstep(.15,1.08,q.x/1920.);
      woods+=warmth*floorMist*(1.-mid.a)*.072;
    }
    c=over(snow,over(near,woods));
  }
  let edge=(q-vec2f(2110,153))/vec2f(458,425);
  let halo=exp(-dot(edge,edge));
  c=mix(c,vec3f(1.,.82,.5),.29*halo)+vec3f(.236,.15,.089)*halo;
  let film=(hash(floor(q))-.5)*.014;
  if(pos.y>scene.stage.y-130.&&pos.y>555.){
    var a=0.;var contact=0.;
    let st=vec2f(1.,2.83);
    let uv=pos.xy*st;
    let rough=(noise(q*.016)-.5)*12.+(noise(q*.055)-.5)*2.;
    let X=(pos.xy+vec2f(0.,rough)-scene.stage.xy)/scene.stage.z;
    let ground=vec3f(X.x,0.,X.y/scene.stage.w);
    // The sun covers an increasingly large patch of snow as the occluder
    // rises. Rotate two rings of taps around the projected umbra.
    let softness=clamp(.027*abs(X.x)+1.6,2.,23.);
    let zRadius=(.36+.098*softness)/scene.stage.w;
    let offset=vec3f(.4*softness,0.,zRadius);
    a=shadow(ground,softness*.47)*.44;
    a+=.28*(shadow(ground-offset,softness)+shadow(ground+offset,softness));
    a*=smoothstep(-2.,23.,ground.z+34.)*.21+.79;
    for(var i=16;i<30;i++){
      let m=scene.shadow[i];
      let d=(uv-m.xy)/m.z;
      contact=max(contact,max(0.,1.-dot(d,d))*m.w);
    }
    let strength=.47+.41*smoothstep(.48,.88,c.r);
    c=mix(c,min(c*vec3f(.65,.756,.94),vec3f(.47,.59,.79)),a*strength);
    c*=vec3f(1)-contact*vec3f(.36,.29,.145);
    if(abs(ground.x)<601. && abs(ground.z)<601.){
      c=reflectedSnow(c,ground);
    }
    if(scene.shadow[0].y>0. && abs(ground.z)<740.){
      let optical=powderShade(pos.xy,ground.z);
      c*=vec3f(1.)-vec3f(.192,.135,.064)*(1.-exp(-optical*.72))*(1.-a*.57);
    }
  }
  return expose(c+film,1.);
}

struct Vertex {
  @location(0) P:vec4f,
  @location(1) N:vec4f,
  @location(2) tint:vec4f,
  @location(3) groom:vec4f
}
@vertex fn sunView(v:Vertex)->@builtin(position) vec4f {
  let k=u32(v.P.w);
  let a=bones[k];let b=bones[k+1u];let w=fract(v.P.w);
  let p=v.P.xyz+v.N.xyz*select(0.,4.,v.N.w<.5);
  let q=vec4f(1.,p);
  return vec4f(sunlight(mix((a*q).xyz,(b*q).xyz,w)),1.);
}
struct Surface {
  @builtin(position) pos:vec4f,
  @location(0) color:vec3f,
  @location(1) wp:vec3f,
}
fn actor(v:Vertex,j:u32,hair:bool)->Surface{
  var o:Surface;
  let k=u32(v.P.w);
  let a=bones[k];
  let b=bones[k+1u];
  let w=fract(v.P.w);
  var p=v.P.xyz;
  if(v.N.w>=2.){
    p.y=mix(p.y,13.,scene.action.z*.95);
    p.x-=scene.action.z*1.6;
  }
  let B=mat3x3f(mix(a[1].xyz,b[1].xyz,w),mix(a[2].xyz,b[2].xyz,w),mix(a[3].xyz,b[3].xyz,w));
  let origin=mix(a[0].xyz,b[0].xyz,w);
  let N=normalize(B*v.N.xyz);
  var pos=origin+B*p;
  let s=scene.stage.z;
  let root=pos;
  let V=normalize(vec3f(0.,scene.stage.w,1.));
  var width=vec2f(0.);
  var gain=1.;
  var f=0.;
  var delta=B*v.groom.xyz;
  if(hair){
    let motion=mix(vec3f(a[0].w,a[1].w,a[2].w),vec3f(b[0].w,b[1].w,b[2].w),w);
    let extent=length(delta);
    let start=floor(-v.N.w);
    pos+=motion*start;
    delta+=motion*extent;
    // Entirely buried or on the reverse side of a convex patch.
    if(max(pos.y,pos.y+delta.y)< -6.-scene.shadow[15].w || dot(N,V)< -.79){
      o.pos=vec4f(0.,0.,2.,1.);
      return o;
    }
    let axis=vec2f(delta.x,-delta.y+delta.z*scene.stage.w);
    let d=normalize(axis+vec2f(.001));
    let r=max(.49,s*v.tint.a*.56);
    if(j==2u){
      pos+=delta;
      gain=select(select(1.106,1.24,v.groom.w>1.),.902,v.groom.w>2.);
      if(v.groom.w>=3.){gain=1.053;}
      f=1.;
    }else{
      width=r*vec2f(d.y,-d.x)*select(1.,-1.,j==0u);
      gain=select(.777,.951,start>0.);
    }
  }
  let xy=scene.stage.xy+s*vec2f(pos.x,-pos.y+pos.z*scene.stage.w)+width;
  o.pos=vec4f(screen(xy),.5-(pos.z+pos.y*scene.stage.w)*.00057,1);
  let light=SUN;
  let nl=dot(N,light);
  let side=clamp(dot(N,V),0.,1.);
  let bounce=irradiance(cell(root+N*12.),N);
  let indirect=vec3f(.304,.215,.169)+sqrt(bounce.rgb)*vec3f(.994,1.005,1.08);
  let direct=smoothstep(-.22,.91,nl);
  let occluded=bounce.a;
  let trans=pow(1.-side,3.)*smoothstep(-.58,.65,nl);
  let fresnel=pow(1.-side,4.);
  var raw=v.tint.rgb;
  var c=raw*(indirect+direct*vec3f(.62,.42,.18));
  let skylight=smoothstep(-.77,.94,N.y);
  c*=mix(vec3f(.777,.83,.98),vec3f(1.16,1.165,1.135),skylight);
  let edge=vec3f(1.,.64,.26);
  c+=trans*(edge*vec3f(.33,.31,.25)+raw*.32)+fresnel*vec3f(.046,.051,.07);
  if(hair){
    let tangent=normalize(delta);
    let grazing=dot(tangent,normalize(light+V));
    let sheen=exp(-19.*(grazing+.12)*(grazing+.12));
    let glint=exp(-63.*(grazing-.108)*(grazing-.108));
    let fibers=fract(v.groom.w);
    c+=vec3f(.115,.111,.125)*glint*(.26+fibers)*(.21+.79*direct);
    c+=vec3f(.128,.104,.074)*pow(max(0.,-nl),2.)*fresnel*(.53+.47*abs(tangent.y));
    let guard=select(.43,1.,v.groom.w>=1. || floor(-v.N.w)>0.);
    let forward=pow(max(0.,1.-abs(dot(tangent,light))),3.);
    let copper=vec3f(1.,.49,.175);
    c+=edge*sheen*(.025+direct*.126);
    c+=edge*f*(trans*.44+direct*.07);
    c+=copper*forward*trans*(.16+.5*guard)*(.26+.74*f);
    c+=vec3f(.118,.151,.22)*f*glint*(1.-direct)*guard;
    c+=vec3f(.117,.044,.011)*(.48+.52*f)*max(0.,raw.r-raw.g);
    c+=vec3f(.051,.076,.116)*(.38+.62*f)*max(0.,-N.y)*(.74+.26*side);
    c+=vec3f(.143,.065,.028)*smoothstep(.47,1.,N.y)*(.16+.84*f)*(1.-side*.51);
  }
  if(v.N.w==1.){
    c+=vec3f(.18,.19,.24)*pow(max(0.,dot(N,normalize(vec3f(.19,.62,1.)))),15.);
    c+=vec3f(.43,.32,.21)*pow(max(0.,dot(N,normalize(SUN+V))),46.);
  }
  if(v.N.w>=2.){c=raw*select(.98,1.2,v.N.w>=3.);}
  let occlusion=max(.64,1.-occluded*.37);
  o.color=c*gain*select(occlusion,1.,v.N.w>=2.);
  o.wp=pos;
  // Coverage is fixed in the groom's rest coordinates, so the dust follows
  // bending guard hairs. Direct light catches only the exposed tips.
  if(hair && v.N.w<0. && scene.action.w>0.){
    let frost=smoothstep(.035,.715,fract(-v.N.w))*(.76+.24*fract(v.groom.w));
    let ice=mix(vec3f(.58,.68,.783)*indirect,vec3f(1.06,1.02,.985),clamp(.24+.54*N.y+.38*direct,0.,1.));
    let melt=smoothstep(0.,1.,scene.action.w);
    o.color=mix(o.color,ice*occlusion,melt*frost*(.42+.57*f));
  }
  return o;
}
@vertex fn coatVertex(v:Vertex,@builtin(vertex_index) j:u32)->Surface{return actor(v,j,true);}
@vertex fn skinVertex(v:Vertex)->Surface{return actor(v,0u,false);}
@fragment fn finish(v:Surface)->@location(0) vec4f{
  // Only fragments at the snow line need the fine-grained surface test.
  var border=20.;
  if(v.wp.y<21.){
    let q=field(v.pos.xy);
    let rise=noise(q*.052)*13.+noise(q*.21)*5.+hash(floor(q))*2.;
    border=v.wp.y-rise+5.;
    let pit=scene.shadow[15];
    if(pit.w>0.){
      let z=v.wp.z*scene.stage.z+(scene.stage.y-pit.y)/scene.stage.w;
      let gap=length(vec2f(v.pos.x-pit.x,z*.51));
      border+=pit.w*(1.-smoothstep(68.,139.,gap));
    }
    if(border<0.){discard;}
  }
  var c=v.color;
  let under=shadow(v.wp+SUN*9.,2.8);
  c*=vec3f(1.)-under*vec3f(.31,.224,.134);
  c*=.77+.23*smoothstep(-3.,51.,v.wp.y);
  c=mix(vec3f(.51,.647,.853),c,smoothstep(.0,5.,border));
  return expose(c,1.);
}

struct Flake {
  @builtin(position) pos:vec4f,
  @location(0) uv:vec2f,
  @location(1) settings:vec4f,
  @location(2) attrs:vec4f,
}
@vertex fn sprayVertex(v:Vertex,@builtin(vertex_index) n:u32)->Flake {
  let corners=array<vec2f,6>(vec2f(-1,-1),vec2f(-1,1),vec2f(1,1),vec2f(1,1),vec2f(1,-1),vec2f(-1,-1));
  let q=corners[n];
  let b=cos(v.N.z);let a=sin(v.N.z);
  let u=q*v.N.xy;
  let xy=v.P.xy+vec2f(u.x*b-u.y*a,u.y*b+u.x*a);
  var o:Flake;
  o.pos=vec4f(screen(xy),clamp(.5-v.P.z*.00057,.01,.98),1.);
  o.uv=q;
  o.settings=vec4f(v.P.w,v.N.w,v.tint.x,v.tint.y);
  o.attrs=vec4f(v.tint.z,v.N.xyz);
  return o;
}
@fragment fn flake(v:Flake)->@location(0) vec4f{
  let u=v.uv;
  let r=length(u);
  if(r>1.){discard;}
  let kind=i32(round(v.settings.x));
  let salt=v.settings.z;
  let t=v.settings.w;
  var alpha=v.settings.y;
  let base=noise(u*4.+salt);
  let fine=noise(u*11.+salt);
  let d=r+.21*(base-.5)+.11*(fine-.5);
  var c=vec3f(.97,.977,1.);
  let pearl=vec3f(1.,.992,.98);
  if(kind==7 || kind==0){
    // Thin clusters break into flecks at the edges, with a warmer highlight
    // on the side facing the low sun as the cluster tumbles.
    let a=v.attrs.w;
    let sun=vec2f(cos(a)-sin(a),-cos(a)-sin(a));
    let facet=dot(u,sun)*.24+(base-.5)*.86+.44*(fine-.5);
    let sky=clamp(.78+facet,0.,1.);
    c=mix(vec3f(.54,.691,.874),vec3f(1.11,1.04,.937),sky);
    let edge=d+.37*(noise(u*2.+salt*3.)-.5)+.22*(fine-.5);
    alpha*=1.-smoothstep(.31,.99,edge);
    if(scene.shadow[0].y>0.){
      let z=(.5-v.pos.z)/(.00057*145.);
      let ahead=clamp(vec4f(-1.,0.,1.,2.)-z,vec4f(0.),vec4f(1.));
      let amount=dot(ahead,column(v.pos.xy));
      alpha*=exp(-amount*.72);
    }
    if(kind==7){
      c*=.93+.09*smoothstep(0.,6.,t);
      c+=.12*smoothstep(.48,.72,facet);
      alpha*=.83+.17*base;
    }
  }else if(kind==2){
    let roll=vec2f(t*-.021,t*.012);
    let nebula=noise(u*2.7+salt+roll)*.57+noise(u*6.+salt-roll)*.28+fine*.15;
    alpha*=smoothstep(.11,.76,nebula)*(1.-smoothstep(.21,.98,d));
    let warm=smoothstep(.25,.68,nebula+.11*u.x);
    c=mix(vec3f(.64,.766,.901),vec3f(1.,.978,.918),warm);
  }else if(kind==9){
    let uv=snowUV(field(v.pos.xy));
    let sheet=textureSampleLevel(panorama,linear,uv,0.).rgb;
    let flare=pow(max(0.,1.-abs(u.x*u.y)*21.),3.);
    alpha*=(1.-smoothstep(.0,.99,r))*(.21+.48*flare+.77*exp(-r*r*19.));
    alpha*=smoothstep(.4,.8,sheet.r);
    c=vec3f(1.,.99,.951);
  }else if(kind==3||kind==4||kind==5||kind==8||kind==10||kind==12){
    let st=field(v.pos.xy);
    let sheet=textureSampleLevel(panorama,linear,snowUV(st),0.).rgb;
    let ground=vec3f((v.pos.x-scene.stage.x)/scene.stage.z,0.,(v.pos.y-scene.stage.y)/(scene.stage.w*scene.stage.z));
    let shade=shadow(ground,3.);
    let ambient=reflectedSnow(mix(sheet,min(sheet*vec3f(.7,.82,.955),vec3f(.57,.68,.85)),shade),ground);
    let crystal=hash(floor(st));
    let contour=.136*(base-.5)+.087*(fine-.5)+.048*(crystal-.5);
    let light=smoothstep(.48,.97,ambient.x);
    if(kind==12){
      let uv=vec2f(1308.,864.)+v.uv*vec2f(227.,95.);
      let stamp=textureSampleLevel(impressions,linear,uv/vec2f(textureDimensions(impressions)),0.);
      let z=(stamp.b/max(.01,stamp.a)-.5)*540.;
      let height=(scene.stage.y-v.pos.y)/scene.stage.z+z*scene.stage.w;
      let occlusion=shadow(vec3f(ground.x,height,z),3.);
      let lightBed=reflectedSnow(mix(sheet,min(sheet*vec3f(.7,.82,.955),vec3f(.57,.68,.85)),occlusion),vec3f(ground.x,height,z));
      c=mix(ambient,relight(stamp,lightBed,crystal),.79);
      alpha*=stamp.a*select(1.,smoothstep(8.,33.,z),t>.5);
    }else if(kind==3){
      let n=u32(salt*7.)%24u;
      let tile=vec2f(1080.+f32(n%3u)*152.,f32(n/3u)*96.);
      let uv=tile+vec2f(76.,48.)+u*vec2f(75.,47.);
      let stamp=textureSampleLevel(impressions,linear,uv/vec2f(textureDimensions(impressions)),0.);
      c=relight(stamp,ambient,crystal);
      alpha*=stamp.a*(1.-smoothstep(.78,.998,r));
    }else if(kind==10){
      // Fractured crust sheds plates with separate top and side faces.
      let q=u+vec2f(contour,.11*base+.15*contour);
      let cut=max(max(abs(q.x+.26*q.y),abs(q.y-.14*q.x)),.72*abs(q.x+.75*q.y));
      let bevel=q.y-.33*q.x+.17*noise(q*5.+salt)+.11;
      let top=1.-smoothstep(-.17,.08,bevel);
      let face=ambient*vec3f(.625,.749,.908)+.053*q.x;
      let ice=mix(ambient*1.09,pearl,.29+.41*light);
      c=mix(face,ice,top)+.081*(fine-.5)+.09*(crystal-.5);
      c+=.091*(1.-smoothstep(.0,.11,abs(bevel)));
      alpha*=1.-smoothstep(.474,.86,cut);
    }else if(kind==8){
      c=ambient*vec3f(.71,.783,.91)+.17*max(0.,u.x-u.y);
      alpha*=(1.-smoothstep(.36,1.,d))*.82;
    }else{
      let h=sqrt(max(0.,1.-d*d));
      let sun=clamp(.15+.49*h+.54*(u.x-u.y)+.41*(base-.5),0.,1.);
      let glint=mix(ambient*vec3f(1.09,1.093,1.07),pearl,.16+.49*light);
      c=mix(ambient*vec3f(.62,.752,.89),glint,sun)+.069*(fine-.5)+.063*(crystal-.5);
      alpha*=1.-smoothstep(.64,.99,d);
      if(kind==5){
        // Project a heaped, overhanging edge at the shin. The top fractures
        // into lit powder and the lower slope settles into the existing drift.
        let heap=noise(vec2f(3.1*u.x,salt+8.));
        let grains=noise(st*vec2f(.36,.44))-.5;
        let rim=u.y+.11+.28*heap+.23*base+.14*fine-.25*u.x*u.x+.09*grains+.05*(crystal-.5);
        let edge=1.-smoothstep(.0,.19,rim);
        let occlusion=1.-smoothstep(.25,.92,r);
        let wall=smoothstep(.04,.44,rim)*(1.-smoothstep(.51,1.14,rim));
        let sunFace=clamp(.27+.6*u.x+.48*base+.23*fine+.23*heap-.39*wall,0.,1.);
        c=mix(ambient*vec3f(.46,.594,.79),glint,sunFace);
        c*=1.-occlusion*.19;
        c+=edge*.131+.097*(fine-.5)+.084*(crystal-.5)+grains*.12;
        alpha*=smoothstep(-.092,.047,rim)*(1.-smoothstep(.38,1.08,rim)*.96);
      }
    }
  }else{
    alpha*=(1.-smoothstep(.04,1.,r));
    c=vec3f(1.,.98,.85);
  }
  return expose(c,alpha);
}
