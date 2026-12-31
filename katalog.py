"""
KATALOG - markalı malzeme ve fiyat verisi
-----------------------------------------
Her kalem bir sözlüktür: {kod, ad, deger, fiyat, pb, kaynak}
    deger : seçimde kullanılan büyüklük (kvar, A, çıkış sayısı, akım trafosu oranı)
    fiyat : liste fiyatı, KDV hariç
    pb    : para birimi  "TL" | "EUR" | "USD"
    kaynak: fiyatın alındığı liste (KAYNAKLAR sözlüğündeki anahtar)

Fiyatları güncellemek için yalnızca bu dosyayı değiştirmek yeterlidir.
"""

DERLEME_TARIHI = "6 Aralık 2026"
KUR = {"EUR": 55.20, "USD": 51.00}          # 4 Aralık 2026 serbest piyasa
KDV = 20                                     # %
# ENTES'in TL fiyatları Ağustos 2025 listesinden; güncel kontaktör fiyatları bu listenin
# ~1,37 katı. Güncel fiyatı bulunamayan ENTES TL kalemlerine aynı katsayı uygulanır.
ENTES_TL_KATSAYI = 1.37

# Fiyatların alındığı listeler (belgeleme için; arayüzde gösterilmez)
KAYNAKLAR = {
    "entes": "ENTES Fiyat Listesi, Ağustos 2025",
    "entesGuncel": "ENTES kontaktör güncel liste fiyatları, Aralık 2026",
    "ekon": "EKON 2026 Fiyat Listesi",
    "schneider": "Schneider Electric Türkiye e-mağaza, Aralık 2026",
    "csb": "ÇŞB Elektrik Rayiçleri, Haziran 2026",
    "oznur": "Öznur Kablo Fiyat Listesi, Haziran 2026",
    "tempa": "Tempa pano termostatı, Aralık 2026",
}


def _k(kod, deger, fiyat, pb, kaynak, ad="", **ek):
    """Kısa yazım için kalem oluşturucu."""
    return {"kod": kod, "ad": ad, "deger": deger, "fiyat": fiyat, "pb": pb, "kaynak": kaynak, **ek}


