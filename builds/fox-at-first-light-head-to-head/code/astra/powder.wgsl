
// Integrate optical depth in four slabs, from the far side of the fox to
// the camera. Each kernel spreads its mass through two neighboring slabs.
// All overlapping puffs contribute to one density field before we light it.
@group(1) @binding(2) var suspended:texture_2d<f32>;

// Evaluate the measured sky and sun exposure relative to the undisturbed
// drift at this location, including the moving shadow of the animal.
fn relight(sample:vec4f,ambient:vec3f,crystal:f32)->vec3f{
  let sky=sample.r/max(.01,sample.a);
  let beam=sample.g/max(.01,sample.a);
  let light=smoothstep(.44,.96,ambient.r);
  let deltaSky=(sky-.68)*vec3f(.89,.8,.58);
  let deltaSun=(beam-.42)*vec3f(.43,.335,.16)*(.59+.63*light);
  let through=smoothstep(.64,.83,sky)*smoothstep(.45,.97,beam);
  let surface=ambient+deltaSky+deltaSun+through*vec3f(.12,.122,.11);
  return max(vec3f(.21,.32,.50),surface)+.067*(crystal-.5);
}
struct ImpactSample {
  @location(0) color:vec4f,
  @builtin(frag_depth) depth:f32,
}
@fragment fn impact(v:Flake)->ImpactSample{
  let close=scene.action.y>1.5;
  let elapsed=clamp((scene.action.x-288.)/24.,0.,1.);
  let stage=select(0.,1.+8.*elapsed*(2.-elapsed),close);
  let origin=vec2f(540.,192.+384.*floor(stage));
  let coord=origin+v.uv*vec2f(539.,191.);
  let size=vec2f(textureDimensions(impressions));
  var stamp=textureSampleLevel(impressions,linear,coord/size,0.);
  if(fract(stage)>.001){
    let next=textureSampleLevel(impressions,linear,(coord+vec2f(0.,384.))/size,0.);
    stamp=mix(stamp,next,fract(stage));
  }
  if(stamp.a<.004){discard;}
  let p=v.pos.xy;
  let q=field(p);
  let sheet=textureSampleLevel(panorama,linear,snowUV(q),0.).rgb;
  let pit=scene.shadow[15];
  let z=((stamp.b/stamp.a-.5)*540.*pit.z*select(.32,.245,close)+pit.y-scene.stage.y)/(scene.stage.w*scene.stage.z);
  let h=(scene.stage.y-p.y)/scene.stage.z+z*scene.stage.w;
  let ground=vec3f((p.x-scene.stage.x)/scene.stage.z,h,z);
  let shade=shadow(ground,3.);
  var ambient=mix(sheet,min(sheet*vec3f(.7,.82,.955),vec3f(.57,.68,.85)),shade);
  ambient=reflectedSnow(ambient,ground);
  if(scene.shadow[0].y>0.){
    ambient*=vec3f(1.)-vec3f(.16,.103,.057)*(1.-exp(-powderShade(p,z)*.72));
  }
  let c=relight(stamp,ambient,hash(floor(q)));
  return ImpactSample(expose(c,stamp.a*v.settings.y),clamp(.5-(z+h*scene.stage.w)*.00057,.01,.98));
}

@fragment fn deposit(v:Flake)->@location(0) vec4f{
  let u=v.uv;
  let rr=dot(u,u);
  if(rr>1.){discard;}
  let seed=v.settings.z;
  let age=v.settings.w;
  let z=(.5-v.pos.z)/.00057;
  let slice=clamp(1.5+z/145.,0.,3.);
  let weights=max(vec4f(0.),vec4f(1.)-abs(slice-vec4f(0.,1.,2.,3.)));
  // Curl and stretch the kernel in its moving frame. Small eddies peel
  // off the leading edge, while the mass at the center remains continuous.
  let sweep=vec2f(-.036,.022)*age;
  let a=noise(u*2.35+sweep+seed)-.5;
  let b=noise(u*5.7-sweep.yx+seed*3.1)-.5;
  let c=noise(u*12.+sweep+seed*4.85)-.5;
  let core=clamp(1.-rr+a*.74+b*.49+c*.26,0.,1.24);
  let edge=1.-smoothstep(.59,.995,rr);
  return weights*(core*core*edge*v.settings.y);
}

