# Parametric bowhead with throat grooves, callosities, photophores and a moving nictitating lid
from mathutils.noise import noise as perlin
def wet(name,tint,strength):
    m,out=mat(name)
    a=node('BsdfPrincipled');uv=node('TexCoord').outputs['Object']
    pattern=tex('skin',uv,.29,True)
    N=node('TexNoise');plug(uv,N,0);plug(15,N,2 if N.inputs[2].name=='Scale' else 'Scale');plug(6,N,'Detail')
    v=node('VectorMath');v.operation='MULTIPLY';plug(tint,v,0);plug(pattern,v,1)
    plug(v.outputs[0],a,0);plug(.235,a,'Roughness');plug(.29,a,'Coat Weight');plug(.125,a,'Coat Roughness')
    plug(bump(mathop('ADD',pattern,mathop('MULTIPLY',N.outputs[0],.25)),strength,.033),a,'Normal')
    plug(a.outputs[0],out,0);return m
skin=wet('Leviathan',(.31,.47,.54),.107)
chin=wet('Pleat',(2.01,2.27,2.31),.164)
rubber=solid('Mouth',(.004,.003,.008),0,.19)
fleck=solid('Ivory',(.35,.34,.28),.19,.3)
photo,pulse=glow('Living gold',(1,.34,.048),6)
for t,k in [(0,0),(9.48,.06),(10.42,4.2),(11.83,1.6),(12.47,2.3),(13.37,.16),(14.6,8),(15,2)]:
    pulse.default_value=k;pulse.keyframe_insert('default_value',frame=t*30)
def profile(x):
    xs=[-11.21,-11,-10.65,-9.6,-7.3,-4,-1,2,6,10,14,18,22,25]
    R=np.array([[.03,.86,1.44,2.31,3.21,3.91,4.18,4.19,3.82,3.2,2.31,1.49,.78,.28],
       [.04,.48,.91,1.65,2.41,3.27,3.92,4.18,3.95,3.25,2.29,1.33,.68,.22],
       [.63,.54,.42,.3,.28,.09,.0,0,0,-.08,-.41,-.49,-.15,.42]])
    return tuple(np.interp(x,xs,r) for r in R)
def line(x):return .051+.248*exp(-((x+8.5)/2.78)**2)-.23*exp(-((x+3.6)/1.62)**2)
def side(x,t):
    y,z,c=profile(x)
    a=line(x)
    mouth=exp(-abs(t-a)*54)*(1-ease((x+3.15)/.9))
    ribs=(.054*cos((t-a)*55)+.019*cos((t-a)*110))*ease((a-t)*7)*ease((9-x)/9)
    lump=1+.0033*sin(x*3+sin(t*12))*cos(t*14)+.006*sin(t*24+x*.38)
    d=hypot((x+2.86)*.81,(t-.042)*4)
    brow=.092*exp(-((d-.84)/.23)**2)-.16*exp(-(d/.62)**2)
    return (x,-(y*lump-.13*mouth+ribs+brow)*cos(t),c+(z*lump-.09*mouth+ribs)*sin(t))
def grid(name,v,I,J,mats,ids=None,parent=whale,uv=None):
    f=[(i*J+j,i*J+j+J,i*J+j+J+1,i*J+j+1) for i in range(I-1) for j in range(J-1)]
    return mesh(name,v,f,mats,uv,ids,parent,True)
def hull():
    I,J=260,252
    v=[];ids=[]
    for i,x in enumerate(np.linspace(-11.21,25,I)):
        for j,t in enumerate(np.linspace(-pi/2,1.5*pi,J)):
            t2=pi-t if t>pi/2 else t
            v.append(side(x,t2) if t<pi/2 else np.multiply(side(x,t2),(1,-1,1)))
            if i<I-1 and j<J-1:
                ids.append(int(t2<line(x)-.21-.11*sin(x*.69) and x<11))
    grid('Sounding',v,I,J,[skin,chin],ids)
    tube('Lips',[[side(x,line(x)+k) for x in np.linspace(-11.2,-2.61,150)] for k in (0,-.012)],rubber,.048,whale)
    for k in range(3):
        path=[side(x,line(x)+.035*k+.043) for x in np.linspace(-11,-3.95-k*.44,100)]
        tube('Lip fold',[path],skin,.057-k*.009,whale)
    # Pectoral fin with a scalloped leading edge
    for sgn in (1,-1):
        v=[]
        for u in np.linspace(0,1,100):
            for a in np.linspace(0,2*pi,41):
                breadth=(.46+.76*sin(pi*u**.86))*(1-u**6)+.02
                v.append((1.13+6.85*u+breadth*cos(a)*1.46+.06*sin(70*u),sgn*(-3.12-7.5*u),-.85+1.6*sin(pi*u)-1.9*u+.34*breadth*sin(a)+.72*cos(a)*breadth))
        grid('Flipper',v,100,41,[skin])