MARKALAR = {
    "ENTES": {
        "ad": "ENTES",
        "aciklama": "Yerli üretici; röle, kontaktör, kondansatör, akım trafosu ve NH sigortanın hepsi tek listede.",
        "role": [
            _k("RG3-12e (M3682)", 12, 10380, "TL", "entes", "Reaktif güç kontrol rölesi, 3 faz, 12 kademe", ct=3, guncelle=True),
            _k("RGA-15S (M3772)", 15, 17350, "TL", "entes", "Reaktif güç kontrol rölesi, 15 kademe", ct=3, guncelle=True),
            _k("RGA-20S (M3754)", 20, 19350, "TL", "entes", "Reaktif güç kontrol rölesi, 20 kademe", ct=3, guncelle=True),
            _k("RGA-24S (M3943)", 24, 21790, "TL", "entes", "Reaktif güç kontrol rölesi, 24 kademe", ct=3, guncelle=True),
        ],
        "kontaktor": [
            _k("ENT-KT-2,5-C10", 2.5, 1812, "TL", "entesGuncel"),
            _k("ENT-KT-5-C10", 5, 1908, "TL", "entesGuncel"),
            _k("ENT-KT-7,5-C11", 7.5, 2832, "TL", "entesGuncel"),
            _k("ENT-KT-12-C11", 12.5, 3108, "TL", "entesGuncel"),
            _k("ENT-KT-16-C11", 16.7, 3612, "TL", "entesGuncel"),
            _k("ENT-KT-20-C11", 20, 4332, "TL", "entesGuncel"),
            _k("ENT-KT-25-C11", 25, 5064, "TL", "entesGuncel"),
            _k("ENT-KT-33-C12", 33.3, 7944, "TL", "entesGuncel"),
            _k("ENT-KT-40-C12", 40, 10356, "TL", "entesGuncel"),
            _k("ENT-KT-60-C12", 60, 13944, "TL", "entesGuncel"),
            _k("ENT-KT-75-C12", 75, 17484, "TL", "entesGuncel"),
            _k("ENT-KT-100-C12 (M5681)", 100, 14580, "TL", "entes", guncelle=True),
        ],
        # Ağır hizmet tipi CXD trifaze kondansatörler; anahtar = anma gerilimi (V)
        "kondansator": {
            450: [_k(f"CXD-450-{q}", q, f, "EUR", "entes") for q, f in
                  [(5, 57), (7.5, 66.9), (10, 76.9), (12.5, 90.4), (15, 105), (20, 121), (25, 147), (30, 162), (40, 227), (50, 301)]],
            525: [_k(f"CXD-525-{q}", q, f, "EUR", "entes") for q, f in
                  [(10, 94.2), (12.5, 105), (15, 125), (20, 152), (25, 170), (30, 190), (40, 247), (50, 331)]],
        },
        "ct": [_k(f"{k} {a}/5 A", a, f, "TL", "entes", guncelle=True) for a, f, k in
               [(100, 850, "ENT.A30 M4148"), (150, 850, "ENT.A30 M4149"), (300, 690, "ENT.A30MN M4477"), (400, 730, "ENT.A30MN M4472"),
                (500, 730, "ENT.A30MN M4468"), (600, 730, "ENT.A30MN M4465"), (1000, 1360, "ENT.A60 M4453"), (1500, 1480, "ENT.A80 M4514")]],
        "sigorta": [_k(f"NH00 gG {a} A", a, 4.3, "EUR", "entes") for a in (20, 25, 40, 50, 63, 80, 100, 125, 160)]
                 + [_k(f"NH1 gG {a} A", a, 9.6, "EUR", "entes") for a in (200, 250)],
        "ayirici": [
            _k("ENT.AYR 160A (M5005)", 160, 40.6, "EUR", "entes", "NH00 sigortalı yük ayırıcı, 3 kutup"),
            _k("ENT.AYR 250A (M5006)", 250, 98.3, "EUR", "entes", "NH1 sigortalı yük ayırıcı, 3 kutup"),
        ],
    },

    "EKON": {
        "ad": "EKON",
        "aciklama": "Yerli üretici; 2026 listesinde kondansatör, kontaktör ve röle var. Akım trafosu ve NH sigorta listede olmadığından ENTES'ten alınır.",
        "role": [
            _k("ApexKON 98312", 12, 300, "USD", "ekon", "Reaktif güç kontrol rölesi, 3 faz, 12 kademe", ct=3),
            _k("ApexKON 98418", 15, 495, "USD", "ekon", "Reaktif güç kontrol rölesi, 3 faz, 15 kademe, RS-485", ct=3),
            _k("ApexKON 98422", 18, 590, "USD", "ekon", "Reaktif güç kontrol rölesi, 3 faz, 18 kademe, RS-485", ct=3),
        ],
        "kontaktor": [_k(f"EccKON {k}", q, f, "EUR", "ekon") for q, f, k in
                      [(2.5, 27, 88002), (5, 28.5, 88005), (7.5, 42, 88007), (12.5, 54, 88012), (15, 59, 88015), (20, 65, 88020),
                       (25, 80, 88025), (30, 103, 88030), (40, 145, 88040), (50, 165, 88050), (60, 190, 88060), (80, 250, 88075), (90, 475, 88100)]],
        "kondansator": {
            # DuraKON tüp, 440 V anma
            440: [_k(f"DuraKON {k}", q, f, "TL", "ekon") for q, f, k in
                  [(3, 1510, 42025), (6, 1580, 42050), (9, 2200, 42075), (12, 2225, 42100), (15, 2650, 42125), (18, 3400, 42150),
                   (24, 4500, 42200), (30, 5220, 42250), (36, 6000, 42300), (48, 10400, 42400), (60, 11200, 42500)]],
            # SafeKON tüp, 525 V anma
            525: [_k(f"SafeKON {k}", q, f, "TL", "ekon") for q, f, k in
                  [(2.5, 1650, 42525), (5, 2150, 42550), (10, 3000, 42600), (12.5, 3500, 42625), (15, 4050, 42650), (20, 5000, 42700),
                   (25, 6300, 42750), (30, 7350, 42800), (40, 11500, 42900), (50, 12750, 43000)]],
        },
    },

    "SCHNEIDER": {
        "ad": "Schneider Electric",
        "aciklama": "Uluslararası marka; TeSys LC1D.K kontaktör, VarPlus Logic röle ve VarPlus Can kondansatör. Akım trafosu ve NH sigorta ENTES'ten alınır.",
        "role": [
            _k("VPL12N", 12, 19370, "TL", "schneider", "Kompanzasyon rölesi VarPlus Logic, 12 kademe", ct=1),
        ],
        "kontaktor": [_k(f"TeSys {k}", q, f, "TL", "schneider") for q, f, k in
                      [(12.5, 3723, "LC1DFKM7"), (16.7, 4125, "LC1DGKM7"), (20, 4399, "LC1DLKM7"), (25, 5457, "LC1DMKM7"),
                       (30, 9492, "LC1DPKM7"), (40, 10246, "LC1DTKM7"), (60, 13300, "LC1DWK12M7")]],
        "kondansator": {
            440: [_k(f"VarPlus Can {k}", q, f, "TL", "schneider") for q, f, k in
                  [(7.5, 1393, "BLRCH075A090B44"), (14.3, 2023, "BLRCH143A172B44"), (20, 2419, "BLRCH200A240B44"), (28.5, 3017, "BLRCH285A342B44")]],
            480: [_k(f"VarPlus Can {k}", q, f, "TL", "schneider") for q, f, k in
                  [(8.8, 2005, "BLRCH088A106B48"), (17, 2948, "BLRCH170A204B48"), (33.9, 4075, "BLRCH339A407B48")]],
        },
    },
}

