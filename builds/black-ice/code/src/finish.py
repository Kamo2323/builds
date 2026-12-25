"""Grade the linear sequence, make both delivery encodes and validate every frame."""
from pathlib import Path
import cv2 as cv, numpy as np, OpenEXR, subprocess as sp, json, time, sys, shutil, os
from post import grade
from motion import N
cv.setNumThreads(3)
out=Path('out')
src=out/'render/frames'
cache=Path('frames/final')
cache.mkdir(parents=True,exist_ok=True)
ff=shutil.which('ffmpeg.exe')
probe=shutil.which('ffprobe.exe')
assert ff and probe
def run(args,**kw):
    return sp.run(args,check=True,**kw)
def photo(A,f):
    """Small lens scatter before the film curve, fine luma grain after it."""
    h,w=A.shape[:2]
    lum=cv.cvtColor(A,cv.COLOR_BGR2GRAY)
    source=np.maximum(lum-1.6,0)
    streak=cv.resize(source,(w//4,h//4),interpolation=cv.INTER_AREA)
    streak=cv.GaussianBlur(streak,(239,3),36,sigmaY=.61)
    A+=cv.resize(streak,(w,h))[:,:,None]*np.array([.018,.024,.054],np.float32)
    im=grade(A).astype('f')/255
    Y=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
    sat=.952+.082*np.exp(-((Y-.42)/.24)**2)
    im=Y[:,:,None]+(im-Y[:,:,None])*sat[:,:,None]
    local=Y-cv.GaussianBlur(Y,(0,0),min(w/267,10))
    im+=local[:,:,None]*.108
    im+=(im-cv.GaussianBlur(im,(5,5),.87))*.151
    im+=(Y*(1-Y)*(Y-.41))[:,:,None]*.18
    im[:,:,0]*=.991
    im[:,:,1]+=.008*Y*(1-Y)
    im[:,:,2]*=1.018
    # Grain size stays tied to the sensor.
    g=np.random.default_rng(f+1708).standard_normal((h,w),dtype='f')
    im+=(g*(.0024+.0081*Y*(1-Y)))[:,:,None]
    return np.clip(im*255+.5,0,255).astype('uint8')
def process(p,f):
    with OpenEXR.File(str(p)) as file:
        A=file.channels()['RGB'].pixels[:,:,::-1].astype('f')
    assert A.shape==(1440,2560,3) and np.isfinite(A).all(),f
    im=photo(A,f)
    assert np.std(im)>8 and np.mean(im)>6,f
    return im
def sequence():
    grid=np.zeros((6*270,5*480,3),'uint8')
    sheet=np.zeros((6*171,5*304,3),'uint8')
    stats=[];prev=None
    for f in range(N):
        p=src/('frame_%04d.exr'%f)
        dest=cache/('%04d.png'%f)
        if dest.exists() and dest.stat().st_mtime>max(p.stat().st_mtime,Path(__file__).stat().st_mtime,Path('src/post.py').stat().st_mtime):
            im=cv.imread(str(dest))
        else:
            im=process(p,f)
            tmp=dest.with_suffix('.tmp.png')
            assert cv.imwrite(str(tmp),im,[cv.IMWRITE_PNG_COMPRESSION,1])
            tmp.replace(dest)
        thumb=cv.resize(im,(304,171),interpolation=cv.INTER_AREA)
        step=np.mean(cv.absdiff(thumb,prev)) if prev is not None else -1
        stats.append([f,float(im.mean()),float(im.std()),float(step)])
        prev=thumb.copy()
        cv.putText(thumb,str(f),(7,161),cv.FONT_HERSHEY_SIMPLEX,.45,(247,247,247),1,cv.LINE_AA)
        y,x=divmod(f%30,5)
        sheet[y*171:y*171+171,x*304:x*304+304]=thumb
        if f%30==29:
            cv.imwrite('work/check%02d.jpg'%(f//30),sheet,[1,93]);print('GRADED',f,flush=True)
        if f%15==0:
            still=cv.resize(im,(480,270),interpolation=cv.INTER_AREA)
            s='%.1f s'%(f/30)
            cv.putText(still,s,(12,254),cv.FONT_HERSHEY_SIMPLEX,.51,(5,8,11),3,cv.LINE_AA)
            cv.putText(still,s,(12,254),cv.FONT_HERSHEY_SIMPLEX,.51,(231,238,245),1,cv.LINE_AA)
            y,x=divmod(f//15,5)
            grid[y*270:y*270+270,x*480:x*480+480]=still
        if f in (0,100,352,449):shutil.copyfile(dest,out/('still-%04d.png'%f))
    assert cv.imwrite(str(out/'contact-sheet.png'),grid)
    Path('work/metrics.json').write_text(json.dumps(stats))
    assert min(v[-1] for v in stats[1:])>0
    print('All frames decoded. Lowest and highest mean values',min(v[1] for v in stats),max(v[1] for v in stats),flush=True)
def encode():
    i=[ff,'-nostdin','-hide_banner','-loglevel','error','-y','-framerate','30','-start_number','0','-i',str(cache/'%04d.png')]
    color=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
    def vid(width):
        return ['-vf','scale=%d:-2:flags=lanczos:out_color_matrix=bt709:out_range=tv'%width,'-c:v','libx264','-preset','slow','-threads','10','-profile:v','high','-g','60',*color]
    wav=['-i',str(out/'sfx.wav')]
    audio=['-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart']
    if (out/'film.mp4').exists() and (out/'film.mp4').stat().st_mtime>(out/'sfx.wav').stat().st_mtime and (out/'film.mp4').stat().st_mtime>(cache/'0449.png').stat().st_mtime:pass
    else:
        run(i+wav+vid(2560)+['-crf','16']+audio+['work/master.mp4'])
        Path('work/master.mp4').replace(out/'film.mp4')
    # A two pass size target leaves margin below the 60 MB upload ceiling.
    for rate in ('29400k','26300k','23200k'):
        opts=vid(1920)+['-b:v',rate,'-maxrate','39000k','-bufsize','54000k','-passlogfile','work/xlog']
        run(i+opts+['-pass','1','-an','-f','null','NUL'])
        run(i+wav+opts+['-pass','2']+audio+['work/social.mp4'])
        if Path('work/social.mp4').stat().st_size<60000000:break
    assert Path('work/social.mp4').stat().st_size<60000000
    Path('work/social.mp4').replace(out/'film-x.mp4')
def verify():
    ear=os.environ.get('EARSHOT','earshot')
    lines=[]
    for name,w,h in [('film',2560,1440),('film-x',1920,1080)]:
        path=out/(name+'.mp4')
        args=[probe,'-v','error','-count_frames','-show_entries','stream=codec_name,width,height,pix_fmt,r_frame_rate,duration,nb_read_frames,bit_rate','-of','json',str(path)]
        info=json.loads(sp.check_output(args))
        v,a=info['streams']
        assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['nb_read_frames'],v['r_frame_rate'])==('h264',w,h,'yuv420p','450','30/1')
        assert float(v['duration'])==15 and abs(float(a['duration'])-15)<.03 and a['codec_name']=='aac'
        run([ff,'-v','error','-xerror','-i',str(path),'-f','null','NUL'])
        run([ff,'-v','error','-y','-i',str(path),'-vn','-ar','48000',f'work/{name}.wav'])
        loud=sp.check_output([ear,'measure','--light',f'work/{name}.wav'],text=True).strip()
        lines.extend([f'{name}.mp4 {path.stat().st_size} bytes',json.dumps(info),loud])
    print('\n'.join(lines),flush=True)
    (out/'verification.txt').write_text('\n'.join(lines))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='verify':verify()
    else:
        sequence();encode();verify()
        Path('work/final.done').write_text(str(time.time()))
