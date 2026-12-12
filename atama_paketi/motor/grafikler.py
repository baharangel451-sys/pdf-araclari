"""Bir il JSON'undan 5 grafik üretir: harita, kadro, karne, kira, iklim."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from ortak import GRAFIK, KOK, PALET

from matplotlib import font_manager
for f in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"):
    font_manager.fontManager.addfont(str(KOK / "fontlar" / f))
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
INK = "#1f2a37"; MUT = "#6b7280"
ALAN_RENK = {"4": "#16a34a", "5": "#f59e0b", "6": "#dc2626", "1": "#93c5fd", "2": "#60a5fa", "3": "#3b82f6"}
PUAN = {"3/4": "≈26,7", "3/5": "≈31,4", "3/6": "≈36,1", "2/4": "≈21,9", "2/5": "≈24,1", "2/6": "≈26,7"}  # 1/x: kaynak bulunamadı
AYLAR = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def renkler(il):
    return {ilce["excel"]: PALET[i % len(PALET)] for i, ilce in enumerate(il["ilceler"])}


def harita(il, kadro, slug):
    R = renkler(il)
    import harita_gercek
    if harita_gercek.var_mi():  # gerçek sınırlı harita (veri/sinirlar/ varsa)
        return harita_gercek.harita(il, kadro, slug, R)
    ilceler = il["ilceler"]
    merkez = next((x for x in ilceler if x["excel"] == "MERKEZ"), None)
    pts = [(x["lon"], x["lat"]) for x in ilceler] + [(p["lon"], p["lat"]) for p in il.get("harita_noktalari", [])]
    xs, ys = zip(*pts)
    px = max(0.25, (max(xs) - min(xs)) * 0.12); py = max(0.2, (max(ys) - min(ys)) * 0.12)
    fig, ax = plt.subplots(figsize=(7.4, 4.9), dpi=220)
    ax.set_facecolor("#eef6ff")
    if merkez:
        cx, cy = merkez["lon"], merkez["lat"]
    else:  # il merkezi listede yoksa JSON'daki "il_merkezi" kullanılır
        m = il["il_merkezi"]; cx, cy = m["lon"], m["lat"]
        ax.scatter(cx, cy, s=110, color="#111827", marker="*", zorder=4)
        ax.annotate(m["ad"], (cx, cy), xytext=(8, 4), textcoords="offset points", fontsize=8.3, weight="bold")
    for x in ilceler:
        if x is merkez:
            continue
        c = R[x["excel"]]
        ax.plot([cx, x["lon"]], [cy, x["lat"]], color=c, lw=2, alpha=.45, zorder=1)
        f = x.get("km_konum", 0.55)
        ax.text(cx + (x["lon"] - cx) * f, cy + (x["lat"] - cy) * f, f"{x['km']} km", fontsize=7.5, color=c,
                weight="bold", ha="center", va="center", zorder=2,
                bbox=dict(fc="white", ec=c, lw=.6, boxstyle="round,pad=0.25"))
    for x in ilceler:
        k = kadro.get(x["excel"], {"k": 0})["k"]
        c = R[x["excel"]]
        ax.scatter(x["lon"], x["lat"], s=70 + k * 16, color=c, alpha=.9, zorder=3, ec="white", lw=1.5)
        ax.annotate(f"{x['ad']}\n{k} kadro", (x["lon"], x["lat"]), xytext=x.get("etiket", [8, -4]),
                    textcoords="offset points", fontsize=8.3, color=c, weight="bold", zorder=4)
    for p in il.get("harita_noktalari", []):
        ax.plot(p["lon"], p["lat"], "D", ms=5, color="#334155", zorder=3)
        ax.annotate(p["ad"], (p["lon"], p["lat"]), xytext=(6, 3), textcoords="offset points", fontsize=7.2, color="#334155")
    h = il.get("havalimani")
    if h:
        ax.plot(h["lon"], h["lat"], marker="^", ms=9, color="#111827", zorder=4)
        ax.annotate("✈ " + h["ad"], (h["lon"], h["lat"]), xytext=h.get("etiket", [14, -30]), textcoords="offset points",
                    fontsize=7, color="#111827", arrowprops=dict(arrowstyle="-", color=MUT, lw=.6))
    ax.set_xlim(min(xs) - px, max(xs) + px * 2.2); ax.set_ylim(min(ys) - py, max(ys) + py)
    ax.set_aspect(1.3); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(True); s.set_color("#bfdbfe")
    fig.text(.02, .01, "Şematik konum haritası: noktalar gerçek koordinatlarda, sınırlar çizilmemiştir. "
             "Daire büyüklüğü = kadro sayısı. Mesafeler yaklaşık karayolu.", fontsize=6.3, color=MUT)
    plt.tight_layout(rect=(0, .04, 1, 1))
    out = GRAFIK / f"{slug}_harita.png"; plt.savefig(out, facecolor="white"); plt.close()
    return out, 4.9 / 7.4


def kadro_grafik(il, kadro, slug):
    sira = sorted(il["ilceler"], key=lambda x: -kadro.get(x["excel"], {"k": 0})["k"])
    kodlar = sorted({k for x in sira for k in kadro.get(x["excel"], {"alan": {}})["alan"]})
    hgt = max(2.2, 0.32 * len(sira) + 1.1)
    fig, ax = plt.subplots(figsize=(7.4, hgt), dpi=220)
    y = np.arange(len(sira))[::-1]; left = np.zeros(len(sira))
    for kod in kodlar:
        v = np.array([kadro.get(x["excel"], {"alan": {}})["alan"].get(kod, 0) for x in sira])
        ax.barh(y, v, left=left, color=ALAN_RENK.get(kod.split("/")[-1], "#94a3b8"), height=.62,
                label=f"{kod} ({PUAN.get(kod, '')} puan/yıl)")
        left += v
    for yi, t in zip(y, left):
        ax.text(t + max(left) * .01 + .2, yi, int(t), va="center", fontsize=8, weight="bold", color=INK)
    ax.set_yticks(y); ax.set_yticklabels([x["ad"] for x in sira], fontsize=8.5); ax.tick_params(axis="x", labelsize=7)
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    ax.set_title("İlçelere göre kadro ve hizmet alanı", fontsize=10, loc="left", color=INK, weight="bold")
    plt.tight_layout(); out = GRAFIK / f"{slug}_kadro.png"; plt.savefig(out, facecolor="white"); plt.close()
    return out, hgt / 7.4


def karne(il, slug):
    cats = ["Yaşam\nmaliyeti", "Ev\nbulma", "Sosyal\nyaşam", "Ulaşım", "İklim", "Kadın\ntek yaşam", "Öğretmenlik\npratiği"]
    M = np.array([[np.nan if d[0] is None else d[0] for d in x["degerlendirme"]] for x in il["ilceler"]], dtype=float)
    cm = LinearSegmentedColormap.from_list("x", ["#ef4444", "#f59e0b", "#facc15", "#84cc16", "#16a34a"])
    cm.set_bad("#d1d5db")
    hgt = max(2.2, 0.36 * len(M) + 1.1)
    fig, ax = plt.subplots(figsize=(7.4, hgt), dpi=220)
    ax.imshow(np.ma.masked_invalid(M), cmap=cm, vmin=1, vmax=5, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            t = "?" if np.isnan(v) else (f"{v:g}".replace(".", ","))
            ax.text(j, i, t, ha="center", va="center", fontsize=9.5, weight="bold", color="white")
    ax.set_xticks(range(len(cats))); ax.set_xticklabels(cats, fontsize=7.6); ax.xaxis.tick_top()
    ax.set_yticks(range(len(M))); ax.set_yticklabels([x["ad"] for x in il["ilceler"]], fontsize=8.5)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, len(cats)), minor=True); ax.set_yticks(np.arange(-.5, len(M)), minor=True)
    ax.grid(which="minor", color="white", lw=2); ax.tick_params(which="both", length=0)
    fig.text(.02, .01, "1 = zayıf · 5 = güçlü · ? = veri yetersiz (puan verilmedi). Puanlar kaynaklara dayanan "
             "değerlendirmelerdir; gerekçeleri ilçe kartlarında.", fontsize=6.3, color=MUT)
    plt.tight_layout(rect=(0, .05, 1, 1)); out = GRAFIK / f"{slug}_karne.png"; plt.savefig(out, facecolor="white"); plt.close()
    return out, hgt / 7.4


def kira_grafik(il, slug):
    rows = il.get("kira") or []
    if not rows:
        return None, None
    R = PALET
    hgt = max(1.3, 0.45 * len(rows) + 0.6)
    fig, ax = plt.subplots(figsize=(7.4, hgt), dpi=220)
    hi = max(r["max"] for r in rows); lo = min(r["min"] for r in rows)
    for i, r in enumerate(rows[::-1]):
        c = R[i % len(R)]
        tr = lambda v: f"{v:,.0f}".replace(",", ".")
        if r["min"] == r["max"]:
            ax.plot(r["min"], i, "o", ms=11, color=c)
            ax.text(r["min"] + (hi - lo + 1) * .03 + 300, i, f"≈ {tr(r['min'])} TL", va="center", fontsize=8, weight="bold", color=c)
        else:
            ax.plot([r["min"], r["max"]], [i, i], lw=10, color=c, solid_capstyle="round", alpha=.85)
            ax.text(r["max"] + (hi - lo + 1) * .03 + 300, i, f"{tr(r['min'])} – {tr(r['max'])} TL", va="center", fontsize=8, weight="bold", color=c)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r["ad"] for r in rows[::-1]], fontsize=8)
    ax.set_xlim(lo * 0.8, hi * 1.35); ax.set_ylim(-.6, len(rows) - .4); ax.tick_params(axis="x", labelsize=7)
    ax.set_title("Aylık kira (ilan verileri, tarihli — yön gösterir)", fontsize=10, loc="left", color=INK, weight="bold")
    plt.tight_layout(); out = GRAFIK / f"{slug}_kira.png"; plt.savefig(out, facecolor="white"); plt.close()
    return out, hgt / 7.4


def iklim_grafik(il, slug):
    k = il.get("iklim")
    if not k or not k.get("yuksek"):
        return None, None
    hi, lo = k["yuksek"], k["dusuk"]; x = np.arange(12)
    fig, ax = plt.subplots(figsize=(7.4, 2.7), dpi=220)
    ymin = min(-5, min(lo) - 6); ymax = max(hi) + 7
    if min(lo) < 0:
        ax.axhspan(ymin, 0, color="#dbeafe", alpha=.6, zorder=0)
        ax.text(11.4, ymin + 1.2, "donma altı", fontsize=7, color="#1d4ed8", ha="right")
    ax.fill_between(x, lo, hi, color="#fde68a", alpha=.6)
    ax.plot(x, hi, "-o", color="#ea580c", ms=3.5, label="ort. en yüksek")
    ax.plot(x, lo, "-o", color="#2563eb", ms=3.5, label="ort. en düşük")
    for i in (int(np.argmin(lo)), int(np.argmax(hi))):
        ax.text(x[i], hi[i] + 2, f"{hi[i]:.0f}°", ha="center", fontsize=7.5, color="#ea580c", weight="bold")
        ax.text(x[i], lo[i] - 4, f"{lo[i]:.0f}°", ha="center", fontsize=7.5, color="#2563eb", weight="bold")
    ax.set_xticks(x); ax.set_xticklabels(AYLAR, fontsize=7.5); ax.tick_params(axis="y", labelsize=7)
    ax.set_ylim(ymin, ymax); ax.set_ylabel("°C", fontsize=8); ax.legend(fontsize=7, frameon=False, loc="upper left")
    ax.set_title(f"{k['istasyon']} — aylık ortalama sıcaklık (MGM)  ·  {k.get('rekor', '')}", fontsize=10,
                 loc="left", color=INK, weight="bold")
    plt.tight_layout(); out = GRAFIK / f"{slug}_iklim.png"; plt.savefig(out, facecolor="white"); plt.close()
    return out, 2.7 / 7.4
