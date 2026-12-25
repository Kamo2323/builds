import { T, mesh, shader } from './common.js'
export function river(parent, u) {
  const shared = `
 varying vec3 wp;
 varying vec2 slopes;
 varying float crest;
 uniform vec3 paddle;
 uniform float boatX;
 vec2 current(vec2 q){
    float flow=.42*min(d,gates.x)+.82*clamp(d-gates.x,0.,gates.y-gates.x)+.85*clamp(d-gates.y,0.,gates.z-gates.y)+.24*max(d-gates.z,0.);
    return vec2(q.x,q.y-flow);
 }
 float wake(vec2 q){
   float m=abs(q.x-boatX);
   float w=m-(q.y+2.49)*.373;
   return bell(w*9.)*smoothstep(-2.51,-1.,q.y);
 }
 float turbulence(vec2 p){
   float a=1.-smoothstep(11.,19.,d-p.y);
   float b=smoothstep(gates.z+.2,gates.w,d-p.y)*smoothstep(13.61,13.77,t);
   return .86*a+.81*b+.11*(1.-smoothstep(gates.x-3.,gates.x+1.,d-p.y));
 }
 float wave(vec2 q){
   vec2 r=current(q);
   float A=turbulence(q);
   float h=.24*sin(5.1*r.y+1.6*r.x+1.26*t+.8*sin(3.3*r.x))+.22*sin(-3.48*r.x+3.99*r.y-1.75*t)+.96*(fb(.17*r+vec2(t*.012,-.021*t))-.5);
   float B=length(q-paddle.xz);
   return h*(.032+.295*A)+.047*wake(q)+.038*sin(27.*B-18.*t)*exp(-2.8*B)*paddle.y;
 }
 `
  const vs =
    shared +
    `
 void main(){
    float z=1.5-105.*pow(uv.y,2.84);
    float x=(uv.x-.5)*(6.6+max(0.,-z)*4.3);
    vec2 q=vec2(x,z);
    float y=wave(q);
    crest=y;
    vec2 h=vec2(.026,0.);
    slopes=vec2(wave(q-h)-wave(q+h),wave(q-h.yx)-wave(q+h.yx))/.052;
    float over=max(d-z-gates.w,0.)*smoothstep(13.61,13.77,t);
    y-=.24*over*over;
    wp=vec3(x,y,z);
    gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
 }`
  const fs =
    shared +
    `
 uniform sampler2D mirror;uniform mat4 inverseCraft;
 void main(){
    vec3 hull=(inverseCraft*vec4(wp,1.)).xyz;
    float along=max(0.,-hull.z/2.43);
    if(along<1.&&abs(hull.x)<.45*(1.-pow(along,1.77))+.013)discard;
    vec2 p=wp.xz;
    float dst=length(wp-eye),run=d-p.y;
    float a=turbulence(p);
    vec2 r=current(p);
    vec3 norm=normalize(vec3(slopes.x,1.,slopes.y-.48*max(run-gates.w,0.)*smoothstep(13.61,13.77,t)));
    if(norm.y<0.)norm=-norm;
    float pad=length(p-paddle.xz);
    float pd=exp(-3.3*pad)*paddle.y;
    float wk=wake(p);
    vec2 q=r*vec2(.58,1.56);
    vec2 v=vec2(.025,-.054)*t;
    float calm=smoothstep(3.96,4.86,t)*(1.-smoothstep(9.1,9.61,t));
    float nw=fb(q*.28+v*.45);
    vec2 detail=vec2(fb(q*.48+v),fb(q*.74-v.yx))-.5;
    detail+=.54*(vec2(fb(q*1.52-v*2.),fb(q*1.82+v))-.5);
    detail+=.19*(vec2(n(q*3.1-v*3.),n(q*2.7+v.yx*2.))-.5);
    vec3 N=normalize(norm+vec3(detail.x,0.,detail.y)*(.245-.074*calm+.365*a+.51*wk+.62*pd));
    vec3 V=normalize(eye-wp);
    float ndv=sat(dot(N,V));
    float fres=.25+.7*pow(1.-ndv,2.1);
    vec2 st=gl_FragCoord.xy/res;
    vec2 offset=(N.xz+.48*detail*(.19+a))*(.21+.068*a)*vec2(.48,1.)*min(1.,8./dst);
    vec2 uv=clamp(st+offset+vec2(0.,-.10*crest/max(dst,.5)),.002,.998);
    vec3 reflection=texture2D(mirror,uv).rgb;
    float city=smoothstep(gates.y-2.,gates.y+1.,run)*smoothstep(8.99,9.33,t);
    float valley=smoothstep(gates.z-1.,gates.z+1.,run)*smoothstep(13.61,13.77,t);
    float sunX=mix(mix(.61,-.87,calm),.27,city)-1.04*valley;
    vec3 light=normalize(vec3(sunX,.26,-1.));
    float sun=sat(dot(reflect(-V,N),light));
    vec3 deep=mix(vec3(.015,.245,.247),vec3(.062,.35,.416),calm);
    deep=mix(deep,vec3(.025,.186,.206),city);
    deep+=vec3(.04,.19,.179)*(.57*nw+.37*a+crest*.92);
    float under=0.;
    for(int i=1;i<=2;i++)under+=bell((run-gates[i])*.53);
    deep*=1.-under*.67;
    vec3 color=mix(deep,reflection,sat(fres+.096+.145*calm+.092*city-.19*valley));
    color+=vec3(1.,.84,.6)*(.35*pow(sun,60.)+1.96*pow(sun,710.))*(1.-under);
    float ribbons=fb(vec2(r.x*.5,r.y*2.35-t*.091)+.061*detail);
    color+=vec3(.063,.082,.08)*(ribbons-.41)*smoothstep(.0,.28,ndv);
    float shadow=bell((p.x-boatX)*2.)*smoothstep(-2.9,-1.2,p.y);
    color*=1.-.55*shadow;
    float gx=-2.88-.34*(t-11.43);
    float gz=d-64.7728+1.33*(t-11.95);
    vec2 g=p-vec2(gx,gz);
    float contact=bell(g.x*.66)*bell((g.y+g.x*.44)*2.6);
    float trail=bell((abs(g.x)-.27+.24*g.y)*6.)*smoothstep(.3,-.24,g.y)*smoothstep(-5.,-.65,g.y);
    color*=1.-.46*contact;
    vec2 f=r*vec2(.56,.37)+detail*.102;
    float grain=fb(f+v*.73);
    float swash=fb(f*2.84-v)+.37*fb(f*9.13+v);
    float bubbles=smoothstep(.45,.84,swash);
    float foam=a*(.51+1.34*crest+1.02*(grain-.5))+.61*wk+.94*pd+.105*(1.-calm);
    foam+=.56*trail+.189*bell((abs(p.x-boatX)-.52-.38*(p.y+1.1))*12.);
    foam+=smoothstep(gates.w-1.7,gates.w+.3,run)*.63*smoothstep(13.61,13.77,t);
    float field=foam+.68*(swash-.64)+.09*(n(f*12.)-.5);
    float mask=smoothstep(.66,.93,field)+.21*smoothstep(.44,.8,field)*bubbles;
    vec3 froth=mix(vec3(.27,.58,.64),vec3(1.,1.,.995),.34*bubbles+.49*grain+.43*foam);
    color=mix(color,froth*(1.-.41*under),sat(mask));
    color+=.19*smoothstep(.84,1.,swash)*sat(foam)*bubbles;
    gl_FragColor=vec4(color,1.);
 }`
  const sea = mesh(parent, new T.PlaneGeometry(1, 1, 330, 440), shader(u, vs, fs))
  sea.frustumCulled = false
  return (s) => {
    sea.visible = s.t < 16.14
  }
}
