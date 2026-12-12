"""Bir ilin rehber bölümünü (PDF) üretir.
Kullanım:  python motor/il_pdf.py sanliurfa     (veri/iller/sanliurfa.json -> cikti/iller/sanliurfa.pdf)
           python motor/il_pdf.py --hepsi
JSON yapısı için: veri/iller/sanliurfa.json (örnek) ve motor/kontrol.py (zorunlu alanlar).
Tablolardaki 3. sütun bilgi türüdür: "K" kaynaklı/doğrulanmış · "T" tahmin · "Y" kullanıcı/öğretmen yorumu.
"""
import json
import math
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

sys.path.insert(0, str(Path(__file__).parent))
import grafikler as G
from ortak import (BLU, GRN, H, IL_PDF, ILLER, KOK, LINE, ORNG, PURP, RED, TEAL, W, P, S, alan_metni, band,
                   callout, footer_fn, kadro_verisi, table)

VAN = (38.50, 43.38); SIVAS = (39.75, 37.02)
TUR = {"K": "<font color='#15803d'><b>Kaynaklı</b></font>", "T": "<font color='#b45309'><b>Tahmin</b></font>",
       "Y": "<font color='#7c3aed'><b>Yorum</b></font>"}
OLCUT = ["Yaşam maliyeti", "Ev bulma", "Sosyal yaşam", "Ulaşım", "İklim", "Kadın olarak tek yaşam",
         "Öğretmenlik pratiği"]
PINK = H("#db2777"); SLATE = H("#334155"); AMBER = H("#b45309")


def img(path, ratio, w=W):
    return Image(str(path), width=w, height=w * ratio)


def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(d))


def sayi(s):
    """'~95' / '0' / '~5' gibi km metninden sayı."""
    try:
        return float(str(s).replace("~", "").replace(",", ".").split()[0])
    except (ValueError, IndexError):
        return None


def memleket_tahmini(il, x, hedef, yol_km):
    """İlçeden Van/Sivas'a yaklaşık karayolu: il merkezi karayolu mesafesi + kuş uçuşu farkı × 1,25."""
    if yol_km is None:
        return None
    m = il.get("il_merkezi") or next(({"lat": y["lat"], "lon": y["lon"]} for y in il["ilceler"] if y["excel"] == "MERKEZ"))
    if hedef == VAN and il["excel_il"] == "VAN":
        k = sayi(x["km"]); return k
    fark = hav((x["lat"], x["lon"]), hedef) - hav((m["lat"], m["lon"]), hedef)
    return max(5, yol_km + 1.25 * fark)


def km_sure(km):
    if km is None:
        return "veri yok"
    sa = km / 75
    s = f"{sa:.1f}".replace(".", ",") if sa < 10 else f"{sa:.0f}"
    return f"~{round(km / 5) * 5:.0f} km · ~{s} sa"


def tur_tablosu(rows, renk, basliklar=("Konu", "Bilgi", "Tür")):
    """[konu, bilgi, tür] satırları; tür boşsa 'Kaynaklı' sayılmaz, boş bırakılır."""
    data = [list(basliklar)]
    for r in rows:
        r = list(r) + [""] * (3 - len(r))
        data.append([r[0], r[1], TUR.get(r[2], r[2])])
    return table(data, [30 * mm, 124 * mm, 20 * mm], renk)


def satir_tablosu(rows, renk, w1=34 * mm):
    t = Table([[P(a, "cb"), P(b, "c")] for a, b in rows], colWidths=[w1, W - w1])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, renk), ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 5),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                           ("BACKGROUND", (0, 0), (0, -1), H("#f8fafc"))]))
    return t


def puan_metni(p):
    if p is None:
        return "<font color='#6b7280'><b>veri yetersiz</b></font>"
    renk = {1: "#dc2626", 2: "#ea580c", 3: "#ca8a04", 4: "#65a30d", 5: "#16a34a"}[int(round(p))]
    return f"<font color='{renk}'><b>{str(p).replace('.', ',')}/5</b></font>"


