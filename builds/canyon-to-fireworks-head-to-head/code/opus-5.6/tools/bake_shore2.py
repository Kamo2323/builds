# second channel for the 1 m map: distance to dry land, metres x4. Run after bake_canyon.py (reads its height map again at 1 m)
import numpy as np, re, sys
from scipy import ndimage as N
src = open('tools/bake_canyon2.py').read(); a = src.index('# ---- film grid'); b = src.index('gx=x0+(np.arange(nx)')
pre = src[:a].split("np.save('assets/dem/H.npy'")[0]; ns = {}; exec(pre + src[a:b] + "\nsamp=lambda a,xx,zz:N.map_coordinates(a,[(R0-xx/S),(zz/S+C0)],order=1,mode='nearest')\nX2,Z2=np.meshgrid(np.arange(x0,x1,1.)+.5,np.arange(z0,z1,1.)+.5,indexing='xy'); h1=samp(Hf,-X2,Z2); det=np.clip(h1-N.gaussian_filter(h1,4),-3,3)", ns)
h, det = ns['h1'], ns['det']; d = N.distance_transform_edt(h < .1); d = N.gaussian_filter(d, .8); o = np.stack([np.clip(det / 6 + .5, 0, 1) * 255, np.clip(d * 4, 0, 255)], -1).astype('u1'); o.tofile('assets/canyon2_det.bin'); print(o.shape, 'water', (h < .1).mean(), 'max river distance', d[1400:].max())
from PIL import Image; Image.fromarray(np.transpose(o[..., 1])).resize((1024, 704)).save('t2/shore.png')
