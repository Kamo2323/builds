"""Grade completed EXRs during the long GPU run and leave the last 5 for finish.py."""
from finish import *
def develop():
    start=time.time()
    developed=set()
    while not (out/'render/picture.done').exists() and time.time()-start<8*3600:
        files=sorted(src.glob('frame_????.exr'))
        if len(files)>=445:return
        for p in files:
            if p in developed:continue
            f=int(p.stem.split('_')[1])
            dest=cache/('%04d.png'%f)
            if not dest.exists() or dest.stat().st_mtime<max(p.stat().st_mtime,Path('src/finish.py').stat().st_mtime,Path('src/post.py').stat().st_mtime):
                start_frame=time.time()
                try:im=process(p,f)
                except (RuntimeError,AssertionError):continue
                tmp=dest.with_suffix('.preview.png')
                assert cv.imwrite(str(tmp),im,[cv.IMWRITE_PNG_COMPRESSION,1])
                tmp.replace(dest)
                print(f,round(time.time()-start_frame,3),flush=True)
            developed.add(p)
        time.sleep(20)
if __name__=='__main__':develop()
