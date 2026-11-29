"""Ses tasarimi: orman ambiyansi, kus sesleri, su, ruzgar, sinematik muzik, gecis efektleri ve anlatim karisimi.
Tamami yerel ve deterministik (tohumlu) sentez; dis kaynak ya da indirme yok.

Kullanim: python3 ortak/ses/ortam.py <film_klasoru> [--bas 0 --son 60]
Okur:  <film>/zamanlama.json, <film>/ses_plani.json, <film>/ses/anlatim/<id>.wav
Yazar: <film>/ses/karisim.wav (48 kHz stereo), karisim.m4a, katmanlar/*.wav
"""
import json, os, sys, subprocess
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
rng = np.random.default_rng(2026)


def zarf(n, pts):
    """pts: [(saniye, deger), ...] -> n ornek uzunlugunda dogrusal zarf"""
    t = np.arange(n) / SR
    xs, ys = zip(*pts)
    return np.interp(t, xs, ys)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'lowpass', fs=SR, output='sos'), x, axis=0)


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, 'highpass', fs=SR, output='sos'), x, axis=0)


def stereo(m, pan=0.0):
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    return np.stack([m * l, m * r], 1)


def reverb_ir(sure=2.8, sonum=3.0, tohum=1):
    g = np.random.default_rng(tohum)
    n = int(sure * SR)
    t = np.arange(n) / SR
    ir = g.standard_normal((n, 2)) * np.exp(-t * sonum)[:, None]
    ir = lp(ir, 6000)
    ir[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]
    return ir / np.sqrt(np.sum(ir ** 2) / 2)


def yanki(x, ir, islak=0.25):
    y = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], 1)
    return x * (1 - islak) + y * islak


# ----------------------------------------------------------------- katmanlar
def ruzgar(n, guc):
    w = np.cumsum(rng.standard_normal((n, 2)) * 0.02, 0)
    w = hp(w, 30)
    w = lp(w, 500)
    mod = 0.6 + 0.4 * np.sin(2 * np.pi * (np.arange(n) / SR * 0.11)[:, None] + np.array([0, 1.3]))
    out = w * mod
    return out / (np.abs(out).max() + 1e-9) * guc


def yaprak(n, guc):
    x = hp(rng.standard_normal((n, 2)), 2500)
    x = lp(x, 9000)
    # hisirti patlamalari
    gust = np.zeros(n)
    t = 0.0
    while t < n / SR:
        d = rng.uniform(0.6, 2.2)
        a = int(t * SR)
        b = min(n, a + int(d * SR))
        gust[a:b] += np.hanning(b - a) * rng.uniform(0.3, 1.0)
        t += rng.uniform(0.8, 2.8)
    gust = lp(gust[:, None], 8)[:, 0]
    return x * gust[:, None] * guc * 0.25


def su(n, guc):
    base = bp(rng.standard_normal((n, 2)), 250, 2600)
    base *= (0.7 + 0.3 * lp(np.abs(rng.standard_normal((n, 1))), 12))
    # cagildama: kisa sinus balonlari
    bub = np.zeros((n, 2))
    k = int(n / SR * 45)
    for _ in range(k):
        a = rng.integers(0, n - 4000)
        L = rng.integers(600, 2400)
        f0 = rng.uniform(500, 1800)
        tt = np.arange(L) / SR
        f = f0 * (1 + 2.5 * tt / (L / SR))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 40)
        p = rng.uniform(-0.8, 0.8)
        bub[a:a + L] += stereo(s, p) * rng.uniform(0.2, 0.6)
    out = base * 0.5 + bub * 0.35
    return out / (np.abs(out).max() + 1e-9) * guc


