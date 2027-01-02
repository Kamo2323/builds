@group(0) @binding(0) var source:texture_2d<f32>;
@group(0) @binding(1) var linear:sampler;
@group(0) @binding(2) var soft:texture_2d<f32>;

@vertex fn vertex(@builtin(vertex_index) n:u32)->@builtin(position) vec4f {
  let v=array<vec2f,3>(vec2f(-1,-1),vec2f(-1,3),vec2f(3,-1));
  return vec4f(v[n],0.,1.);
}

@fragment fn diffusion(@builtin(position) pixel:vec4f)->@location(0) vec4f{
  let uv=pixel.xy/vec2f(480,270);
  var col=vec3f(0.);
  var luminance=0.;
  let scale=vec2f(1./1920.,1./1080.);
  for(var i=-2;i<=2;i++){
    for(var j=-2;j<=2;j++){
      let color=textureSampleLevel(source,linear,uv+vec2f(f32(i)*3.2,f32(j)*3.2)*scale,0.).rgb*1.6;
      let light=dot(color,vec3f(.25,.65,.1));
      luminance+=light;
      col+=color*smoothstep(.72,1.17,max(color.r,light)*.53+light*.47);
    }
  }
  return vec4f(col/25.,luminance/25.);
}
@fragment fn finish(@builtin(position) pixel:vec4f)->@location(0) vec4f {
  let uv=pixel.xy/vec2f(1920,1080);
  let ray=uv-.5;
  let stretch=vec2f(1./480.,1./270.);
  let direct=textureLoad(source,vec2i(pixel.xy),0).rgb*1.6;
  let local=textureSampleLevel(soft,linear,uv,0.);
  var scatter=local.rgb*.39;
  scatter+=textureSampleLevel(soft,linear,uv+stretch*vec2f(1.7,-.9),0.).rgb*.1525;
  scatter+=textureSampleLevel(soft,linear,uv-stretch*vec2f(1.7,-.9),0.).rgb*.1525;
  scatter+=textureSampleLevel(soft,linear,uv+stretch*vec2f(.9,1.7),0.).rgb*.1525;
  scatter+=textureSampleLevel(soft,linear,uv-stretch*vec2f(.9,1.7),0.).rgb*.1525;
  // A wider skirt around bright glints complements the tight diffusion.
  let spread=stretch*vec2f(6.6,4.7);
  let veil=.25*(textureSampleLevel(soft,linear,uv+spread,0.).rgb+
    textureSampleLevel(soft,linear,uv-spread,0.).rgb+
    textureSampleLevel(soft,linear,uv+vec2f(spread.x,-spread.y),0.).rgb+
    textureSampleLevel(soft,linear,uv-vec2f(spread.x,-spread.y),0.).rgb);
  let vignette=1.-.27*dot(ray,ray);
  let light=dot(direct,vec3f(.25,.65,.1));
  // Bounded local contrast preserves detail in the snow while keeping
  // a bright halo from forming along the edges of branches and whiskers.
  let detail=clamp(light-local.a,-.095,.095);
  let contrast=detail*(1.-smoothstep(.11,.37,abs(light-local.a)));
  var c=direct+contrast*.139;
  let flare=scatter*.152+veil*.075*vec3f(1.,.872,.654);
  c+=flare*max(vec3f(0.),vec3f(1.)-c);
  c=(c-.45)*1.095+.437;
  let luma=dot(c,vec3f(.24,.68,.08));
  let mid=smoothstep(.08,.38,luma)*(1.-smoothstep(.58,.93,luma));
  c=mix(vec3f(luma),c,1.026+.069*mid);
  c+=mix(vec3f(.001,.017,.041),vec3f(.035,.013,-.012),smoothstep(.23,.94,luma));
  c+=vec3f(.022,.022,.028)*exp(-max(0.,luma)*6.);
  c*=vignette;
  // Compress only the shoulder. Keep sunlit hair and the brightest grains
  // separated even when several highlights land on the same display pixel.
  let over=max(vec3f(0.),c-.819);
  c=c-over+over*inverseSqrt(vec3f(1.)+over*over*23.);
  let dither=fract(52.982*fract(dot(pixel.xy,vec2f(.06711,.005837))));
  c+=(dither-.5)*.0031;
  return vec4f(c,1.);
}
