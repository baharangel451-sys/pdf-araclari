# MEB Fen Bilimleri 3B eğitim videoları

Blender (bpy) ile üretilen varlıklar + Three.js sahneleri + başsız Chromium'da deterministik kare işleme + FFmpeg.
Ses tamamen yerel: Piper Türkçe ses modeli (sherpa-onnx) + Praat ile ton uyarlama, numpy/scipy ile ses tasarımı.
ElevenLabs ya da başka bir bulut hizmeti kullanılmaz.

## Yapı

```
video/
  ortak/                      her videoda yeniden kullanılan parçalar
    blender/mr_konak.py       Mr. Konak karakteri: metaball model, iskelet, göz/kapak/kaş kemikleri, ağız şekil anahtarları
    blender/orman.py          orman varlık kütüphanesi: ağaçlar, çam, çalı, çiçek, mantar, kaya, kütük, eğrelti, kuş, arı, balık, geyik, kelebek
    varliklar/*.glb           Blender çıktıları (yeniden üretilebilir)
    motor/zaman.js            deterministik zaman çizelgesi: iz(), easing, gürültü, tohumlu rastgele
    motor/karakter.js         iskelet denetleyicisi + poz kütüphanesi (duruş, nefes, yürüyüş, işaret, konuşma jesti, şaşırma, düşünme, göz kırpma, dudak senkronu)
    motor/dunya.js            işleyici, gökyüzü, güneş/gölge, alan derinliği, bloom, renk düzenleme
    motor/doga.js             arazi, nehir, örnekli bitki örtüsü + rüzgâr, ışık huzmeleri, toz, hayvan yardımcıları
    ses/seslendir.py          yerel Türkçe seslendirme (anlatim.json -> wav)
    ses/agiz_izi.py           sesten kare başına ağız izi (dudak senkronu)
    ses/ortam.py              ambiyans, kuşlar, su, rüzgâr, müzik, geçiş efektleri, ducking ve karışım
    araclar/isle.mjs          kare kare işleme -> MP4 (FFmpeg)
    araclar/kare-al.mjs       tek kare denetimi
    araclar/altyazi.py        SRT üretimi
    araclar/birlestir.sh      görüntü + ses + yakılı altyazı
    modeller/                 Piper ses modelleri (git dışı, aşağıya bakın)
  fb-6-7-1-biyocesitlilik/    bu video
    zamanlama.json            sahne sınırları ve anlatım başlangıç zamanları (tek doğru kaynak)
    anlatim.json              anlatım metni + ses ayarları
    ses_plani.json            ambiyans/kuş/müzik/efekt planı
    film.js                   sahneler (kur + kare(t))
    index.html                oynatıcı (?isle=1 işleme kipi, ?olcek=0.5 hızlı önizleme)
```

## Kurulum

```bash
cd video
npm install                          # three
pip install bpy sherpa-onnx==1.13.8 praat-parselmouth soundfile scipy numpy
```

Ses modelleri (GitHub sürümlerinden, internetle bir kez):

```bash
mkdir -p ortak/modeller && cd ortak/modeller
curl -LO https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-tr_TR-fahrettin-medium.tar.bz2
tar xjf vits-piper-tr_TR-fahrettin-medium.tar.bz2
```

Playwright ve Chromium sistemde kurulu olmalı (`node_modules/playwright` bağlantısı).

## Üretim sırası

```bash
python3 ortak/blender/mr_konak.py ortak/varliklar/mr_konak.glb
python3 ortak/blender/orman.py ortak/varliklar/orman.glb
python3 ortak/ses/seslendir.py fb-6-7-1-biyocesitlilik/anlatim.json fb-6-7-1-biyocesitlilik/ses/anlatim
for f in fb-6-7-1-biyocesitlilik/ses/anlatim/*.wav; do python3 ortak/ses/agiz_izi.py "$f" "${f%.wav}.agiz.json"; done
python3 ortak/ses/ortam.py fb-6-7-1-biyocesitlilik
python3 ortak/araclar/altyazi.py fb-6-7-1-biyocesitlilik
node ortak/araclar/isle.mjs fb-6-7-1-biyocesitlilik --bas 0 --son 60 --cikti fb-6-7-1-biyocesitlilik/teslim/video_altyazisiz.mp4
ortak/araclar/birlestir.sh fb-6-7-1-biyocesitlilik/teslim/video_altyazisiz.mp4 fb-6-7-1-biyocesitlilik/ses/karisim.m4a fb-6-7-1-biyocesitlilik/altyazi.srt fb-6-7-1-biyocesitlilik/teslim/biyocesitlilik.mp4
```

Oynatıcı: `node ortak/araclar/sunucu.mjs . 8080` ve tarayıcıda `http://127.0.0.1:8080/fb-6-7-1-biyocesitlilik/`.

## Yeni bir kazanım videosu

1. `fb-6-7-1-biyocesitlilik/` klasörünü `fb-<kod>-<konu>/` olarak kopyala.
2. `anlatim.json` metnini yaz (6. sınıf: kısa cümle, doğru terim). Seslendir ve süreleri `sureler.json`'dan oku.
3. `zamanlama.json`'da sahne sınırlarını ve anlatım başlangıçlarını ayarla.
4. `film.js`'te dünyayı ve sahne fonksiyonlarını yaz; karakter pozları için `ortak/motor/karakter.js` kütüphanesini kullan.
5. Gerekirse `ortak/blender/` altına yeni varlık betiği ekle.
6. `ses_plani.json` ile ambiyans ve müziği planla; işle, denetle, birleştir.

Her şey `t` (saniye) ile hesaplandığı için aynı kare her zaman aynı görüntüyü verir.
