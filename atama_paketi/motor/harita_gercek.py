"""Gerçek il/ilçe sınırlı harita (geoBoundaries, CC BY 4.0).
veri/sinirlar/ varsa grafikler.harita() bunu kullanır; yoksa eski şematik harita çizilir.
İsteğe bağlı JSON alanları: il "sinir_il" (sınır verisindeki il adı), ilçe "sinir_ad" (sınır verisindeki ilçe adı),
ilçe "etiket_gercek" [dx, dy] (etiket kaydırma, punto cinsinden).
"""
import json
import math
from functools import lru_cache

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from shapely.geometry import shape, box

from ortak import GRAFIK, KOK

SINIR = KOK / "veri" / "sinirlar"
INK = "#1f2a37"; MUT = "#6b7280"
HALO = [pe.withStroke(linewidth=2.6, foreground="white")]


def var_mi():
    return (SINIR / "iller.geojson").exists() and (SINIR / "ilceler.geojson").exists()


def _kucuk(s):
    return s.replace("İ", "i").replace("I", "ı").replace("â", "a").replace("Â", "A").lower().strip()


@lru_cache(maxsize=1)
def _veri():
    il = [(f["properties"]["il"], shape(f["geometry"])) for f in json.load(open(SINIR / "iller.geojson", encoding="utf-8"))["features"]]
    ilce = [(f["properties"]["il"], f["properties"]["ilce"], shape(f["geometry"]))
            for f in json.load(open(SINIR / "ilceler.geojson", encoding="utf-8"))["features"]]
    return il, ilce


def _ciz(ax, g, **k):
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    for p in polys:
        ax.add_patch(MPoly(list(p.exterior.coords), closed=True, **k))


