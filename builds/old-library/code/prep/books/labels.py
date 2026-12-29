"""Makes assets_books/labels.jpg: 96 shelf labels from the project's own photographed papers and ink."""
import sys,cv2,numpy as np; sys.path.insert(0,'.'); cv2.setNumThreads(1)
import shelfmarks
rows=[]
for r in range(8):
    row=[]
    for c in range(12):
        t,_=shelfmarks.make(4000+r*12+c); row.append(cv2.resize(t,(144,152),interpolation=cv2.INTER_AREA))
    rows.append(cv2.hconcat(row))
im=cv2.vconcat(rows); cv2.imwrite('assets_books/labels.jpg',im,[1,92]); cv2.imwrite('work/books/labels_small.jpg',cv2.resize(im,None,fx=.5,fy=.5)); print(im.shape)