def ilce_karti(il, x, kadro, renk_hex):
    col = H(renk_hex)
    k = kadro.get(x["excel"], {"k": 0, "alan": {}})
    el = []
    hd = Table([[P(f"<b>{x['ad']}</b>", "band"), P(f"<b>{k['k']} kadro</b><br/>{alan_metni(k['alan'])}", "hw"),
                 P(f"Genel değerlendirme<br/><b>{x['puanim']}</b>", "hw")]], colWidths=[58 * mm, 66 * mm, 50 * mm])
    hd.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), col), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    van = memleket_tahmini(il, x, VAN, il.get("van_km")); siv = memleket_tahmini(il, x, SIVAS, il.get("sivas_km"))
    merkez_satiri = "il merkezi" if x["excel"] == "MERKEZ" else f"{x['km']} km"
    ust = Table([[P("İl merkezine", "cb"), P(merkez_satiri, "c"), P("Nüfus", "cb"), P(x["nufus"], "c")],
                 [P("Van'a (Suden)", "cb"), P(km_sure(van), "c"), P("Sivas'a (sen)", "cb"), P(km_sure(siv), "c")]],
                colWidths=[26 * mm, 61 * mm, 26 * mm, 61 * mm])
    ust.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, col), ("LINEBELOW", (0, 0), (-1, 0), 0.4, LINE),
                             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 5),
                             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                             ("BACKGROUND", (0, 0), (-1, -1), H("#f8fafc"))]))
    el.append(KeepTogether([hd, ust, Spacer(1, 4)]))
    imk = " · ".join(f"<b>{a}:</b> {b}" for a, b in x["imkanlar"])
    rows = [("Genel yapı", x["yapi"]), ("İmkânlar", imk), ("Boş zaman", x["sosyal"]),
            ("Kira 1+1", x["kira1"]), ("Kira 2+1", x["kira2"]), ("Ev bulma", x["ev_bulma"]),
            ("Nerede ev aranır", x["mahalle"]), ("Ulaşım", x["ulasim"]), ("Kış", x["kis"]),
            ("Okullar ve okula ulaşım", x["okul"]), ("Kadın olarak tek yaşam", x["kadin"])]
    el.append(satir_tablosu(rows, col))
    el.append(Spacer(1, 4))
    el.append(callout("<b>“Buraya yeni atandım. Hangi bölgede ev aramalıyım, ne kadar kira öderim, okula nasıl giderim?”</b>"
                      f"<br/>{x['cevap']}", "#eff6ff", "#3b82f6"))
    el.append(Spacer(1, 4))
    sen = "<br/>".join(f"• {s}" for s in x["senaryo"])
    dg = [[P("<b>Günlük hayat senaryosu</b>", "cb"), P(sen, "c")]]
    t = Table(dg, colWidths=[34 * mm, W - 34 * mm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, col), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("BACKGROUND", (0, 0), (0, -1), H("#f8fafc"))]))
    el.append(t); el.append(Spacer(1, 4))
    drows = [["Ölçüt", "Puan", "Neden"]] + [[OLCUT[i], puan_metni(p), n] for i, (p, n) in enumerate(x["degerlendirme"])]
    el.append(KeepTogether([table(drows, [40 * mm, 24 * mm, 110 * mm], col)]))
    el.append(Spacer(1, 12))
    return el


