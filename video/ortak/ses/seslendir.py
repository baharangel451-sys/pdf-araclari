"""Yerel Turkce seslendirme: Piper (sherpa-onnx) + referans sese gore perde/tini uyarlama.
ElevenLabs ya da internet kullanmaz. Model klasoru: video/ortak/modeller (git'e girmez).

Kullanim:
  python3 ortak/ses/seslendir.py <satirlar.json> <cikti_klasoru>
satirlar.json: {"ses": {...ayarlar...}, "satirlar": [{"id": "s1", "metin": "..."}]}
Ayarlar: model, hiz (length_scale), uzat (sure carpani), perde_hz (hedef ortanca F0), formant, aralik (perde araligi carpani)
"""
import json, os, sys, subprocess
import numpy as np, soundfile as sf, parselmouth
from parselmouth.praat import call
import sherpa_onnx

KOK = os.path.dirname(os.path.abspath(__file__))
MODELLER = os.path.join(KOK, '..', 'modeller')


def tts(model, metin, hiz, cikti):
    d = os.path.join(MODELLER, 'vits-piper-' + model)
    cfg = sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
        vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=f'{d}/{model}.onnx', tokens=f'{d}/tokens.txt',
                                                   data_dir=f'{d}/espeak-ng-data', length_scale=hiz,
                                                   noise_scale=0.6, noise_scale_w=0.75), num_threads=4))
    a = sherpa_onnx.OfflineTts(cfg).generate(metin, sid=0, speed=1.0 / hiz)
    sf.write(cikti, np.asarray(a.samples, dtype=np.float32), a.sample_rate)


def uyarla(girdi, cikti, perde_hz, formant, aralik, uzat=1.0):
    s = parselmouth.Sound(girdi)
    out = call(s, 'Change gender', 70, 500, formant, perde_hz, aralik, uzat)
    out.scale_peak(0.89)
    out.save(cikti, 'WAV')


def cila(girdi, cikti):
    # sicak, net anlatim: alcak kesme, hafif govde, kompresyon, cok hafif oda, -16 LUFS
    f = ('highpass=f=70,equalizer=f=180:t=q:w=1:g=2.5,equalizer=f=3200:t=q:w=1.2:g=2,'
         'equalizer=f=7000:t=q:w=1:g=-2,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,'
         'aecho=0.85:0.25:22|37:0.07|0.05,loudnorm=I=-16:TP=-1.5:LRA=7')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', girdi, '-af', f, '-ar', '48000', '-ac', '1', cikti], check=True)


def main():
    cfg = json.load(open(sys.argv[1], encoding='utf-8'))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    ses = cfg['ses']
    sure = {}
    for s in cfg['satirlar']:
        ham, uy, son = (os.path.join(out, f"{s['id']}_{k}.wav") for k in ('ham', 'uy', 'son'))
        tts(ses['model'], s['metin'], s.get('hiz', ses['hiz']), ham)
        uyarla(ham, uy, ses['perde_hz'], ses['formant'], ses['aralik'], s.get('uzat', ses.get('uzat', 1.0)))
        cila(uy, os.path.join(out, f"{s['id']}.wav"))
        os.remove(ham); os.remove(uy)
        d = sf.info(os.path.join(out, f"{s['id']}.wav")).duration
        sure[s['id']] = round(d, 3)
        print(f"{s['id']}: {d:.2f} sn  {s['metin']}")
    json.dump(sure, open(os.path.join(out, 'sureler.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
