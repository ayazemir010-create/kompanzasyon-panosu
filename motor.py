"""
MOTOR - hesap çekirdeği (arayüzden bağımsız, saf fonksiyonlar)
---------------------------------------------------------------
Akış (Proje raporu Bölüm 7):
    Girdi -> Hesap -> Kademe -> Malzeme -> Çıktı

Bu dosyada Streamlit yoktur; aynı fonksiyonlar test_motor.py ile
arayüz açılmadan da doğrulanır.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import combinations_with_replacement

import katalog as K

KOK3 = math.sqrt(3)


# ======================================================================
# GİRDİ
# ======================================================================
@dataclass
class Girdi:
    u: float = 400            # şebeke gerilimi, faz-faz (V)
    trafo: float = 1000       # trafo gücü (kVA)
    hedef: float = 0.95       # hedef cosφ
    p_max: float = 400        # en yüksek yük (kW)
    cos_max: float = 0.75     # en yüksek yükteki cosφ
    p_min: float = 280        # en düşük yük (kW)
    cos_min: float = 0.75     # en düşük yükteki cosφ
    marka: str = "ENTES"
    max_kademe: int = 12      # rölenin en çok çıkış sayısı
    kur: dict = field(default_factory=lambda: dict(K.KUR))

    def denetle(self) -> list[str]:
        """Giriş değerlerini kontrol eder; hata mesajlarının listesini döndürür."""
        h = []
        if not 100 <= self.u <= 1000:
            h.append("Şebeke gerilimi 100–1000 V arasında olmalı.")
        if self.trafo <= 0:
            h.append("Trafo gücünü girin.")
        if self.p_max <= 0 or self.p_min <= 0:
            h.append("En yüksek ve en düşük yük gücünü girin.")
        for c, ad in ((self.cos_max, "En yüksek yükteki cosφ"), (self.cos_min, "En düşük yükteki cosφ")):
            if not 0.3 <= c <= 1:
                h.append(f"{ad} 0,30–1,00 arasında olmalı.")
        if not 0.8 <= self.hedef <= 1:
            h.append("Hedef cosφ 0,80–1,00 arasında olmalı.")
        if self.kur.get("EUR", 0) <= 0 or self.kur.get("USD", 0) <= 0:
            h.append("Döviz kurlarını girin.")
        return h


# ======================================================================
# 1) HESAP
# ======================================================================
def tan_fi(c: float) -> float:
    """tanφ = √(1 − cos²φ) / cosφ"""
    return math.sqrt(1 - c * c) / c


def kondansator_gucu(p: float, c1: float, c2: float) -> float:
    """Qc = P·(tanφ1 − tanφ2)  [kvar]"""
    return 0.0 if c1 >= c2 else p * (tan_fi(c1) - tan_fi(c2))


def hat_akimi(s: float, u: float) -> float:
    """I = 1000·S / (√3·U)  [A]"""
    return 1000 * s / (KOK3 * u)


def kapasite_uf(qc: float, u: float, f: float = 50, ucgen: bool = True) -> float:
    """Faz başına kapasite [µF]. Üçgen: Q = 3·U²·ω·C, yıldız: Q = U²·ω·C  →  QΔ = 3·QY"""
    return qc * 1000 / ((3 if ucgen else 1) * u * u * 2 * math.pi * f) * 1e6


def durum(ad: str, p: float, cosfi: float, u: float, hedef: float) -> dict:
    """Bir yük durumunun (maksimum / minimum) güç üçgeni ve kompanzasyon ihtiyacı."""
    q = p * tan_fi(cosfi)
    s = math.hypot(p, q)
    s2 = p / max(cosfi, hedef)
    return {"ad": ad, "p": p, "q": q, "s": s, "cosfi": cosfi, "akim": hat_akimi(s, u),
            "qc": kondansator_gucu(p, cosfi, hedef), "s2": s2, "akim2": hat_akimi(s2, u)}


def epdk_siniri(trafo: float) -> float:
    """EPDK endüktif reaktif sınırı: 50 kVA üstü %20, altı %33."""
    return 0.20 if trafo > 50 else 0.33


def hesapla(g: Girdi) -> dict:
    durumlar = [durum("Maksimum yük", g.p_max, g.cos_max, g.u, g.hedef),
                durum("Minimum yük", g.p_min, g.cos_min, g.u, g.hedef)]
    maks = max(durumlar, key=lambda d: d["qc"])
    minimum = min(durumlar, key=lambda d: d["qc"])
    uyarilar = []
    sinir = epdk_siniri(g.trafo)
    if tan_fi(g.hedef) > sinir:
        uyarilar.append(f"Hedef cosφ {tr(g.hedef, 2)} ile Q/P ≈ %{tr(100 * tan_fi(g.hedef), 0)} olur; "
                        f"EPDK endüktif sınırı %{sinir * 100:.0f}. Ceza almamak için hedef en az "
                        f"{tr(1 / math.sqrt(1 + sinir * sinir), 3)} olmalı.")
    if g.hedef >= 0.995:
        uyarilar.append("Hedef 1,00'a çok yakın; tasarım hafif endüktif kalmalı.")
    return {"durumlar": durumlar, "maks": maks, "minimum": minimum, "qc": maks["qc"],
            "kap_d": kapasite_uf(maks["qc"], g.u, 50, True), "kap_y": kapasite_uf(maks["qc"], g.u, 50, False),
            "uyarilar": uyarilar}


# ======================================================================
# 2) KADEME
# ======================================================================
STANDART = [2.5, 5, 7.5, 10, 12.5, 15, 20, 25, 30, 40, 50, 60, 75, 100]   # standart kademe güçleri (kvar)
SIRALAMALAR = ["1:1:1", "1:2:2", "1:2:4"]


def oranlar(siralama: str, n: int) -> list[int]:
    if siralama == "1:1:1":
        return [1] * n
    if siralama == "1:2:2":
        return [1] + [2] * (n - 1)
    return [1, 2] + [4] * (n - 2)


def adaylar(qc_maks, qc_min, q_yuk_min, max_kademe, min_kurali=True, ust_oran=1.25) -> list[dict]:
    """Kurallara uyan kademe dizilerini üretir ve puana göre sıralar.
    Puan = %fazlalık + 3·n + %çözünürlük   (küçük olan iyi)"""
    sonuc = []
    for q1 in STANDART:
        if min_kurali and qc_min > 0 and q1 > qc_min:      # en küçük kademe hafif yük ihtiyacını aşmamalı
            continue
        if q1 > q_yuk_min:                                   # aşırı kompanzasyon olmamalı
            continue
        for sir in SIRALAMALAR:
            for n in range(3, max_kademe + 1):
                k = [q1 * r for r in oranlar(sir, n)]
                if any(x not in STANDART for x in k):
                    break
                t = sum(k)
                if t < qc_maks:
                    continue
                if t > ust_oran * qc_maks:
                    break
                puan = 100 * (t - qc_maks) / qc_maks + 3 * n + 100 * q1 / qc_maks
                sonuc.append({"siralama": sir, "kademeler": k, "toplam": t, "q1": q1, "puan": puan})
                break
    return sorted(sonuc, key=lambda a: a["puan"])


def metin(kademeler: list[float]) -> str:
    """[15, 30, 60, 60, 60] → '1×15 + 1×30 + 3×60 kvar'"""
    say = {}
    for q in kademeler:
        say[q] = say.get(q, 0) + 1
    return " + ".join(f"{n}×{tr(q)}" for q, n in sorted(say.items())) + " kvar"


def kademe_sec(kademeler: list[float], hedef: float) -> tuple[list[float], float]:
    """Röle davranışı: hedefi aşmadan en büyük kademeden başlayarak devreye alır."""
    secilen, t = [], 0.0
    for k in sorted(kademeler, reverse=True):
        if t + k <= hedef + 1e-9:
            secilen.append(k)
            t += k
    return secilen, t


def durum_kademe(d: dict, kademeler: list[float], trafo: float) -> dict:
    secilen, toplam = kademe_sec(kademeler, d["qc"])
    q2 = d["q"] - toplam
    s2 = math.hypot(d["p"], q2)
    oran = 100 * q2 / d["p"]
    uygun = (-15 <= oran <= 20) if trafo > 50 else (-20 <= oran <= 33)
    return {"ad": d["ad"], "ihtiyac": d["qc"], "devrede": toplam, "secilen": secilen, "kalan": d["qc"] - toplam,
            "cosfi2": d["p"] / s2 if s2 else 1.0, "oran": oran, "uygun": uygun}


# ======================================================================
# 3) MALZEME
# ======================================================================
KABLO_AKIM = [(2.5, 24), (4, 32), (6, 41), (10, 57), (16, 76), (25, 101), (35, 125), (50, 151), (70, 192), (95, 232), (120, 269)]


def ust_sec(liste: list[dict], deger: float, tol: float = 1.0):
    """Listeden değeri 'deger' ve üstü olan en küçük kalemi seçer; yoksa None."""
    for x in sorted(liste, key=lambda x: x["deger"]):
        if x["deger"] >= deger * tol - 1e-9:
            return x
    return None


def plaka(qef: float, u: float, uan: float) -> float:
    """Şebekede (U) Qef vermesi için anma gerilimi Uan olan kondansatörün plaka gücü: Q ∝ U²"""
    return qef * (uan / u) ** 2


def kondansator_kombin(liste: list[dict], qp: float, tl) -> dict:
    """Bir kademenin plaka gücünü en fazla 3 üniteyle karşılar.
    Önce toplamı gerekli gücün %95–110'u arasında kalan (IEC 60831 toleransı) en ucuz kombinasyon,
    yoksa gerekli güce en yakın üstteki kombinasyon seçilir."""
    bilgi = []
    for n in (1, 2, 3):
        for u in combinations_with_replacement(sorted(liste, key=lambda x: x["deger"]), n):
            bilgi.append({"uniteler": list(u), "toplam": sum(x["deger"] for x in u), "fiyat": sum(tl(x) for x in u)})
    bantta = sorted((b for b in bilgi if 0.95 * qp <= b["toplam"] <= 1.10 * qp), key=lambda b: b["fiyat"])
    if bantta:
        return bantta[0]
    ustte = sorted((b for b in bilgi if b["toplam"] >= 0.97 * qp), key=lambda b: (b["toplam"], b["fiyat"]))
    return ustte[0] if ustte else max(bilgi, key=lambda b: b["toplam"])


def malzeme(g: Girdi, s: dict) -> dict:
    M = K.MARKALAR[g.marka]
    E = K.MARKALAR["ENTES"]
    O = K.ORTAK

    def tl(it):
        """Kalemin liste fiyatını TL'ye çevirir (döviz kuru ve ENTES güncelleme katsayısı)."""
        if it is None or it.get("fiyat") is None:
            return None
        kur = 1 if it["pb"] == "TL" else g.kur[it["pb"]]
        return it["fiyat"] * kur * (K.ENTES_TL_KATSAYI if it.get("guncelle") else 1)

    satirlar, detay = [], []

    def ekle(grup, it, marka, adet, tanim, not_=""):
        satirlar.append({"grup": grup, "marka": marka, "kod": it["kod"] if it else "—", "tanim": tanim, "adet": adet,
                         "liste": tl(it) if it else None, "not": not_})

    def kaynakli(kat, marka_obj, *arg):
        """Seçilen markada uygun kalem yoksa ENTES'e düşer."""
        it = ust_sec(marka_obj[kat], *arg) if kat in marka_obj else None
        if it:
            return it, marka_obj["ad"], False
        return (ust_sec(E[kat], *arg) if kat in E else None), "ENTES", True

    # --- Röle ve akım trafosu
    n = len(s["secilen"]["kademeler"])
    role, role_marka, yedek = kaynakli("role", M, n)
    i_maks = max(d["akim"] for d in s["hesap"]["durumlar"])
    ct = ust_sec(E["ct"], 1.2 * i_maks)
    ct_oran = ct["deger"] if ct else None
    ck = hat_akimi(s["secilen"]["q1"], g.u) / (ct_oran / 5) if ct_oran else None
    ekle("Kontrol", role, role_marka, 1, (role["ad"] if role else "Röle") + (" (markada uygun çıkış yok)" if yedek else ""))
    ekle("Ölçü", ct, "ENTES", role.get("ct", 1) if role else 1,
         f"Akım trafosu {ct_oran}/5 A, kl. 1" if ct else "Akım trafosu > 1500/5 A — teklif alınmalı",
         f"Imax {tr(i_maks, 0)} A × 1,2 = {tr(1.2 * i_maks, 0)} A" if ct else "")

    # --- Kondansatör anma gerilimi: şebeke geriliminin en az %5 üstü (IEC 60831 sürekli aşırı gerilim payı)
    umin = 1.05 * g.u

    def sinif(kond):
        return next((v for v in sorted(kond) if v >= umin - 1e-9), None)

    kond_marka, un = M, sinif(M["kondansator"])
    if un is None:
        kond_marka, un = E, sinif(E["kondansator"])

    # --- Kademeler
    gruplar = {}
    for q in s["secilen"]["kademeler"]:
        gruplar[q] = gruplar.get(q, 0) + 1
    for q, adet in sorted(gruplar.items()):
        grup = f"Kademe {tr(q)} kvar"
        ic = hat_akimi(q, g.u)
        id_ = 1.43 * ic
        qp = plaka(q, g.u, un)
        kb = kondansator_kombin(kond_marka["kondansator"][un], qp, tl)
        q_gercek = kb["toplam"] * (g.u / un) ** 2
        sayac = {}
        for u in kb["uniteler"]:
            sayac.setdefault(u["kod"], [u, 0])[1] += 1
        for i, (u, k) in enumerate(sayac.values()):
            ekle(grup, u, kond_marka["ad"], adet * k, f"Kondansatör {tr(u['deger'])} kvar @ {un} V",
                 "" if i else f"Gerekli plaka {tr(qp, 1)} kvar → {' + '.join(tr(x['deger']) for x in kb['uniteler'])} kvar; "
                              f"şebekede ≈ {tr(q_gercek, 1)} kvar")
        kt, kt_marka, _ = kaynakli("kontaktor", M, q)
        ekle(grup, kt, kt_marka, adet, f"Kondansatör kontaktörü AC-6b, {tr(kt['deger']) if kt else '?'} kvar @ 400 V")
        sg = ust_sec(E["sigorta"], 1.6 * ic) or E["sigorta"][-1]
        ekle(grup, sg, "ENTES", 3 * adet, f"NH bıçaklı sigorta gG {sg['deger']} A", f"1,6 × Ic = {tr(1.6 * ic, 1)} A")
        ay = ust_sec(E["ayirici"], sg["deger"])
        ekle(grup, ay, "ENTES", adet, ay["ad"])
        kesit = next((s_ for s_, a in KABLO_AKIM if a >= id_), KABLO_AKIM[-1][0])
        kbl = next(x for x in O["kablo"] if x["deger"] == kesit)
        ekle(grup, kbl, "Öznur", 9 * adet, f"Bağlantı kablosu H07V-K {tr(kesit)} mm² (m)", f"Id = 1,43·Ic = {tr(id_, 1)} A")
        detay.append({"q": q, "adet": adet, "ic": ic, "id": id_, "qp": qp, "q_gercek": q_gercek, "un": un,
                      "sigorta": sg["deger"], "kontaktor": kt["deger"] if kt else None, "kesit": kesit})

    # --- Ana şalter, pano, havalandırma
    toplam = s["secilen"]["toplam"]
    ic_t = hat_akimi(toplam, g.u)
    sl = ust_sec(O["salter"], 1.43 * ic_t)
    ekle("Pano", sl, "Schneider Electric", 1, sl["ad"] if sl else "Ana şalter > 630 A — açık tip şalter teklifi alınmalı",
         f"Toplam Ic = {tr(ic_t, 0)} A; 1,43·Ic = {tr(1.43 * ic_t, 0)} A")
    kucuk = toplam <= 60
    pano_adet = 1 if kucuk else math.ceil(toplam / 400)
    pn = O["pano"][0 if kucuk else 1]
    ekle("Pano", pn, "Sac pano (rayiç)", pano_adet, pn["ad"], "" if kucuk else "~400 kvar/hücre kabulü")
    if toplam >= 100:
        ekle("Pano", O["fan"], "Schneider Electric", pano_adet, O["fan"]["ad"])
        ekle("Pano", O["termostat"], "Tempa", pano_adet, O["termostat"]["ad"])

    return {"satirlar": satirlar, "detay": detay, "role": role, "ct_oran": ct_oran, "ck": ck, "un": un,
            "kond_marka": kond_marka["ad"], "ic_t": ic_t, "pano_adet": pano_adet}


