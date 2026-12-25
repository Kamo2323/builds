import cv2 as cv
import numpy as np
from assemble import final,work,sp
import playback
playback.movie=final
playback.audio_check()
joins=[514,549,899]
samples={}
N=1920*1080
def measure(a,b):
    return [cv.mean(cv.absdiff(a,b))[0],cv.mean(b)[0]-cv.mean(a)[0]]
frames=[]
cmd=['ffmpeg','-nostdin','-v','error','-xerror','-i',str(final),'-an','-pix_fmt','yuv420p','-f','rawvideo','pipe:1']
with sp.Popen(cmd,stdout=sp.PIPE) as p:
    for i in range(900):
        buf=np.frombuffer(p.stdout.read(N*3//2),dtype=np.uint8)
        y,u,v=buf[:N].reshape(1080,1920),buf[N:N+N//4].reshape(540,960),buf[N+N//4:].reshape(540,960)
        if any((i-j)%900 in [899,0,1,2] for j in joins):
            samples[i]=(y,u,v)
        if i==0:first=y
        else:frames.append(measure(prev,y))
        prev=y
    frames.append(measure(prev,first))
    assert not p.stdout.read(1) and p.wait()==0
m=np.array(frames)
print('Minimum mean absolute luma change',m[:,0].min(),m[:,0].argmin())
assert m[:,0].min()>0.26
np.savetxt(work/'final-deltas.csv',m,delimiter=',')
rows=[]
for j in joins:
    row=[]
    for k in range(j-1,j+3):
        i=k%900
        y,u,v=samples[i]
        if k<=j+1:
            nxt=samples[(i+1)%900]
            print(i,'Y MAD and signed Y U V change',np.round([m[i,0],*[measure(a,b)[1] for a,b in zip(samples[i],nxt)]],4),'flow',playback.flow(y,nxt[0]))
        bgr=cv.cvtColor(np.concatenate([y.ravel(),u.ravel(),v.ravel()]).reshape(1620,1920),cv.COLOR_YUV2BGR_I420)
        thumb=cv.resize(bgr,(432,243),interpolation=cv.INTER_AREA)
        cv.putText(thumb,str(i),(6,23),0,.64,(255,255,255),2)
        row.append(thumb)
    rows.append(np.hstack(row))
cv.imwrite(str(work/'final-seams.png'),np.vstack(rows))
