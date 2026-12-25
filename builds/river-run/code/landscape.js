import { T, V, shader, screenVS, mesh } from './common.js'
export function backdrop(world, u) {
  const mat = shader(
    u,
    screenVS,
    `
 varying vec2 vUv;
 uniform sampler2D jungle,spring,canal,valley;
 uniform mat3 orient;
 uniform float vf;
 vec3 ray;
 vec3 dir;
 // Intersect a viewing ray with the banks and reproject it into the source camera.
 vec2 projection(vec2 center,float zoom,float travel,float width,float height){
   vec2 r=ray.xy;
   float range=max(abs(r.x)/width,max(0.,r.y)/height);
   if(height>100.)range=abs(r.x)/width;
   float travelRatio=1./(1.+max(travel,-2.)*range);
   vec2 p=(r+vec2(eye.x,eye.y-.87)*range)*travelRatio;
   vec2 uv=center+p*vec2(zoom,zoom*1.7778);
   vec2 q=uv-.5;
   vec2 edge=max(abs(q)-vec2(.376,.393),0.);
   q-=sign(q)*edge*edge/(edge+vec2(.136,.117));
   return .5+q;
 }
 float gate(float z,float width,float height,float open){
    float dst=max(0.,z-d);
    vec2 p=eye.xy+ray.xy*dst;
    float m=max(abs(p.x)/width,(p.y+.4*sq(p.x/width))/height);
    return 1.-smoothstep(.72,1.08,max(m,dst/open));
 }
 vec3 canyon(){
    float yaw=atan(dir.x,-dir.z),pit=asin(clamp(dir.y,-1.,1.));
    float lift=pit>0.? .204*tanh(pit*2.91):.887*tanh(pit*.89);
    vec2 uv=vec2(.5+yaw*(.443+.055*air),.785+lift-.061*air+.02*crash);
    uv.x+=.025*sin(2.4*pit)*air;
    uv.y+=.024*sq(yaw)*(1.-smoothstep(-.21,.06,pit));
    uv.y=clamp(uv.y,.014,.991);
    uv.x=.5+.502*tanh((uv.x-.5)*2.69);
    vec3 col=texture2D(valley,uv).rgb;
    float mist=fb(uv*vec2(3.2,4.1)+vec2(.006*t,-.029*t));
    float low=1.-smoothstep(-.05,.48,uv.y);
    col=mix(col,vec3(.85,.89,.92),low*(.06+.34*mist)+.18*air*smoothstep(.57,.84,mist));
    float radius=length((vec2(.5+yaw*.46,uv.y)-vec2(.587,-.123))*vec2(1.5,1.));
    float bow=(radius-.657)*33.;
    vec3 spectrum=.5+.5*cos(vec3(0.,2.05,4.1)-2.5*(bow-.72));
    col+=.228*exp(-bow*bow*.79)*(.18+.82*spectrum)*(.54+mist)*smoothstep(14.76,16.03,t);
    col+=.12*vec3(1.,.73,.45)*bell(length((uv-vec2(.124,.83))*vec2(1.77,1.))*5.);
    return col;
 }
 void main(){
   dir=normalize(orient*vec3((vUv*2.-1.)*vf*vec2(1.77778,1.),-1.));
   dir.y*=flip;
   ray=dir/max(.1,-dir.z);
   float a=gate(gates.x,2.1,2.15,5.8),b=gate(gates.y,4.4,2.99,2.42),c=gate(gates.z,4.95,3.46,2.33);
   vec3 col=vec3(0.);
   if(a<1.){
    vec2 p=projection(vec2(.502,.395),.422,d*.29,8.,9.);
    col=texture2D(jungle,p).rgb;
    float beams=fb(vec2(.65*(p.x-p.y*.26)+.005*t,.06));
    col+=vec3(.92,.97,.84)*smoothstep(.48,.85,beams)*.13*smoothstep(.2,.8,p.y);
    col=mix(col,vec3(.99,1.,.9),a*.74);
   }
   if(a>0.&&b<1.){
    vec2 p=projection(vec2(.482,.464),.412,(d-gates.x)*.095,13.,29.);
    col=mix(col,texture2D(spring,p).rgb,a);
    col+=vec3(1.,.83,.77)*bell((d-gates.x+.85)/1.08)*.145;
   }
   if(b>0.&&c<1.){
    vec2 p=projection(vec2(.535,.473),.416,(d-gates.y)*.23,9.3,1000.);
    col=mix(col,texture2D(canal,p).rgb,smoothstep(.35,.68,b));
   }
   if(c>0.)col=mix(col,canyon(),smoothstep(.35,.68,c));
   float transition=bell((t-9.141)/.118)+bell((t-13.682)/.103);
   col=mix(col,vec3(1.,.884,.68),transition*.68);
   gl_FragColor=vec4(col,1.);
 }`,
    { depthTest: false, depthWrite: false },
  )
  const sky = mesh(world, new T.PlaneGeometry(1, 1), mat)
  sky.frustumCulled = false
  sky.renderOrder = -9999
}
