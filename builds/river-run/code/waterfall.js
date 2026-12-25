import { T, shader, mesh } from './common.js'
// The time of flight is the second coordinate of the sheet. The river breaks
// into ribbons at the lip. Each side has a different horizontal velocity.
export function cascade(parent, u, tex) {
  const vs = `
  varying vec2 st;
  varying vec3 loc;
  void main(){
    float f=1.-uv.y;
    float speed=.92+.13*sin(uv.x*9.);
    float age=f*2.41;
    float w=uv.x*7.9;
    float depth=d-gates.w;
    float fallTime=max(0.,t-15.72);
    float vel=10.4*speed;
    vec2 motion=vec2(w*.33,(age-t)*.48);
    float turbulence=fb(motion)-.5;
    float x=SIDE*(1.18+w+1.12*age+.24*sin(4.*age+4.*uv.x)+turbulence*.88);
    float z=depth-age*vel+.35+age*turbulence*1.48;
    float y=-4.905*age*age+4.905*fallTime*fallTime-.047+.32*turbulence;
    st=vec2(uv.x,f);
    loc=vec3(x,y,z);
    gl_Position=projectionMatrix*viewMatrix*vec4(loc,1.);
  }`
  const fs = `
  uniform sampler2D cascade;
  varying vec2 st;
  varying vec3 loc;
  void main(){
    vec2 coord=vec2(st.x,st.y-.413*t);
    float a=fb(coord*vec2(2.42,1.38));
    float b=fb(coord*vec2(12.,2.2));
    float grain=fb(coord*vec2(32.,6.1)+.033*b);
    vec2 p=vec2(st.x+.035*(a-.5),.957-.81*st.y);
    vec4 spray=texture2D(cascade,p);
    float edging=smoothstep(.014,.33,st.x+.23*(a-.54));
    float alpha=max(spray.a*edging,.67*edging)*smoothstep(.0,.11,st.y)*(1.-smoothstep(.49,1.,st.y));
    alpha*=smoothstep(15.15,15.61,t);
    vec3 tint=mix(vec3(.30,.59,.63),vec3(.98,.96,.89),smoothstep(.21,.76,b*.4+a*.6));
    vec3 col=mix(tint,spray.rgb,.62*spray.a);
    col+=.37*(grain-.38)+.17*bell((grain-.68)*13.);
    alpha*=smoothstep(.02,.19,st.x+.13*grain-.045);
    alpha*=1.-smoothstep(.56,1.,st.x);
    gl_FragColor=vec4(col,alpha*(.53+.47*b));
  }`
  const falls = [-1, 1].map((s) => {
    const f = mesh(
      parent,
      new T.PlaneGeometry(1, 1, 115, 192),
      shader(u, vs, fs, {
        defines: { SIDE: s + '.0' },
        transparent: true,
        depthWrite: false,
        forceSinglePass: true,
      }),
    )
    f.frustumCulled = false
    f.renderOrder = 1
    return f
  })
  return (s) => {
    for (let f of falls) f.visible = s.t > 15.15 && s.t < 17.78
  }
}