def harita(il, kadro, slug, renkler):
    iller, ilceler = _veri()
    hedef = _kucuk(il.get("sinir_il", il["baslik"]))
    il_ad = next((a for a, _ in iller if _kucuk(a) == hedef), None)
    if il_ad is None:
        raise SystemExit(f"{slug}: sınır verisinde il bulunamadı ('{il['baslik']}') → JSON'a \"sinir_il\" ekle")
    il_g = next(g for a, g in iller if a == il_ad)
    il_ilce = {_kucuk(n): (n, g) for a, n, g in ilceler if a == il_ad}

    # Görünüm: il sınırı + pay; en-boy oranı enleme göre düzeltilir
    x0, y0, x1, y1 = il_g.bounds
    kx = math.cos(math.radians((y0 + y1) / 2))
    px, py = (x1 - x0) * 0.06, (y1 - y0) * 0.06
    x0, x1, y0, y1 = x0 - px, x1 + px, y0 - py, y1 + py
    gen, yuk = (x1 - x0) * kx, (y1 - y0)
    W = 7.4; Hh = min(6.4, max(4.4, W * yuk / gen))
    hedef_oran = Hh / W
    if yuk / gen < hedef_oran:  # yatay il → dikey pay ekle
        ek = (hedef_oran * gen - yuk) / 2; y0 -= ek; y1 += ek
    else:
        ek = (yuk / hedef_oran - gen) / 2 / kx; x0 -= ek; x1 += ek
    gorunum = box(x0, y0, x1, y1)

    fig = plt.figure(figsize=(W, Hh), dpi=220)
    ax = fig.add_axes([0, 0.035, 1, 0.965])
    ax.set_facecolor("#fbfaf6")  # komşu ülke / boş alan

    # Komşu iller
    for a, g in iller:
        if a == il_ad or not g.intersects(gorunum):
            continue
        _ciz(ax, g, fc="#f3f4f6", ec="#9ca3af", lw=.8, zorder=1)
        kes = g.intersection(gorunum)
        nokta_adlari = " ".join(_kucuk(n["ad"]) for n in il.get("harita_noktalari", []))
        if kes.area > gorunum.area * 0.04 and _kucuk(a) not in nokta_adlari:
            p = kes.representative_point()
            ax.text(p.x, p.y, a.upper(), fontsize=7.5, color="#9ca3af", ha="center", va="center",
                    weight="bold", zorder=2, path_effects=HALO)

    for u in il.get("ulke_etiketleri", []):  # ör. {"ad": "SURİYE", "lat": .., "lon": ..}
        ax.text(u["lon"], u["lat"], u["ad"], fontsize=8.5, color="#a8a29e", ha="center", va="center", weight="bold",
                style="italic", zorder=2)

    # İlin ilçeleri
    eslesen = {}
    for x in il["ilceler"]:
        ad = x.get("sinir_ad") or ("Merkez" if x["excel"] == "MERKEZ" else x["excel"])
        if _kucuk(ad) in il_ilce:
            eslesen[_kucuk(ad)] = x
    for k, (n, g) in il_ilce.items():
        x = eslesen.get(k)
        if x:
            c = renkler[x["excel"]]
            _ciz(ax, g, fc=c, alpha=.30, ec="none", zorder=3)
            _ciz(ax, g, fc="none", ec=c, lw=1.0, zorder=4)
        else:
            _ciz(ax, g, fc="white", ec="#cbd5e1", lw=.7, zorder=3)
            p = g.representative_point()
            ax.text(p.x, p.y, n, fontsize=6.3, color="#94a3b8", ha="center", va="center", zorder=5, path_effects=HALO)
    _ciz(ax, il_g, fc="none", ec=INK, lw=1.8, zorder=6)

    # İl merkezi
    merkez = next((x for x in il["ilceler"] if x["excel"] == "MERKEZ"), None)
    m = il.get("il_merkezi") or {"ad": merkez["ad"], "lat": merkez["lat"], "lon": merkez["lon"]}
    ax.scatter(m["lon"], m["lat"], s=140, marker="*", color="#111827", ec="white", lw=.8, zorder=9)
    ax.annotate(m["ad"], (m["lon"], m["lat"]), xytext=m.get("etiket", (7, 5)), textcoords="offset points",
                fontsize=7.8, weight="bold", color="#111827", zorder=10, path_effects=HALO)

    # Kadro olan ilçeler: daire + ad + kadro + km
    for x in il["ilceler"]:
        k = kadro.get(x["excel"], {"k": 0})["k"]; c = renkler[x["excel"]]
        ax.scatter(x["lon"], x["lat"], s=40 + k * 9, color=c, ec="white", lw=1.2, zorder=7)
        km = "" if x is merkez else f"\n{x['km']} km"
        ax.annotate(f"{x['ad']}\n{k} kadro{km}", (x["lon"], x["lat"]), xytext=x.get("etiket_gercek", (0, -9)),
                    textcoords="offset points", ha="center", va="top", fontsize=7.6, weight="bold", color=c,
                    zorder=8, linespacing=1.05, path_effects=HALO)

    # Havalimanı
    h = il.get("havalimani")
    if h and gorunum.contains(shape({"type": "Point", "coordinates": [h["lon"], h["lat"]]})):
        ax.plot(h["lon"], h["lat"], marker="^", ms=8, color="#111827", mec="white", zorder=9)
        ax.annotate("✈ " + h["ad"], (h["lon"], h["lat"]), xytext=h.get("etiket_gercek", (6, 4)), textcoords="offset points",
                    fontsize=6.8, color="#111827", zorder=10, path_effects=HALO)

    # Diğer noktalar: haritadaysa işaret, değilse kenarda yön oku
    cx, cy = m["lon"], m["lat"]
    for p in il.get("harita_noktalari", []):
        if x0 < p["lon"] < x1 and y0 < p["lat"] < y1:
            ax.plot(p["lon"], p["lat"], "D", ms=4.5, color="#334155", zorder=9)
            ax.annotate(p["ad"], (p["lon"], p["lat"]), xytext=p.get("etiket", (5, 3)), textcoords="offset points", fontsize=6.8,
                        color="#334155", zorder=10, path_effects=HALO)
        else:
            dx, dy = (p["lon"] - cx) * kx, p["lat"] - cy
            t = min(((x1 - cx) * kx if dx > 0 else (x0 - cx) * kx) / dx if dx else 1e9,
                    ((y1 - cy) if dy > 0 else (y0 - cy)) / dy if dy else 1e9) * 0.93
            ex, ey = cx + dx * t / kx, cy + dy * t
            aci = math.degrees(math.atan2(dy, dx))
            ax.annotate("", (ex, ey), xytext=(ex - dx / kx * .04 * t, ey - dy * .04 * t),
                        arrowprops=dict(arrowstyle="-|>", color="#334155", lw=1.1), zorder=10)
            ha = "right" if dx > 0 else "left"; va = "top" if dy > 0 else "bottom"
            ax.text(ex - (0.01 if dx > 0 else -0.01) * (x1 - x0), ey - (0.015 if dy > 0 else -0.015) * (y1 - y0),
                    p["ad"], fontsize=6.8, color="#334155", ha=ha, va=va, zorder=10, path_effects=HALO)

    # Türkiye içinde konum (küçük harita)
    kose = {"sag_ust": (0.735, 0.775), "sol_ust": (0.012, 0.775), "sag_alt": (0.735, 0.05), "sol_alt": (0.012, 0.05)}
    ks = il.get("kucuk_harita_konum")
    if ks not in kose:  # il sınırıyla en az örtüşen köşe
        def ortusme(k):
            fx, fy = kose[k]; bx0 = x0 + (x1 - x0) * fx; by0 = y0 + (y1 - y0) * (fy - .035) / .965
            return il_g.intersection(box(bx0, by0, bx0 + (x1 - x0) * .255, by0 + (y1 - y0) * .21)).area
        ks = min(kose, key=ortusme)
    gx, gy = kose[ks]

    # Ölçek çubuğu (küçük haritanın olmadığı alt köşede)
    km_derece = 111.32 * kx
    uz = 50 if (x1 - x0) * km_derece > 180 else 20
    sx, sy = x0 + (x1 - x0) * .03, y0 + (y1 - y0) * .04
    if ks == "sol_alt":
        sx = x1 - (x1 - x0) * .03 - uz / km_derece
    ax.plot([sx, sx + uz / km_derece], [sy, sy], color=INK, lw=2.2, zorder=11, solid_capstyle="butt")
    ax.text(sx + uz / km_derece / 2, sy + (y1 - y0) * .012, f"{uz} km", fontsize=6.8, ha="center", color=INK,
            zorder=11, path_effects=HALO)
    kx_ = x1 - (x1 - x0) * .03 if ks == "sol_ust" else x0 + (x1 - x0) * .03
    ax.text(kx_, y1 - (y1 - y0) * .04, "K ↑", fontsize=8, weight="bold", color=INK, va="top",
            ha="right" if ks == "sol_ust" else "left",
            zorder=11, path_effects=HALO)

    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect(1 / kx)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#bfdbfe")

    # Türkiye içinde konum (küçük harita)
    ins = fig.add_axes([gx, gy, 0.253, 0.20], zorder=20)
    for a, g in iller:
        _ciz(ins, g, fc="#dc2626" if a == il_ad else "#e5e7eb", ec="white", lw=.25)
    ins.set_xlim(25.6, 44.9); ins.set_ylim(35.7, 42.2); ins.set_aspect(1.27)
    ins.set_xticks([]); ins.set_yticks([]); ins.set_facecolor("white")
    for s in ins.spines.values():
        s.set_color("#94a3b8"); s.set_linewidth(.6)

    fig.text(.01, .008, "İl ve ilçe sınırları: geoBoundaries (CC BY 4.0). Renkli ilçeler kadro olan ilçelerdir, "
             "daire büyüklüğü kadro sayısını gösterir. Mesafeler il merkezine yaklaşık karayolu mesafesidir.",
             fontsize=5.9, color=MUT)
    out = GRAFIK / f"{slug}_harita.png"; plt.savefig(out, facecolor="white"); plt.close()
    return out, Hh / W
