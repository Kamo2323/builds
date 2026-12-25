"""Review the delivered file via a paced local decode, timeline checks, and frame grids."""
import json
from pathlib import Path
import subprocess as sp
import time
import numpy as np
import cv2
from scipy.io import wavfile
from scipy.signal import correlate
from pipeline import tool,verify_movie

cv2.setNumThreads(2)
movie=Path("out/astra-cbc-preview.mp4")
def audio_check():
    data=sp.check_output([tool("ffmpeg"),"-v","error","-i",str(movie),"-map","0:a:0","-ar","48000",
                          "-ac","2","-c:a","pcm_f32le","-f","f32le","pipe:1"])
    audio=np.frombuffer(data,dtype="<f4").reshape(-1,2)
    rate,src=wavfile.read("out/astra-cbc-score.wav")
    src=src.astype(np.float32)/32768
    assert rate==48000 and len(audio)>=len(src)
    audio=audio[:len(src)]
    lags=[]
    for i in range(30):
        a,b=[w[i*rate:(i+1)*rate].mean(axis=1) for w in (audio,src)]
        lags.append(int(np.argmax(correlate(a,b,method="fft")))-len(b)+1)
    print("Audio sync lags in samples",lags)
    print("Stereo correlation",round(float(np.corrcoef(src.ravel(),audio.ravel())[0,1]),6),
          "boundary delta",audio[0]-audio[-1],"peak",np.abs(audio).max())
    assert max(map(abs,lags))<32

def flow(prev,nxt):
    corners=cv2.goodFeaturesToTrack(prev,maxCorners=300,qualityLevel=.01,minDistance=9)
    q,status,_=cv2.calcOpticalFlowPyrLK(prev,nxt,corners,None,winSize=(21,21),maxLevel=3)
    p2,back,_=cv2.calcOpticalFlowPyrLK(nxt,prev,q,None,winSize=(21,21),maxLevel=3)
    good=(status.ravel()>0)&(back.ravel()>0)&(np.linalg.norm((p2-corners)[:,0,:],axis=1)<1)
    d=np.linalg.norm((q-corners)[:,0,:],axis=1)[good]
    return (np.median(d),np.percentile(d,90),len(d)) if len(d) else (np.nan,np.nan,0)

def main():
    report=verify_movie(movie,900,True)
    Path("work/streams.json").write_text(json.dumps(report,indent=2))
    timestamps=json.loads(sp.check_output([tool("ffprobe"),"-v","error","-select_streams","v",
       "-show_entries","frame=pts","-of","json",str(movie)]))["frames"]
    assert [int(f["pts"]) for f in timestamps]==list(range(0,900000,1000))
    print("PTS complete",len(timestamps),report["streams"][1]["bit_rate"],flush=True)
    audio_check()
    # Read the complete H.264 video at its presentation pace and decode audio alongside it.
    cmd=[tool("ffmpeg"),"-v","error","-xerror","-re","-i",str(movie),"-map","0:v:0","-f","rawvideo",
         "-pix_fmt","bgr24","pipe:1","-map","0:a:0","-f","null","-"]
    begin=time.monotonic()
    tiles=np.zeros((9*108,10*192,3),np.uint8)
    records=[]; pairs=[]; unique=[]
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        for i in range(900):
            pic=np.frombuffer(proc.stdout.read(640*360*3),np.uint8).reshape((360,640,3))
            grey=cv2.cvtColor(pic,cv2.COLOR_BGR2GRAY)
            if i%2:
                pairs.append(cv2.absdiff(grey,unique[-1]).mean())
                continue
            unique.append(grey)
            n=i//2
            y=(n%90//10)*108;x=n%10*192
            tile=cv2.resize(pic,(192,108),interpolation=cv2.INTER_AREA)
            cv2.putText(tile,str(i),(3,12),cv2.FONT_HERSHEY_SIMPLEX,.36,(0,0,0),2)
            cv2.putText(tile,str(i),(3,12),cv2.FONT_HERSHEY_SIMPLEX,.36,(255,255,255),1)
            tiles[y:y+108,x:x+192]=tile
            if n%90==89:
                cv2.imwrite(f"work/played{n//90}.jpg",tiles,[cv2.IMWRITE_JPEG_QUALITY,94])
            if i in (0,2,188,198,200,248,254,256,266,326,342,350,400,434,448,454,460,464,468,480,
                      540,602,620,646,672,708,720,736,746,758,764,772,782,794,820,860,888,896,898):
                cv2.imwrite(f"work/played-f{i:04d}.png",pic)
        assert not proc.stdout.read() and proc.wait()==0
    print("Playback elapsed",round(time.monotonic()-begin,3),flush=True)
    for i,prev in enumerate(unique):
        nxt=unique[(i+1)%450]
        records.append([i*2,prev.mean(),cv2.Laplacian(prev,cv2.CV_32F).std(),
                        pairs[i],cv2.absdiff(prev,nxt).mean(),*flow(prev,nxt)])
    v=np.asarray(records)
    np.savetxt("work/cadence.csv",v,delimiter=",",fmt="%.5f",
      header="frame,luma,laplace_sd,hold_absdiff,next_absdiff,flow_median,flow_p90,tracks")
    print("Held pair delta mean/max",np.mean(pairs),np.max(pairs),"next unique mean/min",v[:,4].mean(),v[:,4].min())
    print("Seam",v[[-3,-2,-1,0,1]].round(3))
    print("Fastest valid median pixel shifts",v[(v[:,7]>50)][np.argsort(v[v[:,7]>50,5])[-8:]].round(3))
    print("Frames with the biggest changes",v[np.argsort(v[:,4])[-10:]].round(3))
    print("Nearest focus",v[224:238].round(2))
    assert np.mean(pairs)<1 and np.median(pairs)<v[:,4].min()
if __name__=="__main__":main()
