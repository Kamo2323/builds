"""System Python: baked PNG -> delivery JPG. args: rifle|arms ..."""
import sys, os
from PIL import Image
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')); O = R+'/src-assets/rifle/textures/'; os.makedirs(O, exist_ok=True)
for w in sys.argv[1:]:
    for a, b, q in (('BASE', 'basecolor', 92), ('ORM', 'orm', 92), ('NRM', 'normal', 95)):
        im = Image.open(R+'/temp/rifle/bake_%s_%s.png' % (w, a)).convert('RGB'); im.save(O+'%s_%s.jpg' % (w, b), quality=q, subsampling=0 if b != 'basecolor' else 1, optimize=True); print(w, b, im.size, round(os.path.getsize(O+'%s_%s.jpg' % (w, b))/1e6, 2), 'MB')