def il_pdf(slug, KAD=None):
    il = json.load(open(ILLER / f"{slug}.json", encoding="utf-8"))
    KAD = KAD or kadro_verisi()
    kadro = KAD[il["excel_il"]]
    renk = H(il.get("renk", "#0f766e"))
    toplam = sum(v["k"] for v in kadro.values())
    eksik = set(kadro) - {x["excel"] for x in il["ilceler"]}
    if eksik:
        raise SystemExit(f"{slug}: JSON'da eksik ilçe(ler): {sorted(eksik)}")
    B = il["baslik"]

    out = IL_PDF / f"{slug}.pdf"
    doc = BaseDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm,
                          bottomMargin=15 * mm, title=f"{B} — İl ve İlçe Analizi")
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(18 * mm, 15 * mm, W, 268 * mm, id="f")],
                                       onPage=footer_fn(B.upper()))])
    St = []
    # 1) Künye + harita
    St += band(B.upper(), renk, f"{len(kadro)} ilçe · {toplam} kadro · {il.get('alt_baslik', '')}")
    St.append(callout(f"<b>Kısaca {B}:</b> {il['kisaca']}", "#f0fdf4", "#22c55e"))
    St += [Spacer(1, 6), table([["Başlık", "Bilgi"]] + il["kunye"], [42 * mm, 132 * mm], renk)]
    hp, hr = G.harita(il, kadro, slug)
    St += [Spacer(1, 6), img(hp, hr), PageBreak()]
    # 2) Kadro + ilçe değerlendirme ısı haritası
    kp, kr = G.kadro_grafik(il, kadro, slug); np_, nr = G.karne(il, slug)
    St += band("Kadrolar nerede?", PURP) + [img(kp, kr), Spacer(1, 8)]
    St += band("İlçeler 7 ölçütte (1 = zayıf · 5 = güçlü · ? = veri yetersiz)", GRN) + [img(np_, nr)]
    St.append(KeepTogether([Spacer(1, 8)] + band(f"{B} için özet sıralama", GRN) +
                           [table([["Sıra", "Seçenek", "Neden"]] + il["ozet"], [14 * mm, 64 * mm, 96 * mm], GRN)]))
    St.append(PageBreak())
    # 3) Demografi + ekonomi + bütçe
    St += band("Demografik yapı ve şehrin karakteri", SLATE)
    St.append(tur_tablosu(il["demografi"], SLATE))
    St += [Spacer(1, 8)] + band("Ekonomi ve yaşam maliyeti", AMBER)
    St.append(tur_tablosu(il["ekonomi"], AMBER))
    rp, rr = G.kira_grafik(il, slug)
    if rp:
        St += [Spacer(1, 6), img(rp, rr)]
    St += [CondPageBreak(70 * mm), Spacer(1, 6)] + band("Öğretmen maaşıyla tek başına aylık bütçe", AMBER)
    St.append(table([["Kalem", "Aylık tutar", "Not"]] + il["butce"], [40 * mm, 40 * mm, 94 * mm], AMBER))
    if il.get("butce_notu"):
        St += [Spacer(1, 4), callout(il["butce_notu"], "#fffbeb", "#f59e0b")]
    St.append(PageBreak())
    # 4) İklim + ulaşım + Van/Sivas
    St += band("İklim", BLU)
    ip, ir = G.iklim_grafik(il, slug)
    if ip:
        St += [img(ip, ir), Spacer(1, 4)]
    St.append(tur_tablosu(il["iklim_notlari"], BLU))
    St += [Spacer(1, 8)] + band("Ulaşım ve konum", TEAL)
    St.append(tur_tablosu(il["ulasim"], TEAL))
    St += [CondPageBreak(55 * mm), Spacer(1, 8)] + band("Van'a (Suden) ve Sivas'a (sen) ulaşım — il merkezinden", PURP)
    St.append(table([["Hedef", "Mesafe", "Özel araçla", "Otobüs", "Uçak / tren"]] + il["memleket"],
                    [22 * mm, 26 * mm, 26 * mm, 48 * mm, 52 * mm], PURP))
    St += [Spacer(1, 3), P("İlçelerden Van ve Sivas mesafeleri ilçe kartlarında verilmiştir; onlar il merkezi mesafesinden "
                           "türetilmiş yaklaşık değerlerdir (Tahmin).", "sm"), PageBreak()]
    # 5) Sosyal + kültür
    St += band("Sosyal yaşam (il merkezi)", ORNG)
    St.append(tur_tablosu(il["sosyal"], ORNG))
    St += [Spacer(1, 8)] + band("Yemek ve kültür", ORNG)
    St.append(table([["Konu", "Bilgi"]] + il["kultur"], [34 * mm, 140 * mm], ORNG))
    St.append(PageBreak())
    # 6) Kadın öğretmen olarak güvenlik
    St += band("Kadın öğretmen olarak güvenlik ve yaşam", PINK)
    St.append(tur_tablosu(il["kadin"], PINK))
    St += [Spacer(1, 8)] + band("Kamuya yansımış olaylar (öğretmenler ve eğitim çalışanları)", RED)
    if il.get("olaylar"):
        St.append(table([["Tarih", "Yer", "Ne oldu", "Kaynak"]] +
                        [[o["tarih"], o["yer"], o["ozet"], o["kaynak"]] for o in il["olaylar"]],
                        [20 * mm, 26 * mm, 96 * mm, 32 * mm], RED, small=True))
    else:
        St.append(P("Araştırmada öğretmenleri hedef alan, kamuya yansımış bir olaya rastlanmadı.", "c"))
    St += [Spacer(1, 3), P(il.get("suc_verisi", "Resmî, ilçe bazlı suç istatistiği yayımlanmıyor; tekil olaylar ilçenin "
                                  "geneli hakkında hüküm değildir."), "sm"), Spacer(1, 6)]
    St.append(table([["Risk", "Nerede", "Ne yapmalı"]] + il["riskler"], [30 * mm, 52 * mm, 92 * mm], RED))
    St.append(PageBreak())
    # 7) Öğretmenlik
    St += band("Öğretmenlik, okul koşulları ve öğretmen ağı", GRN)
    St.append(tur_tablosu(il["ogretmenlik"], GRN))
    St.append(PageBreak())
    # 8) İlçeler
    St += band(f"{B}: kontenjan açılan ilçeler tek tek", renk)
    R = G.renkler(il)
    sira = sorted(il["ilceler"], key=lambda x: -kadro.get(x["excel"], {"k": 0})["k"])
    for x in sira:
        St += ilce_karti(il, x, kadro, R[x["excel"]])
    # 9) Kaynaklar
    St += [CondPageBreak(40 * mm)] + band(f"{B} — kaynaklar", SLATE)
    for t in il["kaynaklar"]:
        if isinstance(t, dict):
            u = t.get("url", "")
            t = f"{t['metin']}" + (f" — <link href='{u}' color='#2563eb'>{u}</link>" if u else "")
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
