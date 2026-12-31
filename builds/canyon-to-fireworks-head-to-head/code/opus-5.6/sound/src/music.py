# the score, written for this film. Three bars of 1.867 s up to the shock at 5.60 s, then eight bars of 1.7275 s to the last burst at 19.42 s.
# The bar lines of the second part fall on the strike at 10.78 s and on the first shell of the show at 15.95 s. D minor, the last chord is D major.
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from dsp import *
A=BOOM/12; Q=(LAST-BOOM)/32                  # one beat before and after the shock
at_=lambda bar,beat=0.: (bar*4+beat)*A if bar<3 else BOOM+((bar-3)*4+beat)*Q       # bars 0 to 2, then 3 to 10; bar 11 is the last chord
n2f=lambda m:440*2**((m-69)/12)
def table(shape,top):                      # one cycle of a waveform with only `top` partials, so nothing folds back
    p=np.arange(4097)/4096; k=np.arange(1,top+1); return sum(shape(i)*np.sin(2*np.pi*i*p) for i in k)
_t={}
def tone(m,ln,det=0.,seed=0,vib=.0,bright=9000,shape=lambda i:1/i):
    n=int(ln*SR); f=n2f(m)*2**(det/1200); top=int(max(1,min(220,bright/f))); key=(top,id(shape)); w=_t.setdefault(key,table(shape,top)); t=np.arange(n)/SR; fr=f*(1+vib*np.sin(2*np.pi*(5.1+.4*(seed%3))*t+seed)*sm(.1,.7,t)+.0009*lfo(seed+900,3,n)); ph=(np.cumsum(fr)/SR+(seed*.37)%1)%1; return np.interp(ph*4096,np.arange(4097),w).astype('f4')
def ens(m,ln,at,rel,voices=5,spread=11,vib=.003,bright=5000,seed=0,curve=None):   # a string or brass section: several players, each a little different, spread across the stage
    n=int((ln+rel)*SR); t=np.arange(n)/SR; o=np.zeros((n,2))
    for v in range(voices): o+=pan(tone(m,ln+rel,spread*(v-(voices-1)/2)/voices*2,seed+v*7,vib,bright),(v-(voices-1)/2)/voices*1.5)
    e=np.minimum(1,t/at)**1.3*np.where(t<ln,1,np.exp(-(t-ln)/(rel*.28))); return (o*e[:,None]/voices).astype('f4')
def add(buf,y,at): a=int(round(at*SR)); b=min(len(buf),a+len(y)); buf[a:b]+=y[:b-a]
def drum(seed,f0=58,ln=1.1,hard=1.):
    n=int(ln*SR); t=np.arange(n)/SR; s=np.sin(2*np.pi*np.cumsum(f0+f0*2.1*np.exp(-t/.022))/SR)*np.exp(-t/(.24*ln)); s2=np.sin(2*np.pi*np.cumsum(f0*2.32+90*np.exp(-t/.02))/SR)*np.exp(-t/.10)*.5; z=noise(seed,n,bp(300,5200,1),2); z=z/np.abs(z).max()*np.exp(-t/.022)[:,None]*.75*hard; return np.tanh((s+s2)[:,None]*1.5+z).astype('f4')*np.minimum(1,t/.0012)[:,None]
def glass(m,ln,seed):                      # high bowed glass: pure partials that swell and shimmer
    n=int(ln*SR); t=np.arange(n)/SR; o=np.zeros((n,2)); f=n2f(m)
    for j,(k,a) in enumerate(((1,1.),(2.001,.35),(3.003,.16),(4.21,.05))): o+=pan(np.sin(2*np.pi*f*k*t+seed+j)*a*(1+.35*lfo(seed*10+j,2.2,n)),.7*np.sin(seed*2.1+j*1.9))
    e=np.sin(np.pi*np.clip(t/ln,0,1))**1.4; return (o*e[:,None]).astype('f4')
