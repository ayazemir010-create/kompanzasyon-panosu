"""
Hesap motoru testleri - arayüz açmadan çalışır:
    python test_motor.py
"""
import math
import sys

# Windows konsolu (cp1254) ✓ işaretini yazamıyor; çıktıyı UTF-8 yap
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import motor as M
from excel_cikti import excel_olustur


def yakin(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1, abs(b))


def test_temel_bagintilar():
    assert yakin(M.tan_fi(0.8), 0.75)
    assert yakin(M.kondansator_gucu(100, 0.8, 1.0), 75)          # Qc = P·tanφ1 (hedef 1)
    assert M.kondansator_gucu(100, 0.96, 0.95) == 0               # zaten hedefin üstünde
    assert yakin(M.hat_akimi(1000, 400), 1443.375673, 1e-6)       # I = 1000·S/(√3·U)
    assert yakin(M.kapasite_uf(30, 400, 50, False) / M.kapasite_uf(30, 400, 50, True), 3)   # CY = 3·CΔ


def test_ornek_tesis():
    s = M.calistir(M.Girdi())
    # Qc = 400·(tan(acos 0,75) − tan(acos 0,95))
    beklenen = 400 * (math.tan(math.acos(0.75)) - math.tan(math.acos(0.95)))
    assert yakin(s["hesap"]["qc"], beklenen)
    assert s["secilen"]["toplam"] >= s["hesap"]["qc"]
    assert s["secilen"]["toplam"] <= 1.25 * s["hesap"]["qc"]
    assert s["malzeme"]["un"] == 450                              # 400 V × 1,05 = 420 V → 450 V sınıfı
    assert any("EPDK" in u for u in s["hesap"]["uyarilar"])       # 0,95 hedefinde EPDK uyarısı
    assert s["toplam"]["kdvli"] > s["toplam"]["net"] > 0


def test_kademe_kurallari():
    s = M.calistir(M.Girdi())
    q1 = s["secilen"]["q1"]
    assert q1 <= s["hesap"]["minimum"]["qc"]                      # en küçük kademe ≤ hafif yük ihtiyacı
    for d in s["durumlar"]:
        assert d["devrede"] <= d["ihtiyac"] + 1e-9                # röle hedefi aşmaz
        assert d["kalan"] < q1 + 1e-9


def test_markalar_ve_excel():
    for marka in ("ENTES", "EKON", "SCHNEIDER"):
        s = M.calistir(M.Girdi(marka=marka))
        assert s["malzeme"]["satirlar"]
        assert s["toplam"]["net"] > 0
        assert excel_olustur(s)[:2] == b"PK"                       # geçerli .xlsx (zip) dosyası


def test_hatali_girdi():
    try:
        M.calistir(M.Girdi(u=50))
    except M.HesapHatasi:
        return
    raise AssertionError("Hatalı gerilim yakalanmadı")


def test_tr_bicim():
    assert M.tr(1234.5, 2) == "1.234,50"
    assert M.tr(12.5) == "12,5"
    assert M.tr(60) == "60"


if __name__ == "__main__":
    testler = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in testler:
        t()
        print("✓", t.__name__)
    s = M.calistir(M.Girdi())
    print(f"\nÖrnek tesis: Qc = {M.tr(s['hesap']['qc'], 1)} kvar → {M.metin(s['secilen']['kademeler'])}, "
          f"toplam {M.tr(s['toplam']['kdvli'], 0)} TL (KDV dahil)")
    print(f"{len(testler)} test başarılı.")
