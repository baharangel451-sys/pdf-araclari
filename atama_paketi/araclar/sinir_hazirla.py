"""geoBoundaries TUR ADM1/ADM2 sınırlarını indirip pakete hazırlar (bir kez çalıştırılır).
Her ilçeye ait olduğu il yazılır, geometri sadeleştirilir → veri/sinirlar/{iller,ilceler}.geojson
Kaynak: geoBoundaries (www.geoboundaries.org), lisans CC BY 4.0.
Kullanım: python araclar/sinir_hazirla.py
"""
import json, urllib.request
from pathlib import Path
from shapely.geometry import shape, mapping
from shapely.strtree import STRtree

KOK = Path(__file__).resolve().parent.parent
HEDEF = KOK / "veri" / "sinirlar"; HEDEF.mkdir(parents=True, exist_ok=True)
URL = "https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/releaseData/gbOpen/TUR/{a}/geoBoundaries-TUR-{a}_simplified.geojson"


def indir(a):
    with urllib.request.urlopen(URL.format(a=a), timeout=120) as r:
        return json.load(r)


def yaz(ad, feats):
    json.dump({"type": "FeatureCollection", "features": feats}, open(HEDEF / ad, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))


def yuvarla(g):
    return json.loads(json.dumps(mapping(g)), parse_float=lambda s: round(float(s), 4))


il_g = indir("ADM1"); ilce_g = indir("ADM2")
iller = [(f["properties"]["shapeName"], shape(f["geometry"]).buffer(0)) for f in il_g["features"]]
agac = STRtree([g for _, g in iller])
cikti_il = [{"type": "Feature", "properties": {"il": ad}, "geometry": yuvarla(g.simplify(0.004))} for ad, g in iller]
cikti_ilce = []
for f in ilce_g["features"]:
    g = shape(f["geometry"]).buffer(0); p = g.representative_point()
    aday = [iller[i] for i in agac.query(p)]
    il = next((ad for ad, ig in aday if ig.contains(p)), None)
    if il is None:  # sınırda kalan nokta: en çok örtüşen il
        il = max(iller, key=lambda t: t[1].intersection(g).area)[0]
    cikti_ilce.append({"type": "Feature", "properties": {"il": il, "ilce": f["properties"]["shapeName"]},
                       "geometry": yuvarla(g.simplify(0.002))})
yaz("iller.geojson", cikti_il); yaz("ilceler.geojson", cikti_ilce)
print(f"✓ {len(cikti_il)} il, {len(cikti_ilce)} ilçe → {HEDEF}")