def make():
    low,ost,brass,perc,high=[np.zeros((N+SR*3,2),'f4') for _ in range(5)]
    # bar, beat, length in beats, bass note, chord
    H=[(0,0,4,38,(50,57,62,65)),(1,0,4,34,(50,58,62,65)),(2,0,2,31,(50,55,58,62)),(2,2,1.6,33,(49,57,61,64)),
       (3,0,4,38,(50,57,62,64)),(4,0,4,34,(50,58,62,65)),(5,0,2,31,(50,55,58,62)),(5,2,2,36,(52,55,60,64)),(6,0,2,33,(49,57,61,64)),
       (6,2,2,38,(50,57,62,65)),(7,0,4,29,(53,57,60,65)),(8,0,2,34,(53,58,62,65)),(8,2,2,33,(49,57,61,64)),
       (9,0,2,38,(50,57,62,65)),(9,2,2,34,(53,58,62,65)),(10,0,2,29,(53,57,60,65)),(10,2,2,33,(52,57,61,64)),(11,0,2,38,(50,57,62,66))]
    ln=lambda b,q,l:(l*A if b<3 else l*Q) if b<11 else .42
    for b,q,l,bs,ch in H:
        L=ln(b,q,l); big=b>=9; soft=b==7 or (b,q)==(6,2); y=ens(bs,L,.05 if not soft else .30,.6 if b<11 else .1,4,10,.001,1500 if not soft else 800,b*31+int(q)); add(low,y*(1.15 if big else .8 if soft else 1.),at_(b,q))
        for j,m in enumerate(ch): add(low,ens(m,L,.10 if not soft else .5,.7 if b<11 else .1,5,12,.0032,5200 if big else 3400 if soft else 2600,b*37+j*11+int(q))*(.62 if big else .55 if soft else .42),at_(b,q))
    # driving low strings in sixteenths. Silent after the shock and over the wide bay, back for the run into the show
    chord=lambda b,q:[h for h in H if (h[0],h[1])<=(b,q)][-1]
    for b in range(0,11):
        for s in range(16):
            q=s/4
            if b==3 or (b==2 and q>=3.6) or (b==6 and q>=1.5) or b==7: continue
            h=chord(b,q); acc=s%8 in (0,3,6); g=(1. if acc else .5)*(1. if b<8 else 1.25)*(sm(-4,16,s) if b==8 else 1)*(sm(-6,10,s) if b==4 else 1); nt=h[3]+12+(12 if s%8==3 else 0)+(7 if s%8==6 else 0); add(ost,ens(nt,.085,.006,.14,3,9,0,2600 if not acc else 5600,b*160+s*13)*g,at_(b,q)); add(ost,ens(nt+12,.07,.005,.11,2,8,0,4200 if not acc else 8000,b*160+s*13+5)*g*.5,at_(b,q))
            if b>=9: add(ost,ens(nt+24,.06,.004,.10,2,8,0,8500,b*160+s*13+7)*g*.35,at_(b,q))
    # horns: long calls that open up. Over the show they carry the tune
    def horn(b,q,l,ms,g,br=3800):
        L=ln(b,q,l); n=int((L+.45)*SR)
        for j,m in enumerate(ms):
            y=ens(m,L,.045,.45 if b<11 else .12,4,8,.0015,br*1.6,b*41+j*13+int(q*4)); y=np.tanh(y*2.2); add(brass,tveq(y,lambda t_,f:-14*np.maximum(0,np.log2(f/(420+br*np.interp(t_,[0,.09,L*.6,L+.35],[.15,1.,.6,.1])))))*g,at_(b,q))
    horn(0,0,3.,(26,38,45,50),1.05); horn(1,0,2.6,(34,46,53),.6); horn(2,0,1.8,(31,43,50,55),.7); horn(2,2,1.5,(33,45,52,57),.85)
    horn(4,0,2.4,(34,46,53,58),.6); horn(5,0,1.9,(31,43,50,58),.8); horn(5,2,1.9,(36,48,55,60),.9); horn(6,0,1.6,(33,45,52,57,61),1.15)
    horn(8,2,1.9,(33,45,52),.6,2200)
    for b,q,l,m,g in ((9,0,1.5,69,1.),(9,1.5,.5,67,.8),(9,2,1.5,65,1.),(9,3.5,.5,67,.8),(10,0,1.5,69,1.05),(10,1.5,.5,72,.9),(10,2,1.,73,1.1),(10,3,.9,76,1.15)): horn(b,q,l,(m-12,m),g*.95,5200)
    horn(9,0,2,(26,38,50,57),.8); horn(9,2,2,(34,46,53),.8); horn(10,0,2,(29,41,48,57),.85); horn(10,2,1.9,(33,45,52,57),.95); horn(11,0,2,(26,38,50,57,62,66,69,74),1.5,6000)
    # drums
    D=[(0,0,46,1.1),(0,1.5,64,.5),(0,3,64,.55),(1,0,50,.8),(1,1.5,64,.5),(1,2.5,72,.45),(1,3,64,.6),(2,0,50,.8),(2,1.5,66,.5),(2,2,54,.7),(2,2.5,72,.5),(2,2.75,78,.45),(2,3,64,.6),(4,0,50,.6),(4,2.5,66,.4),(4,3,64,.5),(5,0,50,.85),(5,1.5,64,.5),(5,2,54,.75),(5,3,64,.55),(5,3.5,72,.5),(5,3.75,80,.5),(6,0,46,1.),(8,2,58,.4),(8,2.5,60,.45),(8,3,62,.5),(8,3.25,64,.5),(8,3.5,68,.6),(8,3.75,74,.65)]
    for b in (9,10): D+=[(b,0,46,1.),(b,.75,66,.5),(b,1.5,62,.6),(b,2,50,.9),(b,2.75,66,.55),(b,3,64,.6),(b,3.5,70,.6)]
    D+=[(10,3.25,74,.55),(10,3.75,80,.6),(11,0,42,1.5)]
    for i,(b,q,f,g) in enumerate(D): add(perc,drum(500+i,f)*g,at_(b,q))
    # light: the view over the bay, then the top of the show
    for b,q,m,l,g in ((6,2.4,77,2.6,.7),(7,0,81,2.6,.6),(7,2,84,2.4,.5),(8,0,82,2.2,.6),(8,2,81,1.9,.6),(9,0,86,1.8,.5),(9,2,89,1.7,.45),(10,0,88,1.8,.5),(10,2,93,1.5,.4)): add(high,glass(m,l,int(b*4+q)+1)*g*.5,at_(b,q))
    for b,q,m,l,g in ((6,2.2,65,1.0,.9),(7,0,69,.95,1.),(7,2,72,.95,1.),(8,0,70,.95,1.),(8,2,69,.9,1.),(9,0,74,.95,.8),(9,2,77,.9,.8),(10,0,77,.95,.85),(10,2,81,.85,.9),(11,0,78,.4,1.1),(11,0,81,.4,.9)): add(high,ens(m,l,.22 if b<11 else .02,.7 if b<11 else .1,6,13,.0045,6500,int(b*50+q*7))*g*.85,at_(b,q)); add(high,ens(m+12,l,.30 if b<11 else .02,.8 if b<11 else .1,5,13,.0045,7500,int(b*50+q*7)+9)*g*.38,at_(b,q))
    # a rise of air and low strings into the shock and into the last burst. It stops dead a tenth of a second before each
    rise=np.zeros((N,2),'f4')
    for k,(e,l,g) in enumerate(((BOOM-.10,1.7,.8),(LAST-.09,2.2,1.))):
        u=np.clip((T-e+l)/l,0,1); on=(T<e)&(u>0); fc=lambda t:np.interp(t,[e-l,e],[260,5200]); z=tveq(norm(noise(640+k,N,None,2)),lambda t,f:-9*np.log2(f/fc(t))**2); ph=np.cumsum(n2f(38)*2**(1.0*u**2))/SR; s=sum(np.sin(2*np.pi*ph*h*(1+d))/h**.6 for h in range(1,14) for d in (-.004,.0045)); s=norm(tveq(s.astype('f4'),lambda t,f:-10*np.maximum(0,np.log2(f/np.interp(t,[e-l,e],[200,3800]))))); rise+=((norm(z)*.8+s[:,None]*.55)*k2(u**3.2*on*g*(1+.0*T))).astype('f4')
    rise=filt(rise,hp(90,2))
    out={}; room=hall(601,2.1,.02,150,7000,.55); big=hall(602,3.0,.03,140,6500,.5)
    for nm,a,w,r in (('low',low,.35,room),('ost',ost,.22,room),('brass',brass,.40,big),('perc',perc,.22,room),('high',high,.75,big)): a=norm(a[:N]) if nm!='perc' else a[:N]/np.abs(a).max()*3; out[nm]=a+conv(a,r)*w
    out['rise']=rise; return out
