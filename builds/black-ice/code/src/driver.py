"""Resume ascending Cycles renders. Run from the project root."""
from pathlib import Path
import subprocess as sp,sys,time,ctypes,datetime,os,traceback
import OpenEXR
root=Path(__file__).resolve().parents[1]
os.chdir(root)
bl=os.environ.get('BLENDER','blender')
out=root/'out/render';folder=out/'frames'
def log(*args):
    print(datetime.datetime.now().isoformat(timespec='seconds'),*args,flush=True)
def gpu():
    data=sp.check_output(['nvidia-smi','--query-gpu=memory.used,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits'],text=True).strip().splitlines()[0]
    log('GPU MiB, percent, C',data)
    return list(map(int,data.split(',')))
def available():
    while True:
        memory,use,temp=gpu()
        if memory<5200 and use<25:return
        time.sleep(20)
def check():
    missing=[]
    for f in range(450):
        p=folder/('frame_%04d.exr'%f)
        if not p.exists():
            missing.append(f);continue
        try:
            with OpenEXR.File(str(p),header_only=True) as img:
                a,z=img.header()['dataWindow']
                assert tuple(z-a+1)==(2560,1440)
        except Exception:
            log('Checking transfer',f)
            time.sleep(10)
            try:
                with OpenEXR.File(str(p)) as img:assert img.channels()['RGB'].pixels.shape==(1440,2560,3)
            except Exception:
                p.rename(p.with_suffix('.incomplete-%s'%time.time_ns()))
                missing.append(f)
    return missing
def run():
    failure=0
    while True:
        missing=check()
        if not missing:break
        available()
        log('Starting',missing[0],'missing',len(missing))
        with open('work/render.log','a') as handle:
            ret=sp.call([bl,'-b','final.blend','--python-exit-code','1','--python-text','render.py','--','0','449'],cwd=out,stdout=handle,stderr=sp.STDOUT)
        log('Blender exit',ret)
        if ret:
            failure=failure+1 if len(check())==len(missing) else 0
            if failure>=5:raise RuntimeError('No progress in five launches, see work/render.log')
            time.sleep(12)
    log('450 frames present')
    (out/'picture.done').write_text(datetime.datetime.now().isoformat())
    if Path('src/finish.py').exists():
        sp.run([sys.executable,'-u','src/finish.py'],check=True)
if __name__=='__main__':
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:run()
    finally:ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
