// One set of world-space rays for each point in a grid that follows the
// animal. The same paths are used on every frame, including random seeks.
struct RayPair { first:vec4f, other:vec4f }
@group(1) @binding(3) var<uniform> directions:array<RayPair,32>;
@group(1) @binding(4) var transfer:texture_storage_3d<rgba16float,write>;
@group(0) @binding(11) var probes:texture_3d<f32>;

// Keep the long side of the volume aligned with the spine on the turn.
// The lower probes sit just above the skin of the snow, even in flight.
fn gridBasis()->mat3x3f{
  let dir=scene.shadow[0].zw;
  return mat3x3f(vec3f(dir.x,0.,dir.y),vec3f(0.,1.,0.),vec3f(-dir.y,0.,dir.x));
}
fn gridExtent()->vec3f{return vec3f(1080.,scene.camera.w,570.);}
const CELLS=vec3f(GRID);
const ATLAS=vec3f(CELLS.xy,CELLS.z*4.+1.);
const SLICE=vec3f(0.,0.,CELLS.z/ATLAS.z);
fn cell(p:vec3f)->vec3f{
  let uv=(p*gridBasis()-vec3f(0.,3.,0.))/gridExtent()+vec3f(.5,0.,.5);
  return clamp(uv,vec3f(0.),vec3f(1.));
}
fn irradiance(uv:vec3f,n:vec3f)->vec4f{
  let coord=(uv*(CELLS-1.)+.5)/ATLAS;
  let base=textureSampleLevel(probes,linear,coord,0.);
  let dx=textureSampleLevel(probes,linear,coord+SLICE,0.);
  let dy=textureSampleLevel(probes,linear,coord+2.*SLICE,0.);
  let dz=textureSampleLevel(probes,linear,coord+3.*SLICE,0.);
  return max(vec4f(0.),base+dx*n.x+dy*n.y+dz*n.z);
}
fn reflectedSnow(c:vec3f,p:vec3f)->vec3f{
  let uv=cell(p);
  let edge=max(abs(uv.x-.5),abs(uv.z-.5));
  let blend=1.-smoothstep(.35,.5,edge);
  let addr=vec3f(uv.xz*(CELLS.xz-1.)+.5,ATLAS.z-.5)/ATLAS;
  let delta=textureSampleLevel(probes,linear,addr,0.);
  return max(c*.56,c+blend*(vec3f(.59,.51,.387)*delta.rgb-.053*c*delta.a));
}
fn farLight(d:vec3f,sky:bool)->vec3f{
  let u=atan2(d.z,d.x)*.159154943+.5;
  let v=clamp(.25*d.y+.25,.00521,.49479)+select(0.,.5,sky);
  return textureSampleLevel(diffuse,linear,vec2f(u,v),0.).rgb*1.45;
}

