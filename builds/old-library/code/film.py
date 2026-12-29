"""Renders, grades and assembles the film on one computer. The original run used the same settings on three rented cards.
python -B film.py render [0-719]     Blender renders the frames that are missing. Each frame is saved twice, filtered and unfiltered
python -B film.py grade              grade.py turns finished frames into work/film/png
python -B film.py film               picture and sound to out/library-film-final.mp4, then check
python -B film.py louder             the same picture stream with the louder sound, out/library-film-final-louder.mp4
python -B film.py check FILE         measures an mp4 against its graded pictures
python -B film.py sheet              one picture with every 24th frame
BLENDER is the path of the Blender program, or blender is on the PATH. ffmpeg and ffprobe have to be on the PATH."""
import json, os, re, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent; EXR=ROOT/'work'/'film'; PNG=EXR/'png'; OUT=ROOT/'out'; COUNT,W,SPP=720,1920,400
SOUND=ROOT/'sound'/'library_walk_sound.wav'; LOUDER=ROOT/'sound'/'library_walk_sound_louder.wav'; FILM=OUT/'library-film-final.mp4'
def stop(t): sys.exit('STOP: '+t)
def render(spec='0-719'):
    a,_,b=spec.partition('-'); want=range(int(a),int(b or a)+1); EXR.mkdir(parents=True,exist_ok=True)
    for f in want:     # a frame without its unfiltered twin was interrupted
        p=EXR/f'{f:04d}.exr'
        if p.exists() and not (EXR/f'{f:04d}_raw.exr').exists(): p.unlink()
    todo=[f for f in want if not (EXR/f'{f:04d}.exr').exists()]; line=[f for f in todo if f%24==0]+[f for f in todo if f%24]     # first a rough pass over the whole film
    if not line: print('nothing to render'); return
    # The frames come from a file, because render.py then knows the camera of the whole walk and the motion blur is right.
    (EXR/'order.txt').write_text(' '.join(map(str,line)))
    r=subprocess.run([os.environ.get('BLENDER','blender'),'-b','--factory-startup','--python-exit-code','1','-P','render.py','--','mode=hall','out=work/film','frames=@work/film/order.txt',f'w={W}',f'spp={SPP}','denoise=2'],cwd=ROOT)
    if r.returncode: stop('Blender ended with an error. Start the same command again, finished frames stay.')
def grade():
    import cv2, grade as G
    cv2.setNumThreads(3)
    for p in sorted(EXR.glob('[0-9][0-9][0-9][0-9].exr')):
        if not (PNG/f'{p.stem}.png').exists() and p.with_name(p.stem+'_raw.exr').exists(): G.one(p,'hall',0.)
    print(len(list(PNG.glob('[0-9]*.png'))),'of',COUNT,'graded')
def mp4(folder,out,first,count,sound):
    """H.264 High, 4:2:0, 30 frames per second, closed groups of pictures, AAC. Two passes at 20 Mbit per second.
    The colours are converted and labelled as BT.709, the standard for HD video. Without that ffmpeg uses the old TV numbers and everything gets a little redder."""
    log=out.with_suffix('.pass'); cmd=['ffmpeg','-v','error','-y','-framerate','30','-start_number',str(first),'-i',str(folder/'%04d.png'),'-ss',f'{first/30:.5f}','-t',f'{count/30:.5f}','-i',str(sound),'-frames:v',str(count),
        '-vf','scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv',
        '-c:v','libx264','-profile:v','high','-level','4.1','-preset','slow','-b:v','20M','-maxrate','24M','-bufsize','24M','-g','60','-flags','+cgop','-threads','6','-passlogfile',str(log)]
    for end in (['-pass','1','-an','-f','null','-'],['-pass','2','-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-movflags','+faststart',str(out)]):
        r=subprocess.run(cmd+end,capture_output=True,text=True)
        if r.returncode: stop('ffmpeg '+r.stderr[-800:])
    for q in out.parent.glob(log.name+'*'): q.unlink()
def film():
    grade(); miss=[f for f in range(COUNT) if not (PNG/f'{f:04d}.png').exists()]
    if miss: stop(f'{len(miss)} frames missing, first {miss[:8]}')
    if not SOUND.exists(): stop('run sound/mix.py first')
    OUT.mkdir(exist_ok=True); mp4(PNG,FILM,0,COUNT,SOUND); print(FILM); return check(str(FILM))
