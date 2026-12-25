import { T, U, uniform } from './core.js'
import { porcelain, craze, noiseTex, repairs } from './ink.js'
export const noise = `
uniform sampler2D noiseMap;
float ns(vec2 uv){vec2 i=floor(uv),f=fract(uv);f=f*f*(3.-2.*f);return texture2D(noiseMap,(i+f+.5)/512.,-20.).r;}
float fb(vec2 uv){return .5*ns(uv)+.27*ns(uv*2.15)+.15*ns(uv*4.74)+.08*ns(uv*10.35);}
`
export const fog = `
vec3 air(vec3 col,vec3 p){
 float d=distance(cameraPosition,p);
 vec3 ray=normalize(p-cameraPosition);float sc=max(0.,dot(ray,sun));
 float haze=1.-exp(-.026*max(0.,d-5.)-.09*max(0.,d-6.)*exp(-max(0.,p.y)*.86));
 return mix(col,mix(vec3(.122,.239,.458),vec3(1.14,.533,.327),pow(sc,9.))+vec3(1.5,.89,.41)*pow(sc,90.),haze);
}`
export const light = `
uniform sampler2D shadeMap;uniform mat4 shadowMat;
float shadow(vec3 p){
 vec3 q=(shadowMat*vec4(p,1.)).xyz*.5+.5;
 if(max(abs(q.x-.5),abs(q.y-.5))>.498)return 1.;
 float v=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
 float d=texture2D(shadeMap,q.xy+vec2(float(i),float(j))*.00056).r;
 v+=smoothstep(-.00065,.0001,d-q.z+.00048);}
 return v/9.;
}
`
export const bodyVert =
  uniform +
  `
varying vec3 P,N,L,bary;varying vec2 st;varying float edge,wall;
#ifdef BREAK
attribute vec4 seed;attribute vec3 pivot;attribute vec2 vein;
vec3 twist(vec3 v,vec3 a,float angle){return v*cos(angle)+cross(a,v)*sin(angle)+a*dot(a,v)*(1.-cos(angle));}
#endif
void main(){
 int tri=gl_VertexID%3;
 bary=tri==0?vec3(1.,0.,0.):tri==1?vec3(0.,1.,0.):vec3(0.,0.,1.);
 vec3 p=position,n=normal;L=p;st=uv;edge=1.;wall=0.;
 #ifdef BREAK
 vec3 axis=normalize(seed.zxy+vec3(.31,.17,.08));
 float amt=pow(burst,1.+.26*sin(seed.w*23.)),angle=amt*seed.w;
 float drift=clamp((time-3.)/4.,0.,1.);
 p=pivot+twist(p-pivot,axis,angle*(.86+.25*drift))+seed.xyz*amt*(.94+.08*drift);
 p.y+=amt*(.09-.18*drift);
 n=twist(n,axis,angle*(.86+.25*drift));
 edge=vein.x;wall=vein.y;
 #endif
 P=(modelMatrix*vec4(p,1.)).xyz;N=normalize(vec3(vec4(normalMatrix*n,0.)*viewMatrix));
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
}`
const frag =
  uniform +
  noise +
  fog +
  light +
  `
uniform float kind,shine;uniform vec3 tint;uniform sampler2D ink,craze,repair;
varying vec3 P,N,L,bary;varying vec2 st;varying float edge,wall;
void main(){
 if(cameraPosition.y<0.&&P.y<0.)discard;
 vec3 n=normalize(N)*(gl_FrontFacing?1.:-1.),v=normalize(cameraPosition-P);
 if(dot(v,n)<0.)n=-n;
 vec2 pt=L.xy+L.z*vec2(.34,.6);
 float rough=texture2D(noiseMap,pt*2.).r;
 float metal=float(kind==1.||kind==5.);
 float line=0.,hot=0.,pool=0.;vec3 albedo=tint;
 if(kind==2.||kind==3.){
 vec3 pigment=texture2D(ink,st).rgb;
 float gold=step(pigment.b*.99+.16,pigment.r);
 float crack=texture2D(craze,pt*1.5).r;
 albedo*=kind==2.?pow(pigment,vec3(2.15)):vec3(1.);
 albedo*=.57+.43*crack;
 float w=(.0023+.0029*ns(pt*94.)+.001*heat)*(1.-.33*burst);
 float aa=min(.003,fwidth(edge)*.67);
 line=1.-smoothstep(w-aa,w+aa+.0005,edge);
 line=max(line,(1.-smoothstep(.59,.85,crack))*.7*(1.-smoothstep(.0,.051,edge)));
 vec3 mend=texture2D(repair,pt*1.12+vec2(.385,.53)).rgb;
 float branch=smoothstep(.22,.74,mend.r);
 float wave=.5+.5*cos(7.*P.y+P.x*3.-life*6.);
 line=max(line,branch);
 pool=mend.r*(.24+.77*wave+1.23*heat);
 if(wall>.5){line=.75;pool=0.;}
 metal=max(line,kind==2.?gold:0.);
 hot=pool+line*(.54+heat*2.03+burst*.53)*(.42+ns(pt*17.+life*.45))*(1.-wall*.87);
 albedo=mix(albedo,vec3(1.,.396,.042),metal); if(wall>.5)albedo*=.37;
 n=normalize(n+vec3(rough-.5,crack-.95,0.)*.098);}
 if(kind==4.){
 float weave=.94+.06*sin(st.x*550.)*sin(st.y*410.);
 if(tint.r>.14){
 vec2 q=st*vec2(34.,6.);
 float line0=abs(fract(q.y)-.5);
 float line1=abs(fract(q.y*.5+q.x*.866)-.5);
 float line2=abs(fract(q.y*.5-q.x*.866)-.5);
 float brocade=1.-smoothstep(.015,.083,min(line0,min(line1,line2)));
 albedo+=vec3(.089,.013,.002)*brocade;
 float hem=min(st.y,1.-st.y);
 albedo+=vec3(.51,.21,.028)*(.68*(1.-smoothstep(.005,.013,abs(hem-.05)))+.29*(1.-smoothstep(.005,.015,hem)));
 }
 albedo*=weave*(.72+.42*fb(pt*19.));}
 if(kind==5.){
 hot=1.6+heat*2.;
 if(L.x>.11)hot+=11.*exp(-abs(L.x-11.*(time-1.916))*10.);
 }
 if(kind==6.){
 float iris=1.-smoothstep(.0,.132,abs(st.x-.417));
 hot=.108+ignite*8.+burst*1.72+iris*(.29+.17*cos(life*5.));
 }
 if(kind==7.)hot=2.8;
 if(kind==8.){float rock=fb((P.xy+P.zy*vec2(.81,.37))*4.);albedo*=.28+1.25*rock;
 n=normalize(n+.23*(texture2D(noiseMap,(P.xy+P.zy)*.34).rgb-.5));}
 if(mode==2.){gl_FragColor=vec4((vec3(1.,.365,.04)*(hot*1.27+metal*(.36+.84*max(n.y,0.)+.4*pow(1.-abs(dot(n,v)),2.)))+vec3(.002,.005,.012)),1.);return;}
 if(mode==1.){
 vec3 d=bary/max(fwidth(bary),vec3(.00001));
 float nearest=min(d.x,min(d.y,d.z));
 float lines=1.-smoothstep(.0,.61,nearest);
 float shade=.35+.65*max(dot(n,normalize(vec3(-.6,.72,.44))),0.);
 float density=clamp(1.-length(fwidth(bary))*.34,.13,1.);
 vec3 c=vec3(.007,.023,.058)*shade+vec3(.27,.78,1.35)*lines*density*shade;
 c+=vec3(.19,.62,1.)*pow(1.-abs(dot(n,v)),4.)*.41;
 c+=vec3(1.,.612,.18)*(1.-smoothstep(.001,.005+fwidth(edge)*.67,edge));
 gl_FragColor=vec4(c,1.);return;
 }
 if(mode==3.){albedo=vec3(.59,.52,.45);metal=0.;hot=0.;}
 vec3 refl=reflect(-v,n);
 float fres=pow(1.-clamp(dot(n,v),0.,1.),3.);
 float ao=smoothstep(-.09,.36,P.y)*.58+.42;
 float sky=n.y*.46+.54;
 float sh=shadow(P+n*.006);
 float lux=max(0.,dot(n,sun)) * sh;
 vec3 key=normalize(vec3(-.72,.8,.68));
 float fill=max(0.,dot(n,key));
 vec3 irr=mix(vec3(.125,.075,.085),vec3(.52,.67,1.04),sky)*.42+fill*vec3(.64,.73,.96)+vec3(3.75,1.98,.87)*lux;
 vec3 c=albedo*irr*(1.-metal*.65);
 float gloss=mode==3.?.05:shine;
 vec3 room=mix(vec3(.081,.036,.033),vec3(.21,.41,.88),smoothstep(.0,.48,refl.y));
 room+=vec3(2.,1.4,.84)*pow(max(0.,1.-abs(refl.y-.15)),11.);
 room+=vec3(4.,4.,4.7)*smoothstep(.917,.941,dot(refl,key));
 room+=vec3(4.,2.,1.69)*pow(max(dot(refl,normalize(vec3(-.84,.13,-.41))),0.),14.);
 room+=vec3(3.,1.3,.62)*smoothstep(.76,.85,dot(refl,normalize(vec3(1.,.1,-.28))));
 room+=vec3(13.,6.,2.)*pow(max(0.,dot(refl,sun)),68.)*sh;
 c+=room*mix(vec3(.051+fres*.68),albedo*(.32+.58*fres),metal)*gloss;
 c+=vec3(2.45,1.13,.37)*fres*(.22+.78*sh)*(.38+max(dot(n,sun),0.))*(.2+.8*gloss);
 vec3 center=vec3(-.12,1.98,.4)-P;
 float moltenLight=max(0.,dot(normalize(center),n))*.96+.14;
 c+=vec3(1.,.285,.035)*moltenLight*(.32*burst+.087*heat)/(.26+dot(center,center));
 c+=vec3(.114,.27,.54)*fres*max(0.,n.x)*(.62+1.2*burst);
 if(kind==4.)c+=albedo*vec3(.9,.26,.16)*fres+vec3(.14,.085,.06)*fres;
 c*=ao;
 if(kind==2.||kind==3.){
 c*=.77+.23*smoothstep(-.4,.69,n.y)+.08*rough;
 c+=vec3(1.,.53,.176)*pow(1.-abs(dot(n,v)),5.)*.26;
 }
 if(kind==2.||kind==3.){
 float rush=exp(-abs(P.y-(time-2.03)*9.)*3.)+exp(-abs(P.y-(time-7.33)*10.)*4.);
 hot+=line*rush*4.8;
 c+=vec3(.82,.355,.11)*rush*.21;
 }
 c+=vec3(1.,.29,.018)*hot;
 if(mode==0.&&kind==8.)c*=vec3(.89,.963,1.09)*(1.-.52*burst);
 if(mode==3.)c=vec3(.81,.75,.66)*(.078+.36*sky+fill*.84+.42*lux)+.081*fres;
 gl_FragColor=vec4(air(c,P)*(1.-.78*burst*float(kind==8.||kind==7.)),1.);
}`
export const paints = []
export function mat(color, kind = 0, shine = 0.4, br = false) {
  let m = new T.ShaderMaterial({
    uniforms: {
      ...U,
      tint: { value: new T.Color(color) },
      kind: { value: kind },
      shine: { value: shine },
      ink: { value: porcelain },
      craze: { value: craze },
      repair: { value: repairs },
      noiseMap: { value: noiseTex },
    },
    defines: br ? { BREAK: 1 } : {},
    vertexShader: bodyVert,
    fragmentShader: frag,
    side: T.DoubleSide,
  })
  paints.push(m)
  return m
}
export const white = mat(0xfffcf4, 3, 1, true),
  blue = mat(0xffffff, 2, 1, true),
  ivory = mat(0xfaf8ef, 0, 1),
  gold = mat(0xe18b29, 1, 1),
  dark = mat(0x12182a, 0, 0.32),
  lacquer = mat(0x091328, 0, 0.96),
  navy = mat(0x163273, 0, 0.7),
  cloth = mat(0x12152b, 4, 0.06),
  silk = mat(0xab091e, 4, 0.12),
  cord = mat(0x801326, 4, 0.18),
  steel = mat(0xb9d7e8, 1, 1),
  molten = mat(0xffb742, 5, 1),
  eyes = mat(0x984608, 6, 0.45),
  fire = mat(0xffbd63, 7, 0.2),
  rock = mat(0x475465, 8, 0.12)
