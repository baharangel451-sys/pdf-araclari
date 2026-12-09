"""Ortak ayarlar: yollar, yazı tipleri, renkler, tablo yardımcıları, Excel okuma."""
import collections
from pathlib import Path

import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "veri"
ILLER = VERI / "iller"
CIKTI = KOK / "cikti"
GRAFIK = CIKTI / "grafikler"
IL_PDF = CIKTI / "iller"
EXCEL = VERI / "kadro_listesi.xlsx"
for p in (GRAFIK, IL_PDF):
    p.mkdir(parents=True, exist_ok=True)

pdfmetrics.registerFont(TTFont("DV", str(KOK / "fontlar" / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", str(KOK / "fontlar" / "DejaVuSans-Bold.ttf")))
registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")

H = colors.HexColor
INK = H("#1f2a37"); MUT = H("#6b7280"); LINE = H("#e5e7eb")
TEAL = H("#0f766e"); PURP = H("#7c3aed"); ORNG = H("#ea580c"); RED = H("#dc2626")
GRN = H("#16a34a"); BLU = H("#2563eb")
W = 174 * mm
PALET = ["#7c3aed", "#2563eb", "#0891b2", "#16a34a", "#ca8a04", "#ea580c", "#db2777",
         "#dc2626", "#4f46e5", "#0d9488", "#65a30d", "#9333ea"]


def _st(n, **k):
    return ParagraphStyle(n, fontName=k.pop("f", "DV"), **k)


S = {
    "t": _st("t", f="DVB", fontSize=24, leading=29, textColor=colors.white),
    "ts": _st("ts", fontSize=10.5, leading=14, textColor=colors.white),
    "band": _st("band", f="DVB", fontSize=14, leading=18, textColor=colors.white),
    "b": _st("b", fontSize=9.8, leading=13.6, textColor=INK),
    "c": _st("c", fontSize=9, leading=12.2, textColor=INK),
    "cb": _st("cb", f="DVB", fontSize=9, leading=12.2, textColor=INK),
    "hw": _st("hw", f="DVB", fontSize=9, leading=12, textColor=colors.white),
    "sm": _st("sm", fontSize=7.6, leading=10, textColor=MUT),
    "xs": _st("xs", fontSize=7.4, leading=9.6, textColor=INK),
    "xsb": _st("xsb", f="DVB", fontSize=7.4, leading=9.6, textColor=INK),
}


def P(t, s="b"):
    return Paragraph(str(t), S[s])


def band(text, color, sub=None):
    cells = [[P(text, "band")]] + ([[P(sub, "ts")]] if sub else [])
    t = Table(cells, colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                           ("ROUNDEDCORNERS", [4, 4, 4, 4])]))
    return [t, Spacer(1, 6)]


def table(rows, widths, color=TEAL, first_bold=True, small=False):
    cs, cbs = ("xs", "xsb") if small else ("c", "cb")
    data = [[P(c, "hw") for c in rows[0]]]
    for r in rows[1:]:
        data.append([c if not isinstance(c, str) else P(c, cbs if (i == 0 and first_bold) else cs)
                     for i, c in enumerate(r)])
    t = Table(data, colWidths=widths, repeatRows=1)
    s = [("BACKGROUND", (0, 0), (-1, 0), color), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
         ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("LEFTPADDING", (0, 0), (-1, -1), 5),
         ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 3 if small else 4),
         ("BOTTOMPADDING", (0, 0), (-1, -1), 3 if small else 4)]
    for i in range(2, len(data), 2):
        s.append(("BACKGROUND", (0, i), (-1, i), H("#f8fafc")))
    t.setStyle(TableStyle(s))
    return t


def callout(text, bg="#fff7ed", border="#fb923c"):
    t = Table([[P(text, "b")]], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), H(bg)), ("LINEBEFORE", (0, 0), (0, -1), 4, H(border)),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def footer_fn(etiket):
    def footer(c, d):
        c.saveState(); c.setFillColor(TEAL); c.rect(0, 0, A4[0], 4 * mm, stroke=0, fill=1)
        c.setFont("DV", 7.5); c.setFillColor(MUT)
        c.drawString(18 * mm, 8 * mm, f"İngilizce Atama 2025 · İlçe Araştırma Raporu · {etiket}")
        c.restoreState()
    return footer


def kadro_verisi():
    """{IL: {ILCE: {'k': toplam, 'alan': Counter, 'okullar': [(ad, kontenjan, kod)]}}}"""
    wb = openpyxl.load_workbook(EXCEL, data_only=True)
    ws = wb.active
    out = collections.OrderedDict()
    for r in list(ws.iter_rows(values_only=True))[1:]:
        if not r[1]:
            continue
        il, ilce, ad, kont, kod = r[1], r[2], r[3], int(r[4] or 0), r[5]
        d = out.setdefault(il, collections.OrderedDict()).setdefault(
            ilce, {"k": 0, "alan": collections.Counter(), "okullar": []})
        d["k"] += kont; d["alan"][kod] += kont; d["okullar"].append((ad, kont, kod))
    return out


def alan_metni(alan):
    return " · ".join(f"{a}: {n}" for a, n in sorted(alan.items()))
