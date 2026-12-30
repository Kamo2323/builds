import {shader as material} from './core.js'
// The night panorama has a baked-in bright halo, below the directional light.
// Work in spherical coordinates so the same values reach the mirror and lens.
export function shader(code,options){
 const extra=`
 vec3 atmosphere(vec3 d,float lod){
  vec3 c=sky(d,lod);
  if(night<.001)return c;
  const float elevation=.303;
  vec3 axis=vec3(sin(-.42)*cos(elevation),sin(elevation),-cos(-.42)*cos(elevation));
  float r=distance(d,axis);
  float mask=night*(1.-smoothstep(.078,.39,r));
  vec3 background=vec3(.012,.029,.087)+vec3(.017,.027,.059)*exp(-r*r*39.);
  vec3 glow=vec3(.032,.050,.085)*exp(-r*r*308.);
  return mix(c,background+glow+.064*c,mask);
 }
 #define sky atmosphere
 `
 return material(code,{...options,extra})
}
