import os
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import OpenEXR,cv2 as cv,numpy as np,sys
from pathlib import Path
cv.setNumThreads(3)
def grade(A):
    h,w=A.shape[:2]
    A=np.maximum(A,0)
    blur=A.copy()
    B=np.maximum(A-.66,0)
    for i in range(1,8):
        B=cv.pyrDown(B)
        blur+=cv.resize(B,(w,h))*(.024+i*.007)
    Y,X=np.ogrid[-1:1:complex(h),-1:1:complex(w)]
    blur*=(1-.125*(X**2+Y**2))[:,:,None].astype('f')
    c=blur*.73
    c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14)
    c=np.power(c,1/2.2)
    return np.clip(c*255,0,255).astype('uint8')
if __name__=='__main__':
    for s in sys.argv[1:]:
        p=Path('work/test%04d.exr'%int(s))
        im=OpenEXR.File(str(p)).channels()['RGB'].pixels[:,:,::-1].astype('f')
        cv.imwrite(str(p.with_suffix('.png')),grade(im))

