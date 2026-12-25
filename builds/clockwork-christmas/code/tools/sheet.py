"""python tools/sheet.py DIR A-B[,C-D] [STEP] [COLS] [OUT]: a contact sheet of graded frames that are here."""
import sys, cv2, numpy as np
from pathlib import Path
d, rng = Path(sys.argv[1]), sys.argv[2]; st = int(sys.argv[3]) if len(sys.argv) > 3 else 1; co = int(sys.argv[4]) if len(sys.argv) > 4 else 5; out = sys.argv[5] if len(sys.argv) > 5 else 'work/s.jpg'
F = [f for r in rng.split(',') for f in range(int(r.split('-')[0]), int(r.split('-')[-1]) + 1) if f % st == 0 and (d / f'{f:04d}.png').exists()]; w = 1920 // co; h = w * 9 // 16
T = [cv2.putText(cv2.resize(cv2.imread(str(d / f'{f:04d}.png')), (w, h), interpolation=cv2.INTER_AREA), str(f), (6, h - 8), 0, .55, (255, 255, 255), 2) for f in F]
while len(T) % co: T.append(np.zeros((h, w, 3), np.uint8))
print(len(F), 'frames'); cv2.imwrite(out, np.vstack([np.hstack(T[i:i + co]) for i in range(0, len(T), co)]), [1, 86])
