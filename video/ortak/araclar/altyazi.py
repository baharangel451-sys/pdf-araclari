"""Anlatim metni + zamanlamadan SRT altyazi uretir (satir basina en fazla ~42 karakter, en fazla 2 satir).
Uzun cumleler noktalama isaretlerinden bolunur; her parca sesteki konusma suresiyle orantili gosterilir.
Kullanim: python3 ortak/araclar/altyazi.py <film_klasoru> [cikti.srt] [--bas s --son s]
"""
import json, os, re, sys
import soundfile as sf

film = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else os.path.join(film, 'altyazi.srt')
def arg(k, v):
    return float(sys.argv[sys.argv.index('--' + k) + 1]) if '--' + k in sys.argv else v
bas_k, son_k = arg('bas', 0), arg('son', 1e9)
zam = json.load(open(os.path.join(film, 'zamanlama.json'), encoding='utf-8'))
metin = {s['id']: s['metin'] for s in json.load(open(os.path.join(film, 'anlatim.json'), encoding='utf-8'))['satirlar']}


def iki_satir(s, w=42):
    if len(s) <= w:
        return s
    kel = s.split()
    best, bi = 1e9, 1
    for i in range(1, len(kel)):
        a, b = ' '.join(kel[:i]), ' '.join(kel[i:])
        if max(len(a), len(b)) < best:
            best, bi = max(len(a), len(b)), i
    return ' '.join(kel[:bi]) + '\n' + ' '.join(kel[bi:])


def parcala(s):
    # cumle sonlarindan bol; 84 karakteri asan parcayi virgulden bol
    p = [x.strip() for x in re.split(r'(?<=[.!?:])\s+', s) if x.strip()]
    out = []
    for x in p:
        if len(x) > 84 and ',' in x:
            y = x.split(', ')
            out += [z + (',' if i < len(y) - 1 else '') for i, z in enumerate(y)]
        else:
            out.append(x)
    return out


def ts(t):
    t = max(0, t)
    h, m = int(t // 3600), int(t % 3600 // 60)
    s = t % 60
    return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}'


bloklar = []
for a in zam['anlatim']:
    d = sf.info(os.path.join(film, 'ses', 'anlatim', a['id'] + '.wav')).duration
    parts = parcala(metin[a['id']])
    toplam = sum(len(p) for p in parts)
    t = a['bas']
    for p in parts:
        dd = d * len(p) / toplam
        bloklar.append((t, t + dd, p))
        t += dd
with open(out, 'w', encoding='utf-8') as f:
    i = 0
    for k, (a, b, p) in enumerate(bloklar):
        if b <= bas_k or a >= son_k:
            continue
        i += 1
        sonraki = bloklar[k + 1][0] - 0.04 if k + 1 < len(bloklar) else 1e9
        b = min(b + 0.25, sonraki, son_k)
        f.write(f'{i}\n{ts(a - bas_k)} --> {ts(b - bas_k)}\n{iki_satir(p)}\n\n')
print(out, i, 'blok')
