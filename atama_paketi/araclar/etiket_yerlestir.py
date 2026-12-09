"""Harita etiketlerini otomatik yerleştirir (motor koduna dokunmaz).
İlçe adlarının `etiket` ofsetini ve km kutularının `km_konum` değerini, metinlerin birbirine
ve noktalara binmesini en aza indirecek şekilde seçip JSON'a yazar.
Kullanım: python araclar/etiket_yerlestir.py <slug>
"""
import json, sys
from pathlib import Path
KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "motor"))
import grafikler as G
from ortak import ILLER, kadro_verisi

ETIKETLER = [[8, -4], [8, 6], [-70, -4], [-70, 6], [-30, 14], [-30, -30], [10, -26], [-75, -26], [10, 16], [-75, 16]]
KMLER = [0.55, 0.4, 0.7, 0.3, 0.8, 0.48, 0.63]


class Olcum(Exception):
    pass


def puan(il, kadro, slug):
    sonuc = {}

    def yakala(*a, **k):
        fig = G.plt.gcf(); fig.canvas.draw(); r = fig.canvas.get_renderer()
        ax = fig.axes[0]
        kutular = [t.get_window_extent(r) for t in ax.texts if t.get_text()]
        ax_k = ax.get_window_extent(r)
        noktalar = []
        for c in ax.collections:
            for (x, y), s in zip(c.get_offsets(), list(c.get_sizes()) * len(c.get_offsets())):
                px, py = ax.transData.transform((x, y)); rr = (s ** .5) / 2 * fig.dpi / 72
                noktalar.append((px - rr, py - rr, px + rr, py + rr))
        ceza = 0.0
        for i, a in enumerate(kutular):
            for b in kutular[i + 1:]:
                w = min(a.x1, b.x1) - max(a.x0, b.x0); h = min(a.y1, b.y1) - max(a.y0, b.y0)
                if w > 0 and h > 0: ceza += w * h
            for (x0, y0, x1, y1) in noktalar:
                w = min(a.x1, x1) - max(a.x0, x0); h = min(a.y1, y1) - max(a.y0, y0)
                if w > 0 and h > 0: ceza += 1.5 * w * h
            dis = max(0, ax_k.x0 - a.x0) + max(0, a.x1 - ax_k.x1) + max(0, ax_k.y0 - a.y0) + max(0, a.y1 - ax_k.y1)
            ceza += dis * 200
        sonuc["c"] = ceza; G.plt.close(fig); raise Olcum

    eski = G.plt.savefig; G.plt.savefig = yakala
    try:
        G.harita(il, kadro, slug)
    except Olcum:
        pass
    finally:
        G.plt.savefig = eski
    return sonuc["c"]


def main(slug):
    p = ILLER / f"{slug}.json"; il = json.load(open(p, encoding="utf-8"))
    kadro = kadro_verisi()[il["excel_il"]]
    en_iyi = puan(il, kadro, slug); print(f"başlangıç cezası: {en_iyi:.0f}")
    for tur in range(2):
        for x in il["ilceler"]:
            for alan, secenekler in (("etiket", ETIKETLER), ("km_konum", KMLER)):
                eski = x.get(alan)
                for s in secenekler:
                    x[alan] = s; c = puan(il, kadro, slug)
                    if c < en_iyi - 1: en_iyi, eski = c, s
                if eski is None: x.pop(alan, None)
                else: x[alan] = eski
        print(f"tur {tur + 1}: ceza {en_iyi:.0f}")
    json.dump(il, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