# Markadan bağımsız ortak kalemler
ORTAK = {
    "salter": [_k(f"Schneider {k}", a, f, "TL", "schneider", f"Kompakt şalter ComPacT {ad}") for a, f, k, ad in
               [(100, 10176, "C10F3TM100", "NSX100F 36kA 3P 100A TMD"), (160, 12336, "C16F3TM160", "NSX160F 36kA 3P 160A TMD"),
                (250, 16176, "C25F3TM250", "NSX250F 36kA 3P 250A TMD"), (500, 57168, "C63N32M500", "NSX630N 50kA 3P 500A MicroLogic 2.3M"),
                (630, 58464, "C63F32D630", "NSX630F 36kA 3P 630A MicroLogic 2.3")]],
    "pano": [
        _k("ÇŞB 30.100.6201", 1, 33396.99, "TL", "csb", "Önden kapaklı sac pano (TS EN 60439-1)"),
        _k("ÇŞB 30.100.1101", 2, 64771.22, "TL", "csb", "Dikili tip galvaniz sac pano, en ≥ 1200 mm"),
    ],
    "fan": _k("Schneider NSYCVF85M230PF", 1, 3393, "TL", "schneider", "ClimaSys filtreli pano fanı, IP54, 85 m³/h, 230 V"),
    "termostat": _k("Tempa 1NO", 1, 323.44, "TL", "tempa", "Pano termostatı (fan için), 0–60 °C"),
    # H07V-K (NYAF) bakır, TL/m
    "kablo": [_k(f"Öznur H07V-K 1×{str(s).replace('.', ',')} mm²", s, f, "TL", "oznur") for s, f in
              [(2.5, 45.16), (4, 71.19), (6, 106.46), (10, 187.08), (16, 294.94), (25, 463.48), (35, 647.20), (50, 920.07),
               (70, 1299), (95, 1711), (120, 2136)]],
}