def kus(tur, sure_s, tohum):
    g = np.random.default_rng(tohum)
    n = int(sure_s * SR)
    out = np.zeros(n)
    t = 0
    if tur == 'civilti':
        # hizli inis-cikis notalari
        while t < n - 6000:
            L = int(g.uniform(0.04, 0.11) * SR)
            f0, f1 = g.uniform(3000, 5200), g.uniform(2400, 6500)
            tt = np.arange(L) / SR
            f = np.linspace(f0, f1, L) * (1 + 0.04 * np.sin(2 * np.pi * 60 * tt))
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * np.arange(L) / L) ** 2
            out[t:t + L] += s
            t += L + int(g.uniform(0.02, 0.09) * SR)
    elif tur == 'otus':
        # melodik iki-uc notali islik
        notalar = g.choice([2200, 2600, 2900, 3300, 3700], size=g.integers(3, 6))
        for f0 in notalar:
            L = int(g.uniform(0.12, 0.28) * SR)
            if t + L >= n:
                break
            tt = np.arange(L) / SR
            f = f0 * (1 + 0.08 * np.sin(2 * np.pi * 7 * tt)) * np.linspace(1, g.uniform(0.9, 1.15), L)
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.25 * np.sin(4 * np.pi * np.cumsum(f) / SR)
            out[t:t + L] += s * np.sin(np.pi * np.arange(L) / L) ** 1.5
            t += L + int(g.uniform(0.03, 0.08) * SR)
    elif tur == 'tril':
        L = int(sure_s * SR * 0.9)
        tt = np.arange(L) / SR
        f = 4200 + 600 * np.sin(2 * np.pi * 22 * tt)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 18 * tt)))
        out[:L] += s * np.sin(np.pi * np.arange(L) / L)
    return hp(out[:, None], 1500)[:, 0]


def kuslar(n, olaylar, guc):
    out = np.zeros((n, 2))
    for i, (t, tur, sure_s, pan, ses) in enumerate(olaylar):
        s = kus(tur, sure_s, 100 + i)
        a = int(t * SR)
        b = min(n, a + len(s))
        if a >= n:
            continue
        out[a:b] += stereo(s[: b - a], pan) * ses
    return out * guc


def piyano_nota(f, sure_s, hiz=1.0):
    L = int(sure_s * SR)
    t = np.arange(L) / SR
    s = np.zeros(L)
    for k, a in ((1, 1.0), (2, 0.45), (3, 0.2), (4, 0.12), (5, 0.06)):
        s += a * np.sin(2 * np.pi * f * k * t * (1 + 0.0007 * k * k)) * np.exp(-t * (1.1 + 0.9 * k) * hiz)
    s *= np.minimum(1, t / 0.004)
    return s


def pad_akor(fs, sure_s):
    L = int(sure_s * SR)
    t = np.arange(L) / SR
    s = np.zeros((L, 2))
    for i, f in enumerate(fs):
        for d, pan in ((-0.004, -0.6), (0.0, 0.0), (0.005, 0.6)):
            ph = rng.uniform(0, 6.28)
            w = signal.sawtooth(2 * np.pi * f * (1 + d) * t + ph) * 0.5 + np.sin(2 * np.pi * f * (1 + d) * t + ph) * 0.5
            s += stereo(w, pan) / (len(fs) * 3)
    s = lp(s, 1400)
    env = np.minimum(1, t / 1.6) * np.minimum(1, (sure_s - t) / 1.6)
    return s * env[:, None]


NOTA = {'C3': 130.81, 'D3': 146.83, 'E3': 164.81, 'F3': 174.61, 'G3': 196.0, 'A3': 220.0, 'B3': 246.94,
        'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'F4': 349.23, 'G4': 392.0, 'A4': 440.0, 'B4': 493.88,
        'C5': 523.25, 'D5': 587.33, 'E5': 659.25, 'G5': 783.99, 'A5': 880.0}


def muzik(n, plan):
    """plan: {'tempo':.., 'akorlar': [[bas, sure, [notalar], [arpej]]], 'ruh': zarf noktalari}"""
    out = np.zeros((n, 2))
    for bas, sure_s, akor, arpej in plan['akorlar']:
        a = int(bas * SR)
        p = pad_akor([NOTA[x] * 0.5 for x in akor], sure_s + 1.5)
        b = min(n, a + len(p))
        out[a:b] += p[: b - a] * 0.55
        if arpej:
            adim = sure_s / len(arpej)
            for i, nt in enumerate(arpej):
                if nt is None:
                    continue
                s = piyano_nota(NOTA[nt], 3.0)
                aa = int((bas + i * adim) * SR)
                bb = min(n, aa + len(s))
                if aa < n:
                    out[aa:bb] += stereo(s[: bb - aa], 0.25 * np.sin(i * 1.7)) * 0.16
    out = yanki(out, reverb_ir(3.2, 2.2, 7), 0.42)
    return out * zarf(n, plan['seviye'])[:, None]


