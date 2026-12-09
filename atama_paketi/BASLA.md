# Nasıl başlarım?

1. Bu klasörü (zip'ten çıkardığın `atama_paketi`) bilgisayarında bir yere koy.
2. Terminali bu klasörde aç ve Claude Code'u başlat:

   ```
   cd atama_paketi
   claude
   ```

3. Claude Code'a şu mesajı yapıştır:

   > CLAUDE.md'deki görevi baştan sona yap. Gerekli paketleri kur, 19 ilin hepsini araştırıp JSON'larını doldur,
   > PDF'leri üret, sonunda hepsini tek PDF'te birleştir. Her il için onay bekleme, tümünü bitir.

4. Bittiğinde rapor burada olur: `cikti/Atama_Ilce_Raporu_TAMAMI.pdf`

## İpuçları

- İş uzun sürer (19 il × 15–20 arama). Oturum yarıda kalırsa yeni oturumda sadece
  **"CLAUDE.md'deki göreve kaldığın yerden devam et"** yaz; hazır illeri `motor/kontrol.py` ile görür.
- Tek bir ili yeniden yaptırmak için: "Van'ı daha ayrıntılı yeniden yap, sonra birleştir."
- Python yoksa Claude Code kurmanı söyler; Python 3.10+ yeterli.
