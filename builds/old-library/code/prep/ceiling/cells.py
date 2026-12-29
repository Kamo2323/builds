"""Step 1. Cut the Austrian ceiling photo (Met 471063, CC0) into 15 panels and its battens, straighten them, take the light out.
Writes cells.npz with linear light colours."""
import cv2,numpy as np
cv2.setNumThreads(1)
N=[[(93,109),(773,111),(1398,117),(2066,131)],[(98,675),(766,686),(1398,695),(2052,704)],[(99,1247),(751,1247),(1394,1253),(2057,1271)],
   [(103,1787),(763,1813),(1393,1820),(2055,1836)],[(111,2393),(756,2400),(1384,2402),(2055,2398)],[(113,2868),(763,2884),(1377,2886),(2061,2865)]]
W,H,M=640,552,40      # crossing to crossing, plus a margin
def lin(a): a=a.astype(np.float32)/255; return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def srgb(a): a=np.clip(a,0,1); return np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
def run():
    im=lin(cv2.imread('../../downloads/ceiling/met_471063_0.jpg')[:,:,::-1])
    # The light: fit a smooth plane to the brown ground of all panels, in log light per channel.
    small=cv2.resize(im,None,fx=.1,fy=.1,interpolation=cv2.INTER_AREA); h,w=small.shape[:2]
    yy,xx=np.mgrid[0:h,0:w]; u,v=xx/w*2-1,yy/h*2-1
    L=np.log(small+1e-4); red=(L[...,0]-L[...,1]); lum=small@[.2126,.7152,.0722]
    ok=(red>.35)&(red<1.1)&(lum>.02)&(lum<.16)&(abs(u)<.90)&(abs(v)<.93)
    A=np.stack([np.ones_like(u),u,v,u*u,v*v,u*v],-1); C=[]
    for c in range(3): C.append(np.linalg.lstsq(A[ok],L[...,c][ok],rcond=None)[0])
    print('ground share',ok.mean().round(2),'fit',np.round(C,2).tolist())
    H0,W0=im.shape[:2]; yy,xx=np.mgrid[0:H0,0:W0].astype(np.float32); u,v=xx/W0*2-1,yy/H0*2-1
    for c in range(3): im[...,c]/=np.exp(C[c][1]*u+C[c][2]*v+C[c][3]*u*u+C[c][4]*v*v+C[c][5]*u*v)
    out=[]
    for r in range(5):
        for c in range(3):
            q=np.float32([N[r][c],N[r][c+1],N[r+1][c+1],N[r+1][c]]); d=np.float32([(M,M),(M+W,M),(M+W,M+H),(M,M+H)])
            out.append(cv2.warpPerspective(im,cv2.getPerspectiveTransform(q,d),(W+2*M,H+2*M),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE))
    out=np.stack(out).astype(np.float16); np.savez('cells.npz',cells=out); return out
if __name__=='__main__':
    c=run(); s=[cv2.resize((srgb(x.astype(np.float32))*255).astype(np.uint8)[:,:,::-1],(360,316),interpolation=cv2.INTER_AREA) for x in c]
    cv2.imwrite('cells.jpg',np.vstack([np.hstack(s[i:i+3]) for i in range(0,15,3)]),[1,88])
