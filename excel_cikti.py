"""
EXCEL ÇIKTISI - malzeme listesi ve fiyat tablosu (openpyxl)
-----------------------------------------------------------
Üç sayfa üretir:
    1) Malzeme Listesi : adet, birim fiyat ve tutar (Excel formülleriyle)
    2) Hesap Özeti     : girdiler ve hesap sonuçları
    3) Kademeler       : her kademenin akımı, plaka gücü, sigorta, kontaktör ve kablo seçimi
Formüller sayesinde Excel'de adet veya fiyat değiştirilince toplamlar kendiliğinden güncellenir.
"""
from __future__ import annotations

from datetime import date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import katalog as K
import motor as M

MAVI = "0A7A3D"
ACIK = "EAF6EE"
PARA = '#,##0.00 "TL"'
INCE = Side(style="thin", color="C9D2DE")
CERCEVE = Border(left=INCE, right=INCE, top=INCE, bottom=INCE)


def _baslik_satiri(ws, satir, basliklar):
    for i, b in enumerate(basliklar, 1):
        c = ws.cell(row=satir, column=i, value=b)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=MAVI)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = CERCEVE


def _genislik(ws, genislikler):
    for i, w in enumerate(genislikler, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def excel_olustur(s: dict) -> bytes:
    g, m, h = s["girdi"], s["malzeme"], s["hesap"]
    wb = Workbook()

    # ------------------------------------------------ 1) Malzeme Listesi
    ws = wb.active
    ws.title = "Malzeme Listesi"
    ws["A1"] = "Kompanzasyon Panosu Malzeme ve Fiyat Listesi"
    ws["A1"].font = Font(bold=True, size=14, color=MAVI)
    ws["A2"] = (f"Tarih: {date.today():%d.%m.%Y}  ·  Marka: {K.MARKALAR[g.marka]['ad']}  ·  "
                f"Euro: {g.kur['EUR']} TL  ·  Dolar: {g.kur['USD']} TL  ·  Fiyatlar KDV hariç liste fiyatıdır")
    ws["A3"] = (f"Banka: {M.metin(s['secilen']['kademeler'])} = {M.tr(s['secilen']['toplam'])} kvar  ·  "
                f"Hedef cosφ {g.hedef}  ·  Hazırlayan: Emir Ayaz")
    for r in (1, 2, 3):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=9)

    basliklar = ["Sıra", "Grup", "Marka", "Ürün kodu", "Açıklama", "Adet", "Birim fiyat", "Tutar", "Not"]
    _baslik_satiri(ws, 5, basliklar)
    ws.row_dimensions[5].height = 32
    r0 = 6
    for i, sat in enumerate(m["satirlar"]):
        r = r0 + i
        degerler = [i + 1, sat["grup"], sat["marka"], sat["kod"], sat["tanim"], sat["adet"],
                    round(sat["liste"], 2) if sat["liste"] is not None else None,
                    f'=IF(G{r}="",0,F{r}*G{r})',
                    sat["not"] or ("Teklif alınmalı" if sat["liste"] is None else "")]
        for j, v in enumerate(degerler, 1):
            c = ws.cell(row=r, column=j, value=v)
            c.border = CERCEVE
            c.alignment = Alignment(vertical="top", wrap_text=j in (5, 9))
            if j in (7, 8):
                c.number_format = PARA
        if i % 2:
            for j in range(1, 10):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=ACIK)
    rn = r0 + len(m["satirlar"]) - 1

    a = rn + 2
    toplamlar = [("Ara toplam (KDV hariç)", f"=SUM(H{r0}:H{rn})", PARA),
                 ("KDV oranı (%)", K.KDV, "0"),
                 ("KDV tutarı", f"=H{a}*H{a + 1}/100", PARA),
                 ("Genel toplam", f"=H{a}+H{a + 2}", PARA)]
    for k, (ad, v, fmt) in enumerate(toplamlar):
        ws.cell(row=a + k, column=7, value=ad).font = Font(bold=True)
        c = ws.cell(row=a + k, column=8, value=v)
        c.number_format = fmt
        c.font = Font(bold=True, color="0A7A3D" if k == 3 else "000000", size=12 if k == 3 else 11)
    _genislik(ws, [6, 18, 18, 30, 50, 7, 16, 18, 44])
    ws.freeze_panes = "A6"

    # ------------------------------------------------ 2) Hesap Özeti
    w2 = wb.create_sheet("Hesap Özeti")
    oz = [("GİRDİLER", None, None),
          ("Şebeke gerilimi", g.u, "V"), ("Trafo gücü", g.trafo, "kVA"), ("Hedef cosφ", g.hedef, ""),
          ("En yüksek yük", g.p_max, "kW"), ("cosφ (en yüksek yük)", g.cos_max, ""),
          ("En düşük yük", g.p_min, "kW"), ("cosφ (en düşük yük)", g.cos_min, ""),
          (None, None, None),
          ("SONUÇLAR", None, None),
          ("Gerekli kondansatör gücü Qc", round(h["qc"], 1), "kvar"),
          ("Kademe dizisi", M.metin(s["secilen"]["kademeler"]), s["secilen"]["siralama"]),
          ("Banka toplam gücü", s["secilen"]["toplam"], "kvar"),
          ("Faz başına kapasite (üçgen)", round(h["kap_d"]), "µF"),
          ("Kondansatör anma gerilimi", m["un"], "V"),
          ("Röle", m["role"]["kod"] if m["role"] else "", ""),
          ("Akım trafosu", f"{m['ct_oran']}/5" if m["ct_oran"] else "teklif", "A"),
          ("Röle C/k ayarı", round(m["ck"], 3) if m["ck"] else "", "A")]
    oz += [(f"cosφ sonrası ({d['ad']})", round(d["cosfi2"], 3), f"Q/P %{d['oran']:.1f}") for d in s["durumlar"]]
    for i, (a_, b, c) in enumerate(oz, 1):
        w2.cell(row=i, column=1, value=a_)
        w2.cell(row=i, column=2, value=b)
        w2.cell(row=i, column=3, value=c)
        if a_ in ("GİRDİLER", "SONUÇLAR"):
            for j in (1, 2, 3):
                w2.cell(row=i, column=j).fill = PatternFill("solid", fgColor=MAVI)
                w2.cell(row=i, column=j).font = Font(bold=True, color="FFFFFF")
    _genislik(w2, [34, 30, 14])

    # ------------------------------------------------ 3) Kademeler
    w3 = wb.create_sheet("Kademeler")
    bas = ["Kademe (kvar)", "Adet", "Ic (A)", "Id = 1,43·Ic (A)", "Plaka gücü (kvar)", "Şebekede (kvar)",
           "Anma gerilimi (V)", "Sigorta (A)", "Kontaktör (kvar)", "Kablo (mm²)"]
    _baslik_satiri(w3, 1, bas)
    for i, d in enumerate(m["detay"], 2):
        for j, v in enumerate([d["q"], d["adet"], round(d["ic"], 1), round(d["id"], 1), round(d["qp"], 1),
                               round(d["q_gercek"], 1), d["un"], d["sigorta"], d["kontaktor"], d["kesit"]], 1):
            w3.cell(row=i, column=j, value=v).border = CERCEVE
    _genislik(w3, [16] * len(bas))

    tampon = BytesIO()
    wb.save(tampon)
    return tampon.getvalue()