hull()
def balls(name,points,radii,m,stretch=(1,1,1),K=8):
    verts=[];fs=[]
    for center,r in zip(points,radii):
        n=len(verts)
        for j in range(6):
            lat=j*pi/5-pi/2
            for i in range(K):
                t=i*2*pi/K
                verts.append((center[0]+r*cos(t)*cos(lat)*stretch[0],center[1]+r*sin(t)*cos(lat)*stretch[1],center[2]+r*sin(lat)*stretch[2]))
                if j:
                    q=n+j*K+i;l=n+j*K+(i+1)%K
                    fs.append((q-K,l-K,l,q))
    return mesh(name,verts,fs,[m],parent=whale,smooth=True)
spots=[];sizes=[];pearl=[];diam=[];golden=[];radius=[]
for j in range(130):
    x=U(-10.96,6.1);a=U(.12,1.39)
    if x<-4 and a<line(x)+.13:continue
    D=U(.032,.145)
    spots.append(side(x,a));sizes.append(D)
    for _ in range(12):
        p=side(x+U(-.23,.23),a+U(-.071,.071))
        pearl.append(p);diam.append(D*U(.034,.32))
for j in range(7):
    for x in np.linspace(-10.65,12,164):
        a=line(x)*.68+.46+.086*j+.092*sin(x*.85+j*.55)+U(-.027,.027)
        if random.random()>.43:
            golden.append(side(x,a));radius.append(U(.004,.028))
balls('Tubercles',spots,sizes,skin)
balls('Salt',pearl,diam,fleck)
balls('Scutes',golden,radius,photo)
# The outer edge of the eyelid joins the skin. The inner edge slides on the cornea.
E=np.array([-2.86,-3.875,.215]);er=.792
eye,out=mat('Abyssal iris');a=node('BsdfPrincipled')
c=tex('iris');plug(c,a,0);plug(.023,a,'Roughness');plug(1.0,a,'Coat Weight');plug(.1,a,'Metallic');plug(2.12,a,'Coat IOR');plug(.017,a,'Coat Roughness')
plug(c,a,'Emission Color');plug(4,a,'Emission Strength');plug(a.outputs[0],out,0)
def eyeball():
    v=[];uv=[]
    for i,t in enumerate(np.linspace(0,2*pi,161)):
        for j,ang in enumerate(np.linspace(.00001,pi*.89,61)):
            v.append(er*np.array([sin(ang)*cos(t),-cos(ang),sin(ang)*sin(t)]))
            if i and j:
                for q,m in [(i-1,j-1),(i,j-1),(i,j),(i-1,j)]:
                    a=q*pi/80;rr=sin(m*pi*.89/60)*.59;uv.append((.5+rr*cos(a),.5+rr*sin(a)))
    return grid('Cornea',v,161,61,[eye],uv=uv)
cornea=eyeball()
cornea.location=E
for t,rx,rz in [(0,.048,-.32),(13.94,.04,-.26),(14.16,.19,.218),(14.4,.21,.23),(15,.198,.28)]:
    cornea.rotation_euler=(rx,0,rz);cornea.keyframe_insert('rotation_euler',frame=t*30)
def lidverts(opened):
    vs=[]
    for t in np.linspace(0,2*pi,193):
        for r in np.linspace(0,1,24):
            x=.744*cos(t)*(1-r)+1.2*cos(t)*r
            z=(-.01+.52*opened)*sin(t)*(1-r)+.95*sin(t)*r+.108*x-.069*cos(t*2)*(1-r)
            y=-sqrt(max(0,(er+.032)**2-x*x-z*z))-.037*cos(r*30+sin(t*12))*sin(pi*r)-.083*sin(pi*r)
            y+=.19*ease((r-.61)/.39)
            vs.append(E+[x,y,z])
    return np.array(vs)
lid=grid('Waking',lidverts(0),193,24,[skin])
def awake(t):
    k=ease((t-13.28)/.84)
    lid.data.vertices.foreach_set('co',lidverts(k).astype('f').ravel());lid.data.update()
    eye.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=.57+.93*ease((t-14.43)/.48)

