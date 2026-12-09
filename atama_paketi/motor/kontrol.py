"""Tüm il JSON'larını kontrol eder: zorunlu alanlar, Excel'deki her ilçe var mı, karne 6 sayı mı.
Kullanım: python motor/kontrol.py
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from ortak import ILLER, kadro_verisi

ZORUNLU_IL = ["excel_il", "baslik", "kunye", "ilceler", "yasam", "riskler", "ozet", "kisaca", "sivas", "kaynaklar"]
ZORUNLU_ILCE = ["excel", "ad", "lat", "lon", "km", "puanim", "nufus", "okullar", "saglik", "kira", "arti", "eksi", "karne"]
KAD = kadro_verisi(); hata = 0; gorulen = set()
for p in sorted(ILLER.glob("*.json")):
    try:
        il = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        print(f"✗ {p.name}: JSON bozuk — {e}"); hata += 1; continue
    for k in ZORUNLU_IL:
        if not il.get(k): print(f"✗ {p.name}: '{k}' eksik"); hata += 1
    ad = il.get("excel_il"); gorulen.add(ad)
    if ad not in KAD: print(f"✗ {p.name}: excel_il '{ad}' Excel'de yok"); hata += 1; continue
    ex = set(KAD[ad]); js = {x.get("excel") for x in il.get("ilceler", [])}
    if ex - js: print(f"✗ {p.name}: eksik ilçe {sorted(ex - js)}"); hata += 1
    if "MERKEZ" not in js and not il.get("il_merkezi"):
        print(f"✗ {p.name}: il merkezi listede yok → 'il_merkezi': {{ad, lat, lon}} ekle"); hata += 1
    for x in il.get("ilceler", []):
        for k in ZORUNLU_ILCE:
            if k not in x or x[k] in ("", None): print(f"✗ {p.name} / {x.get('ad')}: '{k}' eksik"); hata += 1
        if len(x.get("karne", [])) != 6: print(f"✗ {p.name} / {x.get('ad')}: karne 6 sayı olmalı"); hata += 1
eksik = set(KAD) - gorulen
print(f"\n{len(gorulen)} / {len(KAD)} il hazır." + (f" Eksik: {sorted(eksik)}" if eksik else ""))
print("Hata yok ✓" if hata == 0 else f"{hata} hata var ✗")