def louder():
    out=OUT/'library-film-final-louder.mp4'
    r=subprocess.run(['ffmpeg','-v','error','-y','-i',str(FILM),'-i',str(LOUDER),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-t',f'{COUNT/30:.5f}','-movflags','+faststart',str(out)],capture_output=True,text=True)
    if r.returncode: stop('ffmpeg '+r.stderr[-800:])
    print(out); return check(str(out))
def check(file):
    """Everything about the file that can be measured, against what was put in."""
    import cv2, numpy as np
    count,first,folder,bad=COUNT,0,PNG,[]
    def test(ok,t): print('ok  ' if ok else 'BAD ',t); bad.append(t) if not ok else None
    q=json.loads(subprocess.run(['ffprobe','-v','error','-count_packets','-show_streams','-show_format','-of','json',file],capture_output=True,text=True,check=True).stdout); V=next(s for s in q['streams'] if s['codec_type']=='video'); A=next(s for s in q['streams'] if s['codec_type']=='audio')
    test((V['codec_name'],V['profile'],V['pix_fmt'],V['width'],V['height'],V['r_frame_rate'])==('h264','High','yuv420p',1920,1080,'30/1'),f"picture {V['codec_name']} {V['profile']} {V['pix_fmt']} {V['width']}x{V['height']} {V['r_frame_rate']}")
    test({V.get(k) for k in ('color_space','color_transfer','color_primaries')}=={'bt709'} and V.get('color_range')=='tv','colours labelled '+', '.join(str(V.get(k)) for k in ('color_space','color_transfer','color_primaries','color_range')))
    test(int(V['nb_read_packets'])==count,f"{V['nb_read_packets']} frames, expected {count}"); test(abs(float(V['duration'])-count/30)<.01,f"picture runs {float(V['duration']):.3f} s"); test(abs(float(A['duration'])-count/30)<.05,f"sound runs {float(A['duration']):.3f} s")
    test((A['codec_name'],A['profile'],A['sample_rate'],A['channels'])==('aac','LC','48000',2),f"sound {A['codec_name']} {A['profile']} {A['sample_rate']} Hz, {A['channels']} channels")
    size=Path(file).stat().st_size; rate=float(q['format']['bit_rate'])/1e6; test(size<512e6 and rate<25,f'{size/1e6:.1f} MB, {rate:.1f} Mbit per second on average'); b=open(file,'rb').read(1<<20); test(0<b.find(b'moov')<len(b),'starts to play before it is loaded')
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-v','info','-i',file,'-map','0:a','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary')[-1]; I,P=(float(re.search(k+r':\s+(-?[\d.]+)',r)[1]) for k in ('I','Peak')); test(P<=-.5,f'loudness {I:.1f} LUFS, highest peak {P:.1f} dBTP')
    # Every frame is decoded with the BT.709 numbers and compared with its own picture and with the picture after it, so a shifted or doubled frame shows up.
    p=subprocess.Popen(['ffmpeg','-v','error','-i',file,'-vf','scale=in_color_matrix=bt709:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=bgr24,scale=480:270:flags=area','-f','rawvideo','-'],stdout=subprocess.PIPE); prev=None; off=[]; worst=(0,0); shift=np.zeros(3); n=0; small=lambda f: cv2.resize(cv2.imread(str(folder/f'{f:04d}.png')),(480,270),interpolation=cv2.INTER_AREA).astype(np.float32); own=small(first)
    while (d:=p.stdout.read(480*270*3)) and len(d)==480*270*3:
        x=np.frombuffer(d,np.uint8).reshape(270,480,3).astype(np.float32); f=first+n; nxt=small(f+1) if f+1<first+count and (folder/f'{f+1:04d}.png').exists() else None; e=float(np.abs(x-own).mean()); shift+=(x-own).mean((0,1))
        near=[float(np.abs(x-o).mean()) for o in (prev,nxt) if o is not None]
        if near and min(near)<e-.05: off.append(f)
        worst=max(worst,(e,f)); prev,own=own,nxt; n+=1
        if own is None: break
    p.stdout.close(); p.wait(); s=shift/max(n,1); test(n==count,f'{n} frames decoded'); test(not off,'every frame stands in its own place' if not off else f'wrong place {off[:8]}'); test(worst[0]<4,f'largest difference to the graded picture {worst[0]:.2f} of 255 at frame {worst[1]}'); test(np.abs(s).max()<1,f'colour shift red {s[2]:+.2f} green {s[1]:+.2f} blue {s[0]:+.2f} of 255')
    print('FILE IS GOOD' if not bad else f'{len(bad)} THINGS ARE WRONG'); return not bad
def sheet():
    import cv2, numpy as np
    F=[f for f in range(0,COUNT,24) if (PNG/f'{f:04d}.png').exists()]; im=[]
    if not F: stop('nothing is graded yet')
    for f in F: q=cv2.resize(cv2.imread(str(PNG/f'{f:04d}.png')),(640,360),interpolation=cv2.INTER_AREA); cv2.putText(q,f'{f}  {f/30:.1f} s',(10,24),0,.65,(255,255,255),2); im.append(q)
    im+=[im[0]*0]*(-len(im)%5); out=OUT/'sheet.jpg'; OUT.mkdir(exist_ok=True); cv2.imwrite(str(out),np.vstack([np.hstack(im[i:i+5]) for i in range(0,len(im),5)]),[1,90]); print(len(F),'frames in',out)
if __name__=='__main__':
    a=sys.argv[1:]; do=dict(render=render,grade=grade,film=film,louder=louder,check=check,sheet=sheet)
    if not a or a[0] not in do: sys.exit(__doc__)
    sys.exit(1 if do[a[0]](*a[1:]) is False else 0)