// Distance and material. A negative index marks snow and zero is a miss.
// An embedded probe can see out of the nearest side of its own shell.
fn closest(o:vec3f,d:vec3f)->vec2f{
  let floorHit=-o.y/min(d.y,-.00001);
  var best=select(vec2f(1800.,0.),vec2f(floorHit,-1.),d.y<0. && floorHit<1800.);
  for(var i=1;i<=14;i++){
    let b=scene.shadow[i];
    let rel=b.xyz-o;
    let along=dot(d,rel);
    let span=along*along+b.w*b.w-dot(rel,rel);
    let t=max(.3,along-sqrt(max(0.,span)));
    best=select(best,vec2f(t,f32(i)),span>0. && along>0. && t<best.x);
  }
  return best;
}
fn groundLight(p:vec3f)->f32{
  let xy=scene.stage.xy+vec2f(p.x,scene.stage.w*p.z)*scene.stage.z;
  let q=field(xy);
  let u=clamp(snowUV(q),vec2f(.001),vec2f(.999));
  let c=textureSampleLevel(panorama,linear,u,0.);
  return mix(.52,smoothstep(.55,1.,c.r),c.a);
}
fn sunVisible(p:vec3f)->f32{
  let t=sunlight(p);
  if(max(abs(t.x),abs(t.y))>.996){return 1.;}
  let uv=vec2i((t.xy*vec2f(.5,-.5)+.5)*1024.);
  return smoothstep(-.003,.003,textureLoad(shadowMap,uv,0)-t.z+.002);
}
struct Hit {n:vec3f, reflectance:vec3f, sun:vec3f}
fn material(p:vec3f,id:i32)->Hit{
  var h:Hit;
  var direct=1.;
  if(id<0){
    h.n=vec3f(0.,1.,0.);
    h.reflectance=vec3f(.872,.922,.975);
    direct=groundLight(p);
  }else{
    let b=scene.shadow[id];
    h.n=normalize(p-b.xyz+vec3f(0.,.0001,0.));
    let bib=select(.16,.76,id==3 || id==4 || id==8 || id==9);
    h.reflectance=mix(vec3f(.485,.132,.047),vec3f(.749,.646,.563),smoothstep(.19,.93,-h.n.y)*bib);
    if(id==10){h.reflectance=vec3f(.72,.67,.61);}
    if(id>10){h.reflectance=vec3f(.106,.049,.028);}
  }
  h.sun=vec3f(2.14,1.46,.74)*max(0.,dot(h.n,SUN))*direct*sunVisible(p+h.n*3.);
  return h;
}

fn tracePath(o:vec3f,pair:RayPair)->vec4f{
  let d=pair.first.xyz;
  let first=closest(o,d);
  if(first.y==0.){return vec4f(farLight(d,true),0.);}
  let p=o+first.x*d;
  let surface=material(p,i32(first.y));
  // Adding a uniform sphere sample to the normal and normalizing samples
  // a cosine-weighted hemisphere. The Lambertian PDF cancels the cosine.
  let scatter=normalize(surface.n+pair.other.xyz);
  let start=p+surface.n*2.;
  let next=closest(start,scatter);
  var incoming:vec3f;
  if(next.y==0.){
    incoming=farLight(scatter,true);
  }else{
    let b=material(start+next.x*scatter,i32(next.y));
    incoming=b.reflectance*(b.sun+farLight(b.n,false));
  }
  let light=surface.reflectance*(surface.sun+incoming);
  let blocked=select(0.,1.-smoothstep(8.,225.,first.x),first.y>0.);
  return vec4f(light,blocked);
}

@compute @workgroup_size(4,4,2)
fn pathTrace(@builtin(global_invocation_id) index:vec3u){
  let local=vec3f(index)/(CELLS-1.)-vec3f(.5,0.,.5);
  let o=gridBasis()*(local*gridExtent())+vec3f(0.,3.,0.);
  var average=vec4f(0.);var x=vec4f(0.);var y=vec4f(0.);var z=vec4f(0.);
  var delta=vec4f(0.);
  for(var i=0u;i<32u;i++){
    let pair=directions[i];
    let l=tracePath(o,pair);
    average+=l;
    x+=l*pair.first.x;
    y+=l*pair.first.y;
    z+=l*pair.first.z;
    if(index.y==0u && pair.first.y>0.){
      // The ground already contains the light from the static scene.
      // Add only paths which are changed by the pose of the fox.
      delta+=(l-vec4f(farLight(pair.first.xyz,true),0.))*pair.first.y;
    }
  }
  if(index.y==0u){textureStore(transfer,vec3u(index.xz,4u*GRID.z),delta/8.);}
  // The cosine kernel's constant and first-order spherical harmonics.
  // Alpha integrates short-range occlusion over exactly the same paths.
  textureStore(transfer,index,average/32.);
  textureStore(transfer,index+vec3u(0,0,GRID.z),x/16.);
  textureStore(transfer,index+vec3u(0,0,GRID.z*2u),y/16.);
  textureStore(transfer,index+vec3u(0,0,GRID.z*3u),z/16.);
}
