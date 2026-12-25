"""python tools/hear.py : numbers and a spectrogram for temp/board.f32, because nobody here can listen"""
import json, numpy as np; from PIL import Image, ImageDraw; from scipy.signal import stft
a = np.fromfile('temp/board.f32', np.float32).reshape(-1, 2); L = json.load(open('temp/board.json')); sr = 48000; print('peak', np.abs(a).max().round(3), 'nan', int(np.isnan(a).sum()))
m = a.mean(1); f, t, Z = stft(m, sr, nperseg=2048, noverlap=1536); S = 20*np.log10(np.abs(Z)+1e-6); W = len(t); bins = np.geomspace(30, 16000, 256); idx = np.searchsorted(f, bins).clip(0, len(f)-1); I = S[idx][::-1]; I = ((I+90)/75).clip(0, 1); img = Image.fromarray((np.stack([I**.8, I**1.6, 1-(1-I)**1.5*.9-.1*(1-I)], -1).clip(0, 1)*255).astype(np.uint8))
print(f"{'sound':14s} {'peak':>5s} {'rms_dB':>7s} {'centroid':>8s} {'len_-40dB':>9s} {'low<120':>7s}")
for n, s, d in L:
    x = m[int(s*sr):int((s+d)*sr)]; e = np.abs(x); p = e.max(); env = np.sqrt(np.convolve(x*x, np.ones(480)/480, 'same')); on = np.where(env > env.max()*.01)[0]; sp = np.abs(np.fft.rfft(x))**2; fr = np.fft.rfftfreq(len(x), 1/sr); act = env > env.max()*.1
    print(f"{n:14s} {p:5.2f} {20*np.log10(np.sqrt((x[act]**2).mean())+1e-9):7.1f} {np.sqrt((sp*fr*fr).sum()/sp.sum()):8.0f} {(on[-1]-on[0])/sr:9.2f} {sp[fr<120].sum()/sp.sum():7.2f}")
rows = 3; w = W//rows+1; out = Image.new('RGB', (1900, rows*285)); 
for r in range(rows):
    c = img.crop((r*w, 0, (r+1)*w, 256)).resize((1900, 256)); out.paste(c, (0, r*285+26)); D = ImageDraw.Draw(out)
    for n, s, d in L:
        x = s*sr/512; 
        if r*w <= x < (r+1)*w: D.text(((x-r*w)/w*1900, r*285+6), n, fill='white'); D.line([((x-r*w)/w*1900, r*285+20), ((x-r*w)/w*1900, r*285+282)], fill=(90, 90, 90))
out.save('temp/board.png')
