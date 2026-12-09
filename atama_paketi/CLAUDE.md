# Görev: 2025 İngilizce Ataması — 19 il, 93 ilçe için tek PDF rapor

Kullanıcı bir İngilizce öğretmeni. 2025 atamasında (2024 KPSS) `veri/kadro_listesi.xlsx` dosyasındaki
ilçelerden birine atanabilir ve orada 3–4 yıl çalışacak. Her ili ve ilçeyi öğretmen gözüyle
araştırıp **tek bir PDF** hazırlıyoruz. Dil: **Türkçe**. Biçim: tablo ağırlıklı, kısa ve net cümleler.

**Kullanıcı tüm işin tek seferde yapılmasını istiyor.** Her il için onay bekleme. 19 ilin tamamını
bitir, birleştir, sonunda kısa bir özet ver.

## Hazır olanlar

| Dosya | Ne işe yarar |
|---|---|
| `veri/kadro_listesi.xlsx` | Kadro listesi (il, ilçe, okul, kontenjan, hizmet bölgesi/alanı) |
| `veri/iller/agri.json` | **Tamamlanmış örnek il.** Her il bu yapıda, bu kalitede olmalı |
| `ornek/Agri_ornek.pdf` | Kullanıcının onayladığı görünüm |
| `motor/il_pdf.py` | Bir il JSON'undan PDF üretir (grafikler otomatik) |
| `motor/birlestir.py` | Kapak, içindekiler, 93 ilçelik karşılaştırma tablosu + tüm illeri tek PDF'te birleştirir |
| `motor/kontrol.py` | JSON'ları ve Excel'deki her ilçenin kapsandığını kontrol eder |

Kurulum: `pip install -r requirements.txt`

**Motor koduna dokunma; sadece JSON doldur.** Bir hata ancak motor değişikliğiyle çözülüyorsa
en küçük değişikliği yap ve Ağrı'yı yeniden üreterek bozulmadığını kontrol et.

## İş akışı

1. `python motor/kontrol.py` → hangi illerin eksik olduğunu gör.
2. İlleri **kadro sayısına göre** sırayla yap: Şanlıurfa, Van, Ağrı (hazır), Erzurum, Şırnak, Siirt,
   Mardin, Diyarbakır, Muş, Bingöl, Iğdır, Gaziantep, Batman, Bitlis, Hakkari, Kars, Erzincan,
   Adıyaman, Tunceli.
3. Her il için: araştır → `veri/iller/<slug>.json` yaz → `python motor/il_pdf.py <slug>` →
   PDF sayfalarını görüntüye çevirip (`pdftoppm -r 50 -png`) **bak**: üst üste binen harita
   etiketlerini JSON'daki `etiket` / `km_konum` ile düzelt.
4. Hepsi bitince `python motor/kontrol.py` → hata yoksa `python motor/birlestir.py`.
5. Sonuç: `cikti/Atama_Ilce_Raporu_TAMAMI.pdf`. Kullanıcıya sayfa sayısını ve kısa bir özet ver.

Slug: Türkçe karaktersiz küçük harf (`sanliurfa`, `sirnak`, `igdir`, `mus`, `bingol` …).
`excel_il` ve her ilçenin `excel` alanı Excel'deki yazımla **birebir aynı** olmalı (ör. `ŞANLIURFA`, `EYYÜBİYE`).

## Her il için araştırılacaklar

Kullanıcının istediği başlıklar; her biri JSON'da bir yere karşılık gelir:

