"""Grade linear Cycles frames."""
import os
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
from pathlib import Path
import sys
import cv2
import numpy as np
import layout as L
cv2.setNumThreads(1)

M1 = np.array([[.842479062253094, .0784335999999992, .0792237451477643], [.0423282422610123, .878468636469772, .0791661274605434], [.0423756549057051, .0784336, .879142973793104]], np.float32)
M2 = np.array([[1.19687900512017, -.0980208811401368, -.0990297440797205], [-.0528968517574562, 1.15190312990417, -.0989611768448433], [-.0529716355144438, -.0980434501171241, 1.15107367264116]], np.float32)
LUM = np.array([.2126, .7152, .0722], np.float32)
def curve(x, pivot=.44, con=1.52):
    """Camera curve: soft roll-off in the highlights (AgX base), then more contrast round the middle tone. x is linear light, the result is what the screen shows."""
    x = np.clip((np.log2(np.maximum(x @ M1.T, 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1); x2 = x * x; x4 = x2 * x2; y = np.clip(15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232, 0, 1)
    return np.clip(np.where(y < pivot, pivot * (y / pivot)**con, 1 - (1 - pivot) * ((1 - y) / (1 - pivot))**con) @ M2.T, 0, 1)
def blur(x, s):
    k = max(1, int(s / 4));
    if k == 1: return cv2.GaussianBlur(x, (0, 0), s)
    h, w = x.shape[:2]; return cv2.resize(cv2.GaussianBlur(cv2.resize(x, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA), (0, 0), s / k), (w, h), interpolation=cv2.INTER_LINEAR)

def crisp(y,u,fine,local):
    """What every camera does to its files: sharpen the finest detail, then a little local contrast."""
    lum=y@LUM
    small=lum-cv2.GaussianBlur(lum,(0,0),max(.45,.95*u))
    broad=lum-blur(lum,22*u)
    # Soft limit, so no bright or dark line appears along a hard edge.
    small=.09*np.tanh(small/.09)
    return y+(fine*small+local*broad)[...,None]

def bend(x,k=.016):
    """Straight lines near the border bow outwards a little, as with every wide prime. The corners keep their place, so nothing is cut off."""
    h,w=x.shape[:2]; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); a=(xx-w/2+.5)/(w/2); b=(yy-h/2+.5)/(w/2); r=a*a+b*b; s=(1+k*r)/(1+k*(1+(h/w)**2))
    return cv2.remap(x,a*s*(w/2)+w/2-.5,b*s*(w/2)+h/2-.5,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)

def lens(x):
    """A good old prime: corners a third of a stop darker, red and blue focus at slightly different sizes."""
    h,w=x.shape[:2]
    out=[]
    for c,k in ((0,1.00045),(1,1.),(2,.99960)):
        m=np.float32([[k,0,(1-k)*w/2],[0,k,(1-k)*h/2]])
        out.append(x[:,:,c] if k==1. else cv2.warpAffine(x[:,:,c],m,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
    x=np.maximum(np.stack(out,-1),0)
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    r=((xx/w-.5)**2+((yy-h*.5)/w)**2)/.33
    return x*(1.-.22*r)[...,None]

# The look of the opening, and of the hall once the eye has got used to it: evening out (strength, start in stops below
# white), contrast, how much of the material's own colour stays in the darker and in the bright parts, saturation.
OPENING = (.18,1.4,1.60,.50,.95,.97)
HALL    = (.48,2.6,1.60,.35,1.0,1.07)
TURN = {'a':(80,116),'b':(74,106)}[L.WALK]     # film frames of the change. Version B brings the hall into view earlier. daylight.py has the same.
def look(f):
    """Until TURN the picture keeps the look of the opening. It changes while the exposure moves by four stops, so nobody sees it."""
    u=L.ease(f,*TURN); return tuple(a+(b-a)*u for a,b in zip(OPENING,HALL))

def rolled(x,far=.18,knee=1.4):
    """A camera that sees both sun and shade holds the bright areas back. Works on wide areas, so the detail inside them keeps its contrast."""
    l=np.log2(np.maximum(x@LUM,1e-4)); h,w=l.shape; b=cv2.resize(l,(max(2,w//4),max(2,h//4)),interpolation=cv2.INTER_AREA).astype(np.float32)
    b=cv2.resize(cv2.bilateralFilter(b,0,1.2,14*w/L.WIDTH),(w,h),interpolation=cv2.INTER_LINEAR); return x*(2**(-far*np.logaddexp(0,(b+knee)*2)/2))[...,None].astype(np.float32)
def hued(x,y,con,low=.50,high=.95):
    """Bright leather stays leather coloured. Mixes in a version where only the brightness goes through the curve, more of it in the bright parts, because the curve bleaches those."""
    l=np.maximum((x@LUM)[...,None],1e-6); d=curve(np.repeat(l,3,-1),con=con)**2.2*(x/l); top=np.maximum(d.max(-1,keepdims=True),1e-6)
    d=np.where(top>.8,d*(.8+.2*(1-np.exp(-(top-.8)/.2)))/top,d); w=np.clip((np.log2(l)+3.2)/2.2,0,1); return y+(np.maximum(d,0)**(1/2.2)-y)*(low+(high-low)*w*w*(3-2*w))

def close(f):
    """1 when the camera focuses nearer than 2 m, 0 beyond 3 m."""
    return float(np.clip(3.-L.camera(L.clock(f))[4],0,1))

def join(clean,raw,ev,near=0.,part=.30):
    """Noise removal polishes leather, and in dark places it draws worm patterns out of clumps of noise. Two steps against that.
    First, find the worms and smooth them away. Real detail has the same strength in the clean and in the noisy picture.
    A worm is two or three times stronger in the noisy one, and weaker than the noise around it.
    near is 1 when the lens focuses close by. Then the wall behind is out of focus, no fine line there can be real, and the search is wider.
    Second, mix real noise back in, but never more than a camera shows, however noisy the render was."""
    if raw is None: return clean.astype(np.float32)
    k=np.float32(2**ev); u=clean.shape[1]/L.WIDTH; raw=np.minimum(raw,clean*8+.01/k); b=lambda x: blur(x,7.*u); g=lambda x,s: cv2.GaussianBlur(x,(0,0),max(.5,s*u))
    step=lambda x,lo,hi: (lambda t: t*t*(3-2*t))(np.clip((x-lo)/(hi-lo),0,1))
    l=np.maximum(clean@LUM,0); noisy=raw@LUM; soft=np.maximum(g(l,5.),1e-6)
    fine=g((l-soft)/soft,.8); fuzz=g((noisy-g(noisy,5.))/soft,.8); power=b(fine*fine)+1e-7
    doubt=np.sqrt(b((fuzz-fine)**2)/power/60)
    a=lambda far,close: far+(close-far)*near
    worm=step(b(fine*fuzz)/power,a(1.45,1.20),a(2.0,1.65))*step(doubt,a(.32,.24),a(.52,.42))*step(power,2e-4,9e-4)
    if near>0:     # worms leave gaps between them, so the mask closes over about 30 pixels. Sure detail stays out of it.
        worm=worm+(np.clip(blur(worm,14.*u)*3.2,0,1)*step(doubt,.16,.30)-worm)*near
    worm=np.clip(blur(worm,3.*u)*1.15,0,1)[...,None]
    calm=clean+(g(raw,6.)*.7+g(clean,6.)*.3-clean)*worm
    # Where it is nearly black nothing can be confirmed any more. Only dark pixels count there, so a bright book leaves no halo.
    dark=(l*k<a(.025,.060)).astype(np.float32)[...,None]; tone=np.log2(np.maximum(soft*k,1e-6)); deep=np.maximum(1-step(tone,*np.log2((.0035,.009+.004*near))),near*(1-step(tone,*np.log2((.0035,.040))))*step(doubt,.13,.24))[...,None]
    calm=calm+(g(calm*dark,5.)/np.maximum(g(dark,5.),1e-3)[...,None]-calm)*deep*dark
    has=np.sqrt(b((noisy-l)**2))/soft; want=.035*np.sqrt(.18/np.clip(soft*k,.01,1.))
    return (calm+(raw-clean)*np.minimum(part,want/np.maximum(has,1e-4))[...,None]).astype(np.float32)

def grade(x,f,ev,shelf=False,real=False):
    h,w=x.shape[:2]
    u=w/L.WIDTH
    x=np.maximum(x,0)
    if shelf: x=lens(x)*np.float32(2**ev)
    else:     # bent on a compressed scale, or a bare bulb gets a black rim
        x=x*np.float32(2**ev); x=np.clip(lens(bend(x/(1+x))),0,.96); x=x/(1-x)
    far,knee,con,low,top,sat=look(f)
    if not shelf: x=rolled(x,far,knee)
    high=np.clip(x-1.6,0,9)
    x+=.018*blur(high,7*u)+.009*blur(high,32*u)
    y=curve(x,con=1.42 if shelf else con)
    if not shelf: y=np.clip(hued(x,y,con,low,top),0,1)
    lum=(y@LUM)[...,None]
    y=lum+(y-lum)*(.94 if shelf else sat)
    y=crisp(y,u,.92,.09) if shelf else crisp(y,u,.15,0.)
    y+=np.float32(.004 if shelf else .008)*np.clip(1.-lum/.34,0,1)**2
    rng=np.random.default_rng(f+1709)
    noise=rng.standard_normal((h,w),dtype=np.float32)
    noise=.62*noise+.75*cv2.GaussianBlur(noise,(0,0),.8)
    # The camera's own curve presses the grain flat in the blacks. It shows most in the darker middle tones.
    y+=noise[...,None]*(.0085 if shelf else .0060 if real else .0110)*(1.-.55*np.clip(lum,0,1))*(.30+.70*np.clip(lum/.20,0,1))
    return np.clip(y,0,1)

def read(p):
    import OpenEXR
    with OpenEXR.File(str(p)) as e:
        c=e.channels()
        rgb=c['RGB'].pixels if 'RGB' in c else np.stack([c[k].pixels for k in 'RGB'],-1)
        return np.array(rgb,dtype=np.float32,copy=True)

def stats(y):
    l=y@LUM
    lo,mid,hi=np.percentile(l,[1,50,99])
    sat=cv2.cvtColor(y,cv2.COLOR_RGB2HSV)[:,:,1].mean()
    return 'p01 %.3f median %.3f p99 %.3f mean saturation %.3f'%(lo,mid,hi,sat)

def one(p,mode,ev):
    f=int(p.stem[:4])
    x=read(p)
    if not np.isfinite(x).all():
        raise ValueError(f'Non-finite pixels {p}')
    if mode=='shelf': ev+=.12
    if mode=='hall': ev+=L.exposure(L.clock(f))+1.9
    raw=p.with_name(p.stem+'_raw.exr'); raw=read(raw) if raw.exists() else None
    if mode=='hall': x=join(np.maximum(x,0),raw,ev,close(f))
    y=grade(x,f,ev,mode=='shelf',raw is not None)
    folder=p.parent/'png'
    folder.mkdir(exist_ok=True)
    file=folder/(p.stem+'.png')
    tmp=folder/('tmp_'+file.name)
    if not cv2.imwrite(str(tmp),np.rint(y[:,:,::-1]*255).astype(np.uint8)):
        raise OSError(tmp)
    os.replace(tmp,file)
    print(file,stats(y))

if __name__=='__main__':
    mode,name,*args=sys.argv[1:]
    if mode not in ('hall','shelf'): raise SystemExit('grade.py hall|shelf PATH [EV]')
    p=Path(name)
    todo=sorted(q for q in p.glob('[0-9][0-9][0-9][0-9]*.exr') if not q.stem.endswith('_raw')) if p.is_dir() else [p]
    if not todo: raise SystemExit('No EXRs')
    for file in todo: one(file,mode,float(args[0]) if args else 0.)
