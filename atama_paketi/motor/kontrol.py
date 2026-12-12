"""Tüm il JSON'larını kontrol eder: zorunlu alanlar, Excel'deki her ilçe var mı, değerlendirme 7 ölçüt mü.
Kullanım: python motor/kontrol.py
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ortak import ILLER, kadro_verisi

ZORUNLU_IL = ["excel_il", "baslik", "kisaca", "kunye", "ilceler", "demografi", "ekonomi", "butce", "iklim_notlari",
              "ulasim", "memleket", "sosyal", "kultur", "kadin", "riskler", "ogretmenlik", "ozet", "kaynaklar"]
ZORUNLU_ILCE = ["excel", "ad", "lat", "lon", "km", "puanim", "nufus", "yapi", "imkanlar", "sosyal", "kira1", "kira2",
                "ev_bulma", "mahalle", "ulasim", "kis", "okul", "kadin", "senaryo", "cevap", "degerlendirme"]
KAD = kadro_verisi(); hata = 0; gorulen = set()
for p in sorted(ILLER.glob("*.json")):
    try:
        il = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        print(f"✗ {p.name}: JSON bozuk — {e}"); hata += 1; continue
    for k in ZORUNLU_IL:
        if not il.get(k): print(f"✗ {p.name}: '{k}' eksik"); hata += 1
    for k in ("van_km", "sivas_km"):
        if not isinstance(il.get(k), (int, float)): print(f"✗ {p.name}: '{k}' sayı olmalı"); hata += 1
    ad = il.get("excel_il"); gorulen.add(ad)
    if ad not in KAD: print(f"✗ {p.name}: excel_il '{ad}' Excel'de yok"); hata += 1; continue
    ex = set(KAD[ad]); js = {x.get("excel") for x in il.get("ilceler", [])}
    if ex - js: print(f"✗ {p.name}: eksik ilçe {sorted(ex - js)}"); hata += 1
    if "MERKEZ" not in js and not il.get("il_merkezi"):
        print(f"✗ {p.name}: il merkezi listede yok → 'il_merkezi': {{ad, lat, lon}} ekle"); hata += 1
    for x in il.get("ilceler", []):
        for k in ZORUNLU_ILCE:
            if k not in x or x[k] in ("", None, []): print(f"✗ {p.name} / {x.get('ad')}: '{k}' eksik"); hata += 1
        d = x.get("degerlendirme", [])
        if len(d) != 7 or any(len(e) != 2 or (e[0] is not None and not 1 <= e[0] <= 5) for e in d):
            print(f"✗ {p.name} / {x.get('ad')}: degerlendirme 7 adet [puan(1-5)|null, açıklama] olmalı"); hata += 1
eksik = set(KAD) - gorulen
print(f"\n{len(gorulen)} / {len(KAD)} il hazır." + (f" Eksik: {sorted(eksik)}" if eksik else ""))
print("Hata yok ✓" if hata == 0 else f"{hata} hata var ✗")
