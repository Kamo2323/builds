"""Compares two linear EXR frames in the graded range.  python tools/same.py A.exr B.exr"""
import sys, os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, numpy as np; sys.path.insert(0, 'src'); from post import read, tone
a, b = (tone(read(p)) * 255 for p in sys.argv[1:3]); d = np.abs(a - b).max(2); print('mean difference', round(float(np.abs(a - b).mean()), 3), 'of 255, 99.9 percent below', round(float(np.percentile(d, 99.9)), 1), 'largest', round(float(d.max()), 1), 'mean levels', a.mean().round(3), b.mean().round(3)); g = cv2.GaussianBlur(a - b, (0, 0), 8); print('largest difference of a 16 pixel area', np.abs(g).max().round(2))
