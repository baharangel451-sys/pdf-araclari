"""Bir ilin PDF'ini üretir.
Kullanım:  python motor/il_pdf.py agri        (veri/iller/agri.json -> cikti/iller/agri.pdf)
           python motor/il_pdf.py --hepsi      (veri/iller/*.json hepsini üretir)
"""
import json
import sys
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, PageBreak,
                                PageTemplate, Spacer, Table, TableStyle)

sys.path.insert(0, str(Path(__file__).parent))
import grafikler as G
from ortak import (BLU, GRN, H, IL_PDF, ILLER, KOK, LINE, ORNG, PURP, RED, TEAL, W, P, S, alan_metni, band,
                   callout, footer_fn, kadro_verisi, table)


def img(path, ratio, w=W):
    return Image(str(path), width=w, height=w * ratio)


def il_pdf(slug, KAD=None):
    il = json.load(open(ILLER / f"{slug}.json", encoding="utf-8"))
    KAD = KAD or kadro_verisi()
    kadro = KAD[il["excel_il"]]
    kisa = len(il["ilceler"]) <= 2
    br = (lambda: CondPageBreak(90 * mm)) if kisa else PageBreak
    renk = H(il.get("renk", "#0f766e"))
    toplam = sum(v["k"] for v in kadro.values())

    eksik = set(kadro) - {x["excel"] for x in il["ilceler"]}
    if eksik:
        raise SystemExit(f"{slug}: JSON'da eksik ilçe(ler): {sorted(eksik)}")

    out = IL_PDF / f"{slug}.pdf"
    doc = BaseDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm,
                          bottomMargin=15 * mm, title=f"{il['baslik']} — İlçe Araştırması")
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(18 * mm, 15 * mm, W, 268 * mm, id="f")],
                                       onPage=footer_fn(il["baslik"].upper()))])
    St = []
    # 1) Künye + harita
    St += band(il["baslik"].upper(), renk, f"{len(kadro)} ilçe · {toplam} kadro · {il.get('alt_baslik', '')}")
    St.append(table([["Başlık", "Bilgi"]] + il["kunye"], [42 * mm, 132 * mm], renk))
    hp, hr = G.harita(il, kadro, slug)
    St += [Spacer(1, 8), img(hp, hr), br()]
    # 2) Kadro + karne
    kp, kr = G.kadro_grafik(il, kadro, slug); np_, nr = G.karne(il, slug)
    St += band("Kadrolar nerede, ilçeler nasıl?", PURP) + [img(kp, kr), Spacer(1, 10)]
    St += band("İlçe karnesi (1 = zayıf · 5 = güçlü)", GRN) + [img(np_, nr), br()]
    # 3) Yaşam
    St += band(f"{il['baslik']}'da yaşam — konu konu" if not il.get("yasam_baslik") else il["yasam_baslik"], BLU)
    St.append(table([["Konu", "Durum", "Senin için anlamı"]] + il["yasam"], [26 * mm, 78 * mm, 70 * mm], BLU))
    rp, rr = G.kira_grafik(il, slug); ip, ir = G.iklim_grafik(il, slug)
    if rp: St += [Spacer(1, 8), img(rp, rr)]
    if ip: St += [Spacer(1, 6), img(ip, ir)]
    St.append(br())
    # 4) Güvenlik
    St += band("Güvenlik ve çalışma koşulları", RED)
    if il.get("guvenlik_notu"):
        St += [callout(il["guvenlik_notu"], "#fef2f2", "#ef4444"), Spacer(1, 8)]
    St.append(table([["Risk", "Nerede yoğun", "Ne yapmalı"]] + il["riskler"], [30 * mm, 52 * mm, 92 * mm], RED))
    # Fotoğraflar (isteğe bağlı)
    fotos = [f for f in il.get("fotograflar", []) if (KOK / f["dosya"]).exists()]
    if fotos:
        St += [Spacer(1, 10)] + band(f"Fotoğraflarla {il['baslik']}", ORNG)
        cells, row = [], []
        for f in fotos:
            w = 84 * mm
            with PILImage.open(KOK / f["dosya"]) as im:
                r = im.height / im.width
            r = min(r, 0.75)
            row.append([Image(str(KOK / f["dosya"]), width=w, height=w * r), Spacer(1, 2),
                        P(f"<b>{f['aciklama']}</b><br/>Kaynak: {f['kaynak']}", "sm")])
            if len(row) == 2: cells.append(row); row = []
        if row: cells.append(row + [""])
        t = Table(cells, colWidths=[87 * mm, 87 * mm])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        St.append(t)
    St.append(br())
    # 5) İlçe kartları
    St += band(f"{il['baslik']} ilçeleri tek tek", renk)
    R = G.renkler(il)
    for x in il["ilceler"]:
        k = kadro.get(x["excel"], {"k": 0, "alan": {}})
        col = H(R[x["excel"]])
        hd = Table([[P(f"<b>{x['ad']}</b>", "band"), P(f"<b>{k['k']} kadro</b><br/>{alan_metni(k['alan'])}", "hw"),
                     P(f"Değerlendirme<br/><b>{x['puanim']}</b>", "hw")]], colWidths=[58 * mm, 72 * mm, 44 * mm])
        hd.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), col), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 4),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        rows = [["Merkeze", f"{x['km']} km", "Nüfus", x["nufus"]], ["Okullar", x["okullar"], "Kira", x["kira"]],
                ["Sağlık", x["saglik"], "", ""],
                [P("<font color='#16a34a'><b>+ Artı</b></font>", "c"), x["arti"],
                 P("<font color='#dc2626'><b>− Eksi</b></font>", "c"), x["eksi"]]]
        bd = Table([[c if not isinstance(c, str) else P(c, "cb" if i in (0, 2) else "c") for i, c in enumerate(r)]
                    for r in rows], colWidths=[22 * mm, 66 * mm, 20 * mm, 66 * mm])
        bd.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, col), ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
                                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("SPAN", (1, 2), (3, 2)),
                                ("LEFTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 3),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("BACKGROUND", (0, 3), (-1, 3), H("#f8fafc"))]))
        St.append(KeepTogether([hd, bd, Spacer(1, 8)]))
    St.append(br())
    # 6) Özet + Sivas + kaynaklar
    St += band(f"{il['baslik']} için özet sıralama", GRN)
    St.append(table([["Sıra", "Seçenek", "Neden"]] + il["ozet"], [14 * mm, 72 * mm, 88 * mm], GRN))
    St += [Spacer(1, 6), callout(f"<b>Kısaca {il['baslik']}:</b> {il['kisaca']}", "#f0fdf4", "#22c55e"), Spacer(1, 10)]
    St += band("Sivas bağlantısı", PURP)
    St.append(table([["Yol", "Süre / mesafe"]] + il["sivas"], [60 * mm, 114 * mm], PURP))
    St += [Spacer(1, 10), P("<b>Kaynaklar</b>", "cb"), Spacer(1, 2)]
    from reportlab.platypus import Paragraph
    for t in il["kaynaklar"]:
        St.append(Paragraph(t, S["sm"], bulletText="–"))
    doc.build(St)
    print("✓", out.relative_to(KOK))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    KAD = kadro_verisi()
    slugs = [p.stem for p in sorted(ILLER.glob("*.json"))] if sys.argv[1] == "--hepsi" else sys.argv[1:]
    for s in slugs:
        il_pdf(s, KAD)
