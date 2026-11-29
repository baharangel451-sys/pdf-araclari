"""Anlatim sesinden kare basina agiz izi (dudak senkronu) uretir.
a: aciklik (RMS zarfi), o: yuvarlaklik (dusuk spektral agirlik merkezi), e: genislik (yuksek merkez).
Kullanim: python3 ortak/ses/agiz_izi.py <ses.wav> <cikti.json> [fps]
"""
import sys, json
import numpy as np, soundfile as sf

a, sr = sf.read(sys.argv[1], dtype='float32')
if a.ndim > 1:
    a = a.mean(1)
fps = int(sys.argv[3]) if len(sys.argv) > 3 else 30
hop = sr // fps
win = hop * 2
N = int(np.ceil(len(a) / hop))
rms, cen = [], []
w = np.hanning(win)
for i in range(N):
    seg = a[i * hop: i * hop + win]
    if len(seg) < win:
        seg = np.pad(seg, (0, win - len(seg)))
    rms.append(np.sqrt(np.mean(seg ** 2)))
    sp = np.abs(np.fft.rfft(seg * w))
    f = np.fft.rfftfreq(win, 1 / sr)
    band = (f > 150) & (f < 5000)
    cen.append(np.sum(f[band] * sp[band]) / (np.sum(sp[band]) + 1e-9))
rms = np.array(rms)
cen = np.array(cen)
ref = np.percentile(rms[rms > 1e-4], 92) if np.any(rms > 1e-4) else 1
ac = np.clip((rms / ref) ** 0.8, 0, 1)
ac[ac < 0.08] = 0
# yumusatma (atak hizli, birakma yavas) + bir kare one alma (goruntu sesten biraz once acilir)
sm = np.zeros_like(ac)
for i in range(N):
    p = sm[i - 1] if i else 0
    sm[i] = p + (ac[i] - p) * (0.75 if ac[i] > p else 0.45)
sm = np.concatenate([sm[1:], [0]])
cn = np.clip((cen - 900) / 1600, 0, 1)
iz = [{'a': round(float(sm[i]), 3), 'o': round(float(sm[i] * (1 - cn[i]) * 0.8), 3), 'e': round(float(sm[i] * cn[i] * 0.6), 3)} for i in range(N)]
json.dump(iz, open(sys.argv[2], 'w'))
print(sys.argv[2], N, 'kare')