| Başlık | Ne bulunacak | JSON alanı |
|---|---|---|
| Ekonomi | 1+1 / 2+1 kira, kış faturası, market, genel yaşam maliyeti | `yasam`, `kira`, ilçe `kira` |
| Ulaşım | Toplu taşıma, havalimanı, şehirlerarası otobüs/tren, okul–ev mesafesi, ilçelerin il merkezine km'si | `kunye`, `yasam`, ilçe `km` |
| Öğretmenlik | Okul türleri, merkez/köy, servis, lojman, öğretmen deneyimleri | ilçe `okullar`, `yasam`, `riskler` |
| Sosyal hayat | Kafe, restoran, AVM, sinema, tiyatro, konser, spor, belediye tesisleri, gezilecek yerler | `yasam` |
| İklim | Yaz-kış sıcaklıkları, kar, rüzgâr, hava kirliliği. **MGM aylık ortalama en yüksek/en düşük** (12'şer değer) | `iklim`, `kunye` |
| Güvenlik | Mahalle güvenliği, kadının tek yaşaması, gece ulaşımı, öğretmenleri etkileyen son olaylar | `guvenlik_notu`, `riskler` |
| Sağlık | Devlet / eğitim-araştırma / üniversite hastaneleri; hangi ilçede hastane var | `yasam`, ilçe `saglik` |
| Coğrafi konum | Büyükşehirlere uzaklık, tren/otobüs bağlantısı, hafta sonu gidilebilecek yerler | `kunye`, `harita_noktalari` |
| Öğrenci profili | Evde konuşulan dil (Kürtçe, Zazaca, Arapça…) — etnik etiketleme değil, öğretim açısından | `yasam` |
| Sivas | Kısaca: otobüs km/süre, tren bağlantısı | `sivas` |

Kullanıcının önerdiği arama kalıpları (her il ve büyük ilçeler için kullan):
"[Şehir] nasıl bir şehir, yaşanır mı?" · "[Şehir] öğretmenlerin yaşam koşulları" ·
"[Şehir] kira fiyatları ve mahalleler" · "[Şehir] kadınlar için güvenli mi?" ·
"[Şehir] sosyal hayatı" · "[Şehir] kış şartları" · "[Şehir] öğretmen yorumları".
**Özellikle orada yaşamış öğretmenlerin deneyimlerini bul** (haberler, ekşi sözlük, forumlar, bloglar, tezler).

## Kalite kuralları

- **Uydurma rakam yok.** Bulunamayan veri için `"ilan yok"`, `"veri yok"` yaz. Tahminleri `~` ile işaretle.
- Kira ve nüfusun **tarihini** yaz (ör. "~14 bin TL (Kas 2026)").
- Her ilin `kaynaklar` listesinde kullanılan siteleri yaz.
- Kısa cümle, tablo hücresine sığacak uzunluk (Ağrı'daki uzunlukları örnek al).
- `karne`: 6 sayı (1–5) → [Ulaşım, Sağlık, Sosyal hayat, Ev bulma, Kış/İklim, Hizmet puanı].
  Hizmet puanı: çoğu 3/4 → 2, karışık → 3, çoğu 3/5–3/6 → 4. Güneydoğu illerinde "Kış/İklim" sütunu
  aşırı **yaz sıcağını** da hesaba katsın.
- `puanim`: 5 üzerinden genel değerlendirme (gerekirse "3,5/5 merkez · 2,5/5 köy").
- Hassas olayları (ölüm, taciz, güvenlik olayı) tarafsız, ayrıntıya (yöntem vb.) girmeden ve kaynağa dayanarak yaz.
- **Kayseri'den hiç bahsetme.** Sivas yalnızca her ilin sonundaki kısa `sivas` tablosunda geçer.
- İl merkezi Excel listesinde yoksa (çoğu ilde yok) JSON'a `"il_merkezi": {"ad": "Van Merkez", "lat": .., "lon": ..}` ekle;
  ilçelerin `km` değeri bu merkeze karayolu mesafesidir.
- Şanlıurfa, Erzincan, Gaziantep'te 2. bölge (2/x) kodları var; `alt_baslik`'ı ona göre yaz.

## İsteğe bağlı iyileştirmeler (internet erişimi varsa)

- **Fotoğraflar:** Wikimedia Commons'tan, lisansı açık fotoğrafları `foto/<slug>_<ad>.jpg` olarak indir,
  JSON'daki `fotograflar` listesine `{"dosya", "aciklama", "kaynak"}` ekle (kaynak: yazar + lisans).
  İl başına 2–4 fotoğraf yeterli. Telifli Google görsellerini kullanma; kişi fotoğrafı koyma.
- **Gerçek ilçe sınırlı harita:** geoBoundaries (TUR ADM1/ADM2) verisi indirilebiliyorsa haritaya il ve ilçe
  sınırlarını çizebilirsin. İndirilemiyorsa mevcut şematik harita kalsın.

## Bitirme kontrolü

- `python motor/kontrol.py` → "19 / 19 il hazır" ve "Hata yok ✓"
- Birleşik PDF'te içindekiler sayfa numaraları doğru mu, her ilin haritası okunuyor mu bak.
- Kullanıcıya: dosya yolu, toplam sayfa, en dikkat çeken 3–5 bulgu (Türkçe, kısa).