def whoosh(sure_s=1.2, yon=1):
    L = int(sure_s * SR)
    t = np.arange(L) / SR
    x = rng.standard_normal((L, 2))
    fc = 300 + 3500 * (t / sure_s if yon > 0 else 1 - t / sure_s)
    y = np.zeros_like(x)
    # zamanla degisen bant: bloklar halinde filtrele
    B = 2048
    for i in range(0, L, B):
        f = fc[i]
        y[i:i + B] = bp(x[i:i + B], max(80, f * 0.5), min(20000, f * 1.6), 1)
    env = np.sin(np.pi * t / sure_s) ** 2
    return y * env[:, None] * 0.6


def parilti(sure_s=1.6):
    out = np.zeros((int(sure_s * SR) + SR, 2))
    for i, nt in enumerate(['E5', 'G5', 'A5', 'C5', 'E5']):
        s = piyano_nota(NOTA[nt] * 2, 1.5, 1.6) * 0.35
        a = int(i * 0.09 * SR)
        out[a:a + len(s)] += stereo(s, -0.5 + i * 0.25)
    return yanki(out, reverb_ir(2.0, 3.0, 9), 0.5)


def ekle(hedef, kaynak, t):
    a = int(t * SR)
    if a >= len(hedef):
        return
    b = min(len(hedef), a + len(kaynak))
    hedef[a:b] += kaynak[: b - a]


def lufs_olc(x):
    import pyloudnorm as pyln
    return pyln.Meter(SR).integrated_loudness(x)


def main():
    film = sys.argv[1]
    zam = json.load(open(os.path.join(film, 'zamanlama.json'), encoding='utf-8'))
    plan = json.load(open(os.path.join(film, 'ses_plani.json'), encoding='utf-8'))
    T = zam['sure']
    n = int(T * SR)
    kat = os.path.join(film, 'ses', 'katmanlar')
    os.makedirs(kat, exist_ok=True)

    amb = ruzgar(n, 0.5) * zarf(n, plan['ruzgar'])[:, None]
    amb += yaprak(n, 0.6) * zarf(n, plan['yaprak'])[:, None]
    amb += su(n, 0.55) * zarf(n, plan['su'])[:, None]
    amb += kuslar(n, plan['kuslar'], 0.22) * zarf(n, plan['kus_seviye'])[:, None]
    mz = muzik(n, plan['muzik'])
    efekt = np.zeros((n, 2))
    for t, tur in plan['efektler']:
        ekle(efekt, whoosh(1.3, 1) * 0.5 if tur == 'whoosh' else parilti() * 0.6, t)

    # anlatim
    anl = np.zeros((n, 2))
    konus = np.zeros(n)
    for a in zam['anlatim']:
        y, sr = sf.read(os.path.join(film, 'ses', 'anlatim', a['id'] + '.wav'), dtype='float32')
        if sr != SR:
            y = signal.resample_poly(y, SR, sr)
        if y.ndim > 1:
            y = y.mean(1)
        ekle(anl, stereo(y, 0.0) * 1.0, a['bas'])
        i0 = int(a['bas'] * SR)
        konus[i0:i0 + len(y)] = 1
    # muzik/ambiyans anlatim sirasinda kisilir (ducking), yumusak gecis
    duck = lp(konus[:, None], 3)[:, 0]
    duck = np.clip(duck, 0, 1)
    mz *= (1 - 0.45 * duck)[:, None]
    amb *= (1 - 0.3 * duck)[:, None]

    for ad, x in (('ambiyans', amb), ('muzik', mz), ('efekt', efekt), ('anlatim', anl)):
        sf.write(os.path.join(kat, ad + '.wav'), x.astype(np.float32), SR)
    mix = anl * 1.0 + mz * 0.8 + amb * 0.42 + efekt * 0.5
    # basta/sonda yumusak giris-cikis
    mix *= zarf(n, [(0, 0), (0.6, 1), (T - 1.2, 1), (T, 0)])[:, None]
    tepe = np.abs(mix).max()
    if tepe > 0.95:
        mix *= 0.95 / tepe
    out = os.path.join(film, 'ses', 'karisim.wav')
    sf.write(out, mix.astype(np.float32), SR)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', out, '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11',
                    '-ar', '48000', '-c:a', 'aac', '-b:a', '256k', os.path.join(film, 'ses', 'karisim.m4a')], check=True)
    print('karisim:', out, f'{T} sn')


if __name__ == '__main__':
    main()
