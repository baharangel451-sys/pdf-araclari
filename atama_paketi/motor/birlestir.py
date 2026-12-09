"""Kapak + rehber + 93 ilçe karşılaştırma tablosu + içindekiler üretir, ardından il PDF'lerini
kadro sayısına göre sıralayıp tek dosyada birleştirir (yer imleriyle).
Kullanım:  python motor/birlestir.py   ->  cikti/Atama_Ilce_Raporu_TAMAMI.pdf
"""
import json
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import BaseDocTemplate, Frame, PageBreak, PageTemplate, Spacer, Table, TableStyle

sys.path.insert(0, str(Path(__file__).parent))
from ortak import (BLU, CIKTI, IL_PDF, ILLER, ORNG, PURP, TEAL, W, P, alan_metni, band, callout, footer_fn,
                   kadro_verisi, table)

KAD = kadro_verisi()
iller = []
for p in sorted(ILLER.glob("*.json")):
    il = json.load(open(p, encoding="utf-8"))
    pdf = IL_PDF / f"{p.stem}.pdf"
    if not pdf.exists():
        raise SystemExit(f"Önce üret: python motor/il_pdf.py {p.stem}")
    il["_slug"] = p.stem; il["_pdf"] = pdf
    il["_toplam"] = sum(v["k"] for v in KAD[il["excel_il"]].values())
    iller.append(il)
iller.sort(key=lambda x: -x["_toplam"])
eksik_il = set(KAD) - {x["excel_il"] for x in iller}
if eksik_il:
    print("UYARI — JSON'u olmayan iller:", sorted(eksik_il))

toplam = sum(x["_toplam"] for x in iller); ilce_say = sum(len(KAD[x["excel_il"]]) for x in iller)


def on_kisim(sayfa_no=None):
    out = CIKTI / "_on_kisim.pdf"
    doc = BaseDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm,
                          bottomMargin=15 * mm)
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(18 * mm, 15 * mm, W, 268 * mm)],
                                       onPage=footer_fn("Genel bakış"))])
    S = []
    cov = Table([[P("İngilizce Öğretmenliği Ataması<br/>İlçe Araştırma Raporu", "t")],
                 [P(f"2025 İngilizce Ataması (2024 KPSS) · {len(iller)} il · {ilce_say} ilçe · {toplam} kadro", "ts")]],
                colWidths=[W])
    cov.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEAL), ("LEFTPADDING", (0, 0), (-1, -1), 12),
                             ("TOPPADDING", (0, 0), (0, 0), 14), ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
                             ("ROUNDEDCORNERS", [6, 6, 6, 6])]))
    S += [cov, Spacer(1, 10)]
    S += band("İçindekiler", PURP)
    rows = [["İl", "İlçe", "Kadro", "Sayfa"]]
    for il in iller:
        rows.append([il["baslik"], str(len(KAD[il["excel_il"]])), str(il["_toplam"]),
                     str(sayfa_no[il["_slug"]]) if sayfa_no else "…"])
    S.append(table(rows, [70 * mm, 30 * mm, 34 * mm, 40 * mm], PURP))
    S.append(PageBreak())
    S += band("Excel'deki kod ne demek? (3/4, 3/5, 3/6)", ORNG)
    S.append(table([["Kod", "Anlamı", "Yıllık hizmet puanı*"],
                    ["3/4", "3. bölge · 4. hizmet alanı → genelde il/ilçe merkezi", "≈ 26,7"],
                    ["3/5", "3. bölge · 5. hizmet alanı → daha uzak / köy", "≈ 31,4"],
                    ["3/6", "3. bölge · 6. hizmet alanı → en zor koşullar", "≈ 36,1"],
                    ["2/4 · 2/5 · 2/6", "2. bölge illeri", "≈ 21,9 · 24,1 · 26,7"]], [30 * mm, 98 * mm, 46 * mm], ORNG))
    S += [Spacer(1, 3), P("* 9 Ocak 2026 yönetmeliği: puan günlük işliyor. 3. bölgedeki tüm okullar zorunlu çalışma kapsamında.", "sm"),
          Spacer(1, 10)]
    S += band("Tercihten önce İlçe MEM'e ve okula sor", BLU)
    S.append(table([["#", "Soru"], ["1", "Okul ilçe merkezine kaç km? Servis öğretmeni de alıyor mu?"],
                    ["2", "Lojman var mı, kimde, ısınması nasıl?"], ["3", "Okulda kaç öğretmen var? Kaç kadın öğretmen var?"],
                    ["4", "Kışın kaç gün yol kapanıyor / tatil oluyor?"],
                    ["5", "Bu okulda çalışmış bir öğretmenle konuşabilir miyim?"]], [12 * mm, 162 * mm], BLU))
    S += [Spacer(1, 8), callout("Her ildeki “Değerlendirme” ve “İlçe karnesi” puanları kaynaklara dayanan ama öznel "
                                "değerlendirmelerdir. Kira ve nüfus rakamları kaynak tarihleriyle birlikte verilmiştir.")]
    S.append(PageBreak())
    S += band(f"Tüm ilçeler — karşılaştırma ({ilce_say} ilçe)", TEAL)
    rows = [["İl", "İlçe", "Kadro", "Hizmet alanı", "Merkeze", "Değerlendirme"]]
    for il in iller:
        kad = KAD[il["excel_il"]]
        for x in sorted(il["ilceler"], key=lambda x: -kad.get(x["excel"], {"k": 0})["k"]):
            if x["excel"] not in kad:
                continue
            rows.append([il["baslik"], x["ad"], str(kad[x["excel"]]["k"]), alan_metni(kad[x["excel"]]["alan"]),
                         f"{x['km']} km", x["puanim"]])
    S.append(table(rows, [24 * mm, 30 * mm, 16 * mm, 40 * mm, 20 * mm, 44 * mm], TEAL, small=True))
    doc.build(S)
    return out


# 1. geçiş: sayfa sayısını öğren, 2. geçiş: doğru sayfa numaralarıyla içindekiler
on = on_kisim(); n_on = len(PdfReader(on).pages)
sayfa, cur = {}, n_on + 1
for il in iller:
    sayfa[il["_slug"]] = cur; cur += len(PdfReader(il["_pdf"]).pages)
on = on_kisim(sayfa)
assert len(PdfReader(on).pages) == n_on

w = PdfWriter()
for pg in PdfReader(on).pages:
    w.add_page(pg)
w.add_outline_item("Genel bakış ve karşılaştırma", 0)
for il in iller:
    start = len(w.pages)
    for pg in PdfReader(il["_pdf"]).pages:
        w.add_page(pg)
    w.add_outline_item(f"{il['baslik']} ({il['_toplam']} kadro)", start)
son = CIKTI / "Atama_Ilce_Raporu_TAMAMI.pdf"
with open(son, "wb") as f:
    w.write(f)
on.unlink()
print(f"✓ {son}  ({len(w.pages)} sayfa)")