# ======================================================================
# AKIŞ
# ======================================================================
class HesapHatasi(Exception):
    pass


def calistir(g: Girdi, secim: int = 0) -> dict:
    """Girdi → Hesap → Kademe → Malzeme. 'secim' aday kademe dizilerinden hangisinin kullanılacağıdır."""
    hata = g.denetle()
    if hata:
        raise HesapHatasi(" ".join(hata))
    h = hesapla(g)
    if h["qc"] <= 0:
        raise HesapHatasi("Güç katsayısı zaten hedefin üzerinde; kompanzasyon gerekmiyor.")
    a = adaylar(h["qc"], h["minimum"]["qc"], h["minimum"]["q"], g.max_kademe)
    if not a:
        a = adaylar(h["qc"], h["minimum"]["qc"], h["minimum"]["q"], g.max_kademe, min_kurali=False)
        if a:
            h["uyarilar"].append("Minimum yükteki ihtiyaç küçük; ilk kademe bu ihtiyaçtan büyük seçildi, "
                                 "hafif yükte kompanzasyon eksik kalabilir.")
    if not a:
        a = adaylar(h["qc"], h["minimum"]["qc"], h["minimum"]["q"], g.max_kademe, min_kurali=False, ust_oran=1.5)
    if not a:
        raise HesapHatasi("Gereken güç 2,5 kvar'dan küçük; sabit küçük bir kondansatör yeterli." if h["qc"] < 2.5 else
                          f"Tek panoyla {g.max_kademe} kademede {tr(h['qc'], 0)} kvar karşılanamıyor; "
                          "birden fazla pano veya daha çok çıkışlı röle gerekir.")
    secilen = a[min(secim, len(a) - 1)]
    durumlar = [durum_kademe(d, secilen["kademeler"], g.trafo) for d in h["durumlar"]]
    s = {"girdi": g, "hesap": h, "adaylar": a, "secilen": secilen, "durumlar": durumlar}
    s["malzeme"] = malzeme(g, s)
    net = sum((r["liste"] or 0) * r["adet"] for r in s["malzeme"]["satirlar"])   # KDV hariç toplam
    s["toplam"] = {"net": net, "kdv": K.KDV, "kdvli": net * (1 + K.KDV / 100)}
    return s


# ======================================================================
# Yardımcı: Türkçe sayı biçimi (1.234,5)
# ======================================================================
def tr(x, d: int | None = None) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "—"
    if d is None:
        x = round(float(x), 3)
        s = f"{x:,.3f}".rstrip("0").rstrip(".")
    else:
        s = f"{float(x):,.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")
