// how hard the rotor wind blows at a place, from the time the helicopter passed it
export const WASH = /* glsl */`
uniform sampler2D tPath; float washAt(vec3 p){ float d=-p.z; if(d<-50.||d>1215.) return 0.; vec4 h=textureLod(tPath,vec2((d+60.)/1280.,.5),0.); float tau=uT-h.z; if(tau<-.08||tau>4.) return 0.; float dx=p.x-h.x,dy=h.y-p.y; float r=length(vec2(dx,max(abs(dy)-4.,0.)*.6)); float w=6.+7.*tau; return ss(w+9.,w-3.,r)*ss(-.08,.12,tau)*exp(-tau*1.1); }
`;
