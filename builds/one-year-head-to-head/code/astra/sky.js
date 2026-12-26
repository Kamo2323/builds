import {T,V,mesh,scene} from './base.js'
import {shader} from './light.js'
export function sky(){
 const o=mesh(new T.SphereGeometry(1780,48,30),shader(`
 vec3 d=-v;
 float a=atan(d.x,-d.z)*.15915494;
 float y=asin(clamp(d.y,-1.,1.))*.31830989;
 vec3 B=texture2D(clouds,vec2(a+.23,.5+abs(y)*1.13)).rgb;
 vec3 hills=texture2D(alps,vec2(a+.378,.495+y*.77)).rgb;
 vec3 sea=texture2D(coast,vec2(a+.676,.482+y*.78)).rgb;
 vec3 blue=vec3(.062,.336,.79)*(.67+1.04*B.r);
 blue=mix(blue,vec3(.93,1.02,1.1),S(.72,.989,B.r)*.88);
 blue=mix(vec3(.52,.793,1.19),blue,S(-.04,.251,d.y));
 vec3 rgb=mix(lin(hills)*1.17,blue,S(.262,.419,d.y));
 rgb=mix(rgb,mix(lin(sea)*vec3(.78,1.,1.1),blue,S(-.04,.135,d.y)),summer);
 rgb=mix(rgb,vec3(.72,.6,.48)*(.65+.7*B.r),fall*.73);
 vec3 dusk=mix(vec3(.22,.297,.49),vec3(.026,.078,.164),S(.015,.39,d.y))*(.36+lin(B));
 dusk+=vec3(.59,.22,.123)*exp(-sq((d.y-.046)*8.))*.44;
 vec3 mid=mix(vec3(.055,.105,.197),vec3(.002,.006,.02),S(-.02,.36,d.y))*(.47+lin(B));
 vec2 st=d.xy/(.001+abs(d.z))*460.;
 vec2 pix=fract(st)-.5;
 mid+=pow(hash(floor(st)),430.)*exp(-dot(pix,pix)*17.)*.52*S(.07,.34,d.y);
 mid+=vec3(.014,.028,.052)*S(.52,.75,fb(d.xz*4.3+d.y*6.8))*S(.042,.291,d.y);
 rgb=mix(rgb,mix(dusk,mid,night),cold);
 float angle=length(d-sun);
 rgb+=solar*(.052/(.012+angle*angle)+19.*(1.-S(.011,.0135,angle)))*(1.-cold);
 gl_FragColor=vec4(rgb,1.);
 `,{side:T.BackSide,depthWrite:false},'uniform sampler2D clouds,alps,coast;'),scene,false)
 o.frustumCulled=false;o.renderOrder=-10
 o.onBeforeRender=(renderer,scene,cam)=>{o.matrixWorld.setPosition(cam.position)}
}
