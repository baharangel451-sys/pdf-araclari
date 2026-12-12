"""Kapak + kullanım rehberi + genel bilgiler + tüm ilçeler karşılaştırması + içindekiler üretir, ardından il
PDF'lerini kadro sayısına göre sıralayıp tek dosyada birleştirir (yer imleri ve sayfa numaralarıyla).
Kullanım:  python motor/birlestir.py   ->  cikti/Ingilizce_Atama_Tercih_Rehberi.pdf
"""
import io
import json
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import BaseDocTemplate, Frame, PageBreak, PageTemplate, Spacer, Table, TableStyle

sys.path.insert(0, str(Path(__file__).parent))
from il_pdf import OLCUT, SIVAS, VAN, km_sure, memleket_tahmini
from ortak import (BLU, CIKTI, GRN, H, IL_PDF, ILLER, MUT, ORNG, PURP, RED, TEAL, W, P, alan_metni, band, callout,
                   footer_fn, kadro_verisi, table)

GENEL = json.load(open(ILLER.parent / "genel.json", encoding="utf-8"))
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


def kisa_km(km):
    return "veri yok" if km is None else f"~{round(km / 10) * 10:.0f}"


def on_kisim(sayfa_no=None):
    out = CIKTI / "_on_kisim.pdf"
    doc = BaseDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm,
                          bottomMargin=15 * mm)
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(18 * mm, 15 * mm, W, 268 * mm)],
                                       onPage=footer_fn("Genel bakış"))])
    S = []
    cov = Table([[P("İNGİLİZCE ÖĞRETMENİ ATAMA TERCİH REHBERİ", "t")],
                 [P("İl ve İlçe Analizi", "ts")],
                 [P(f"{len(iller)} il · {ilce_say} ilçe · {toplam} kadro · Hazırlanma: {GENEL['tarih']}", "ts")],
                 [P("Kullananlar: sen (Sivaslı) ve Suden (Vanlı). Her ilçe için Sivas'a ve Van'a uzaklık verilmiştir.", "ts")]],
                colWidths=[W])
    cov.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEAL), ("LEFTPADDING", (0, 0), (-1, -1), 12),
                             ("TOPPADDING", (0, 0), (0, 0), 16), ("BOTTOMPADDING", (0, -1), (-1, -1), 16),
                             ("ROUNDEDCORNERS", [6, 6, 6, 6])]))
    S += [cov, Spacer(1, 8)]
    S.append(callout("<b>Bu bir şehir tanıtım dosyası değil, atama karar destek rehberidir.</b> Her ilçe şu soruyla "
                     "değerlendirildi: <i>“Buraya İngilizce öğretmeni olarak atandım. Ailemden uzakta tek başıma yaşayacağım. "
                     "Burada nasıl bir hayatım olur?”</i>", "#f0fdfa", "#14b8a6"))
    S += [Spacer(1, 8)] + band("İçindekiler", PURP)
    rows = [["İl", "İlçe", "Kadro", "Van'a", "Sivas'a", "Sayfa"]]
    for il in iller:
        rows.append([il["baslik"], str(len(KAD[il["excel_il"]])), str(il["_toplam"]),
                     f"{il['van_km']:.0f} km" if il["excel_il"] != "VAN" else "—", f"{il['sivas_km']:.0f} km",
                     str(sayfa_no[il["_slug"]]) if sayfa_no else "…"])
    S.append(table(rows, [50 * mm, 20 * mm, 22 * mm, 28 * mm, 28 * mm, 26 * mm], PURP))
    S.append(PageBreak())
    # Okuma rehberi
    S += band("Rehber nasıl okunur?", BLU)
    S.append(table([["İşaret", "Anlamı"],
                    ["Kaynaklı", "Resmî kurum, TÜİK, MGM, ilan sitesi ya da haber kaynağına dayanan bilgi (kaynak il sonunda)."],
                    ["Tahmin", "Kaynakların birleştirilmesiyle ya da hesapla elde edilen yaklaşık değer; “~” ile de işaretli."],
                    ["Yorum", "Öğretmen, yerel halk veya forum yorumu; tekil deneyimdir, genelleme değildir."],
                    ["veri yok", "Araştırmada güvenilir bilgi bulunamadı; tahmin üretilmedi."],
                    ["? (puan)", "Veri yetersiz olduğu için puan verilmedi."]], [30 * mm, 144 * mm], BLU))
    S += [Spacer(1, 8)] + band("Her ilçede 7 ölçüt", GRN)
    S.append(table([["Ölçüt", "Neye bakıldı"]] + [[o, GENEL["olcut_aciklama"][i]] for i, o in enumerate(OLCUT)],
                   [44 * mm, 130 * mm], GRN))
    S += [Spacer(1, 8)] + band("Excel'deki kod ne demek?", ORNG)
    S.append(table([["Kod", "Anlamı", "Yıllık hizmet puanı"]] + GENEL["kodlar"], [26 * mm, 104 * mm, 44 * mm], ORNG))
    S += [Spacer(1, 3), P(GENEL["kod_notu"], "sm"), PageBreak()]
    # Genel bilgiler: maaş, ev kiralama
    S += band("Para: maaş ve ev tutmanın başlangıç masrafları", ORNG)
    S.append(table([["Konu", "Bilgi", "Kaynak"]] + GENEL["para"], [36 * mm, 104 * mm, 34 * mm], ORNG))
    S += [Spacer(1, 8)] + band("Ev tutarken bakılacaklar (tek yaşayan kadın öğretmen için)", RED)
    S.append(table([["#", "Kontrol"]] + [[str(i + 1), t] for i, t in enumerate(GENEL["ev_kontrol"])], [10 * mm, 164 * mm], RED))
    S += [Spacer(1, 8)] + band("Tercihten önce İlçe MEM'e ve okula sor", BLU)
    S.append(table([["#", "Soru"]] + [[str(i + 1), t] for i, t in enumerate(GENEL["sorular"])], [10 * mm, 164 * mm], BLU))
    S.append(PageBreak())
    # Karşılaştırma
    S += band(f"Tüm ilçeler — karşılaştırma ({ilce_say} ilçe)", TEAL)
    S.append(P("Puanlar: Ya = yaşam maliyeti · Ev = ev bulma · So = sosyal · Ul = ulaşım · İk = iklim · Ka = kadın olarak tek "
               "yaşam · Öğ = öğretmenlik pratiği. Van ve Sivas mesafeleri ilçeden yaklaşık karayoludur.", "sm"))
    S.append(Spacer(1, 4))
    rows = [["İl", "İlçe", "Kadro", "Alan", "Merkeze", "Van'a", "Sivas'a", "Ya Ev So Ul İk Ka Öğ", "Genel"]]
    for il in iller:
        kad = KAD[il["excel_il"]]
        for x in sorted(il["ilceler"], key=lambda x: -kad.get(x["excel"], {"k": 0})["k"]):
            if x["excel"] not in kad:
                continue
            pu = " ".join("?" if p is None else f"{p:g}" for p, _ in x["degerlendirme"])
            rows.append([il["baslik"], x["ad"], str(kad[x["excel"]]["k"]), alan_metni(kad[x["excel"]]["alan"]),
                         "merkez" if x["excel"] == "MERKEZ" else f"{x['km']}",
                         kisa_km(memleket_tahmini(il, x, VAN, il["van_km"])),
                         kisa_km(memleket_tahmini(il, x, SIVAS, il["sivas_km"])), pu, x["puanim"]])
    S.append(table(rows, [17 * mm, 21 * mm, 10 * mm, 27 * mm, 13 * mm, 12 * mm, 13 * mm, 33 * mm, 28 * mm], TEAL, small=True))
    S += [Spacer(1, 8)] + band("Kaynaklar (genel)", MUT)
    for t in GENEL["kaynaklar"]:
        S.append(P(f"– {t}", "sm"))
    doc.build(S)
    return out


def numarala(writer):
    n = len(writer.pages)
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=A4)
    for i in range(n):
        c.setFont("DV", 7.5); c.setFillColor(MUT)
        if i > 0:
            c.drawRightString(A4[0] - 18 * mm, 8 * mm, f"{i + 1} / {n}")
        c.showPage()
    c.save(); buf.seek(0)
    for pg, ov in zip(writer.pages, PdfReader(buf).pages):
        pg.merge_page(ov)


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
w.add_outline_item("Genel bakış, rehber ve karşılaştırma", 0)
for il in iller:
    start = len(w.pages)
    for pg in PdfReader(il["_pdf"]).pages:
        w.add_page(pg)
    w.add_outline_item(f"{il['baslik']} ({il['_toplam']} kadro)", start)
numarala(w)
w.add_metadata({"/Title": "İngilizce Öğretmeni Atama Tercih Rehberi – İl ve İlçe Analizi"})
son = CIKTI / "Ingilizce_Atama_Tercih_Rehberi.pdf"
with open(son, "wb") as f:
    w.write(f)
on.unlink()
print(f"✓ {son}  ({len(w.pages)} sayfa)")