struct Air {
  @builtin(position) pos:vec4f,
  @location(0) @interpolate(flat) slice:u32,
}
@vertex fn airVertex(@builtin(vertex_index) n:u32,@builtin(instance_index) layer:u32)->Air {
  let v=array<vec2f,3>(vec2f(-1,-1),vec2f(-1,3),vec2f(3,-1));
  let z=(f32(layer)-1.5)*145.;
  return Air(vec4f(v[n],.5-.00057*z,1.),layer);
}
fn column(px:vec2f)->vec4f{
  let uv=clamp(px/vec2f(1920.,1080.),vec2f(.001),vec2f(.999));
  return textureSampleLevel(suspended,linear,uv,0.);
}
// Trace the shadow of the airborne plume back to the snowfield. At each
// step, integrate only those slices that the ray actually crosses.
fn powderShade(p:vec2f,z:f32)->f32{
  let ray=scene.stage.z*vec2f(SUN.x,-SUN.y+scene.stage.w*SUN.z);
  let dz=SUN.z+scene.stage.w*SUN.y;
  var mass=0.;
  for(var i=0;i<5;i++){
    let d=21.+f32(i)*(36.+f32(i)*12.);
    let q=p+ray*d;
    let offset=(z+dz*d)/145.;
    if(q.x>1920. || offset< -2.69){break;}
    let w=max(vec4f(0.),vec4f(1.)-.8*abs(offset-vec4f(-1.5,-.5,.5,1.5)));
    mass+=dot(column(q),w)*(.28+.044*f32(i));
  }
  return mass;
}
fn sunlightPath(value:vec4f,slice:u32)->f32{
  let index=vec4f(0.,1.,2.,3.);
  let f=f32(slice);
  let crossSection=max(vec4f(0.),vec4f(1.)-abs(index-f+.54)*.64);
  return dot(value,crossSection);
}
@fragment fn scatterSnow(v:Air)->@location(0) vec4f{
  let p=v.pos.xy;
  let k=v.slice;
  let scale=clamp(scene.stage.z,.37,1.);
  let center=column(p);
  let mass=center[k];
  if(mass<.002){discard;}
  let ray=vec2f(.92,-.39)*scale;
  // Extinction toward the low sun. The shaded heart takes blue skylight,
  // the light passing through the outer powder still carries the sunrise.
  let a=column(p+ray*9.);
  let b=column(p+ray*28.);
  let c=column(p+ray*63.);
  let d=column(p+ray*119.);
  let depth=.32*a[k]+.31*b[k]+.20*sunlightPath(c,k)+.17*sunlightPath(d,k);
  // The same mesh that casts onto the field cuts the light through the
  // plume. Recover the local height and depth for this view slice.
  let uv=(p-scene.stage.xy)/scene.stage.z;
  let z=(f32(k)-1.5)*145.;
  let h=(z*scene.stage.w-uv.y)/(1.+scene.stage.w*scene.stage.w);
  let world=vec3f(uv.x,h,z-h*scene.stage.w);
  let umbra=shadow(world,7.);
  let direct=exp(-depth*.58)*(.925+.075*smoothstep(-20.,110.,h))*(1.-.38*umbra);
  let rim=clamp((mass-a[k])*.81+(mass-b[k])*.19,0.,1.);
  let dust=hash(floor(p)+vec2f(9.3*f32(k),53.));
  let detail=noise(p*.28+vec2f(scene.action.x*.26,-scene.action.x*.115));
  let crystal=(dust-.5)*.51+(detail-.5)*.48;
  let high=smoothstep(.03,.46,mass);
  let density=mass*(1.+crystal*(1.52-.82*high));
  let light=irradiance(cell(world),vec3f(0.));
  let blue=vec3f(.242,.332,.437)+sqrt(light.rgb)*vec3f(.497,.53,.591);
  let glow=vec3f(1.074,1.019,.957);
  var color=mix(blue,glow,direct)*(1.-.153*light.a);
  color+=vec3f(.19,.178,.161)*rim*(1.-.52*umbra)+.117*crystal;
  let alpha=1.-exp(-density);
  return expose(color,alpha);
}
