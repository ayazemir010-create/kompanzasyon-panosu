"""
KOMPANZASYON PANOSU SEÇİCİ - Streamlit arayüzü
==============================================
KOÜ Elektrik Mühendisliği Projesi · Emir Ayaz

Çalıştırma (VS Code terminalinde, bu klasörün içindeyken):
    python -m streamlit run app.py
veya kısaca:
    python app.py
Tarayıcıda http://localhost:8501 adresinde arayüz açılır.

Dosyalar:
    app.py         → arayüz (bu dosya)
    motor.py       → hesaplar: Qc, kademe dizisi, malzeme seçimi
    katalog.py     → markalar ve fiyatlar
    excel_cikti.py → Excel malzeme ve fiyat tablosu
"""
import os
import sys

# ---- "python app.py" ile başlatılırsa kendini Streamlit ile yeniden açar (VS Code ▷ düğmesi de çalışır)
if __name__ == "__main__":
    try:
        from streamlit import runtime
        _calisiyor = runtime.exists()
    except Exception:
        _calisiyor = False
    if not _calisiyor:
        from streamlit.web import cli as stcli
        sys.argv = ["streamlit", "run", os.path.abspath(__file__)]
        sys.exit(stcli.main())

import base64
import html
from pathlib import Path

import pandas as pd
import streamlit as st

import katalog as K
import motor as M
from excel_cikti import excel_olustur

T = M.tr
esc = html.escape

_ikon = Path(__file__).with_name("kou_logo.png")
st.set_page_config(page_title="Kompanzasyon Panosu Seçici", page_icon=str(_ikon) if _ikon.exists() else "⚡", layout="wide")

# ======================================================================
# GÖRÜNÜM (CSS)
# ======================================================================
LOGO = Path(__file__).with_name("kou_logo.png")
logo_html = (f'<img class="logo" src="data:image/png;base64,{base64.b64encode(LOGO.read_bytes()).decode()}" alt="Kocaeli Üniversitesi">'
             if LOGO.exists() else "")

st.markdown("""
<style>
/* Tema: siyah zemin, Kocaeli Üniversitesi yeşili (#0aa351) vurgu */
:root{--bg:#0a0d0b;--panel:#121a15;--panel2:#18221b;--line:#24332a;--ink:#e8f0ea;--mute:#93a69a;
      --yesil:#0aa351;--yesil2:#2fd46f;--koyu-yesil:#0b3d22}
.block-container{padding-top:3.2rem;max-width:1400px}
.ust{background:linear-gradient(90deg,#07140c,#0b2416);border:1px solid var(--line);border-bottom:3px solid var(--yesil);
     border-radius:14px;padding:18px 26px;margin-bottom:18px;display:flex;flex-wrap:wrap;justify-content:space-between;
     align-items:center;gap:10px 28px}
.ust .sol{display:flex;align-items:center;gap:20px}
.ust .logo{width:84px;height:84px;flex:none}
.ust h1{color:#fff;font-size:clamp(26px,3.2vw,38px);margin:0;padding:0;line-height:1.1}
.ust p{margin:6px 0 0;color:var(--mute);max-width:62ch}
.ust .meta{font-size:14px;color:var(--mute);text-align:right}
.ust .meta b{color:var(--yesil2);font-weight:600}
.buyuk{font-size:clamp(52px,6vw,76px);font-weight:700;line-height:1;color:var(--yesil2);letter-spacing:-.03em}
.buyuk small{font-size:.36em;margin-left:6px;color:var(--ink);opacity:.8;letter-spacing:0}
.alt{color:var(--mute);margin:6px 0 14px}
.alt b{color:var(--ink)}
.pano{border:1px solid var(--line);border-radius:12px;padding:14px 16px 8px;background:var(--panel);margin-bottom:14px}
.sira{display:grid;grid-template-columns:8em minmax(0,1fr);gap:10px;align-items:center;margin-bottom:10px}
.sira b{font-size:14px;line-height:1.2;color:var(--ink)}
.sira b span{display:block;font-weight:400;color:var(--mute);font-size:13px}
.kutular{display:flex;gap:4px;height:56px}
.kd{border-radius:6px;background:var(--panel2);color:var(--mute);display:grid;place-items:center;font-size:13px;border:1px solid var(--line)}
.kd.on{background:var(--yesil);color:#fff;border-color:transparent;box-shadow:0 0 12px rgba(10,163,81,.35)}
.ipucu{font-size:13px;color:var(--mute);margin:0}
.rakam{display:grid;grid-template-columns:repeat(auto-fit,minmax(10.5em,1fr));gap:1px;background:var(--line);border:1px solid var(--line);
       border-radius:10px;overflow:hidden;margin:0 0 14px}
.rakam div{background:var(--panel);padding:12px 14px}
.rakam dt{font-size:13px;color:var(--mute)}
.rakam dd{margin:2px 0 0;font-size:18px;font-weight:600;line-height:1.25;color:var(--ink)}
.toplam{display:grid;grid-template-columns:auto auto;justify-content:end;gap:4px 28px;font-size:15px;margin-top:8px}
.toplam span:nth-child(odd){color:var(--mute)}
.toplam .son{font-size:20px;font-weight:700;color:var(--yesil2)}
.veri li{margin-bottom:12px}
.veri span,.veri em{display:block;font-size:14px;color:var(--mute);font-style:normal}

/* ---- Kenardaki "Hazırlayan" çıkıntısı: tıklayınca kayarak açılır / kapanır */
#kimlik-ac{display:none}
.kimlik{position:fixed;right:0;top:45%;z-index:999999;display:flex;transform:translateX(calc(100% - 42px));
        transition:transform .35s cubic-bezier(.2,.8,.2,1);filter:drop-shadow(0 6px 18px rgba(0,0,0,.5))}
#kimlik-ac:checked + .kimlik{transform:translateX(0)}
.kimlik label{width:42px;min-height:150px;background:var(--yesil);color:#fff;border-radius:10px 0 0 10px;cursor:pointer;font-weight:700;
              font-size:13px;letter-spacing:.1em;writing-mode:vertical-rl;transform:rotate(180deg);display:flex;align-items:center;
              justify-content:center;user-select:none}
.kimlik .kart{background:var(--panel);border:1px solid var(--yesil);border-right:0;padding:18px 22px;min-width:220px;display:flex;
              flex-direction:column;justify-content:center;gap:2px}
.kimlik .kart span{font-size:13px;color:var(--mute)}
.kimlik .kart b{font-size:22px;color:var(--ink)}
.kimlik .kart .no{font-size:18px;color:var(--yesil2);font-variant-numeric:tabular-nums;font-weight:600}
</style>
<input type="checkbox" id="kimlik-ac">
<div class="kimlik">
  <label for="kimlik-ac">HAZIRLAYAN</label>
  <div class="kart"><span>Hazırlayan</span><b>Emir Ayaz</b><span>KOÜ Elektrik Mühendisliği</span></div>
</div>
<div class="ust">
  <div class="sol">__LOGO__
  <div><h1>Kompanzasyon Panosu Seçici</h1>
  <p>Tesisten aldığınız ölçümleri soldaki forma girin; gerekli kondansatör gücü, kademe dizisi ve markalı malzeme listesi fiyatıyla birlikte çıkar.</p></div></div>
  <div class="meta"><b>Kocaeli Üniversitesi</b><br>Elektrik Mühendisliği Projesi<br>Fiyatlar: Aralık 2026</div>
</div>
""".replace("__LOGO__", logo_html), unsafe_allow_html=True)

# ======================================================================
# GİRDİLER (sol panel)
# ======================================================================
ORNEK = {"u": 400.0, "trafo": 1000.0, "hedef": 0.95, "p_max": 400.0, "cos_max": 0.75, "p_min": 280.0, "cos_min": 0.75,
         "marka": "ENTES", "max_kademe": 12, "eur": K.KUR["EUR"], "usd": K.KUR["USD"],
         "kwh": 120000.0, "kvarh": 105000.0}
for k, v in ORNEK.items():
    st.session_state.setdefault(k, v)


def ornek_yukle():
    for k_, v_ in ORNEK.items():
        st.session_state[k_] = v_
    st.session_state.pop("dizi", None)


def faturadan_uygula():
    if st.session_state.kwh > 0:
        st.session_state.cos_max = round(M.math.cos(M.math.atan(st.session_state.kvarh / st.session_state.kwh)), 3)


MARKA_AD = {"ENTES": "ENTES", "EKON": "EKON", "SCHNEIDER": "Schneider Electric"}

sol, sag = st.columns([1, 2.3], gap="large")

with sol:
    st.markdown("#### Tesis verileri")
    st.caption("Değeri yazıp Enter'a basın veya başka kutuya geçin; sonuç hemen güncellenir.")
    kutu1 = st.container(border=True)
    kutu1.markdown("**1 · Şebeke ve trafo**")
    kutu1.number_input("Şebeke gerilimi (V), faz-faz", 100.0, 1000.0, step=10.0, format="%.0f", key="u")
    kutu1.number_input("Trafo gücü (kVA)", 1.0, 10000.0, step=50.0, format="%.0f", key="trafo", help="Trafo etiketinden. EPDK sınırını belirler.")
    kutu1.number_input("Hedef cosφ", 0.80, 1.00, step=0.01, format="%.2f", key="hedef",
                    help="EPDK endüktif %20 sınırı için en az 0,981 gerekir.")

    kutu2 = st.container(border=True)
    kutu2.markdown("**2 · Yük ölçümü**")
    kutu2.number_input("En yüksek yük P (kW)", 0.0, 100000.0, step=10.0, format="%.0f", key="p_max")
    kutu2.number_input("Bu yükteki cosφ", 0.30, 1.00, step=0.01, format="%.3f", key="cos_max")
    kutu2.number_input("En düşük yük P (kW)", 0.0, 100000.0, step=10.0, format="%.0f", key="p_min", help="Gece, hafta sonu veya vardiya arası")
    kutu2.number_input("Bu yükteki cosφ ", 0.30, 1.00, step=0.01, format="%.3f", key="cos_min")
    with kutu2.expander("cosφ'yi faturadan hesapla"):
        st.number_input("Aylık aktif enerji (kWh)", 0.0, step=1000.0, format="%.0f", key="kwh")
        st.number_input("Aylık endüktif reaktif (kVArh)", 0.0, step=1000.0, format="%.0f", key="kvarh")
        c_fat = M.math.cos(M.math.atan(st.session_state.kvarh / st.session_state.kwh)) if st.session_state.kwh > 0 else None
        st.write(f"cosφ = cos(arctan(kVArh / kWh)) = **{T(c_fat, 3)}**")
        st.button("En yüksek yüke uygula", on_click=faturadan_uygula)

    kutu3 = st.container(border=True)
    kutu3.markdown("**3 · Malzeme ve fiyat**")
    kutu3.selectbox("Marka", list(MARKA_AD), format_func=MARKA_AD.get, key="marka")
    kutu3.selectbox("Rölenin en çok kademe sayısı", [6, 8, 12, 15, 18], key="max_kademe")
    kutu3.number_input("Euro kuru (TL)", 0.01, step=0.1, format="%.2f", key="eur")
    kutu3.number_input("Dolar kuru (TL)", 0.01, step=0.1, format="%.2f", key="usd")
    st.button("Örnek tesisi yükle", on_click=ornek_yukle, width="stretch")

ss = st.session_state
g = M.Girdi(u=ss.u, trafo=ss.trafo, hedef=ss.hedef, p_max=ss.p_max, cos_max=ss.cos_max, p_min=ss.p_min, cos_min=ss.cos_min,
            marka=ss.marka, max_kademe=int(ss.max_kademe), kur={"EUR": ss.eur, "USD": ss.usd})

# ======================================================================
# HESAP
# ======================================================================
with sag:
    try:
        s = M.calistir(g)                       # önce en iyi diziyle hesapla, aday listesini al
        secenekler = s["adaylar"][:6]
        etiketler = [f"{M.metin(a['kademeler'])} · {a['siralama']}" for a in secenekler]
        # Kullanıcının seçtiği dizi (metin olarak saklanır) hâlâ adaylar arasındaysa onunla yeniden hesapla
        if ss.get("dizi") not in etiketler:
            ss["dizi"] = etiketler[0]
        secim = etiketler.index(ss["dizi"])
        if secim:
            s = M.calistir(g, secim)
    except M.HesapHatasi as e:
        st.error(str(e))
        st.stop()

    h, m, sec = s["hesap"], s["malzeme"], s["secilen"]

    # ======================================================================
    # SONUÇ
    # ======================================================================
    st.markdown(f"""<div class="buyuk">{T(h['qc'], 1)}<small>kvar</small></div>
    <p class="alt">En yüksek yükte {T(h['maks']['p'], 0)} kW ve cosφ {T(h['maks']['cosfi'], 3)} iken hedef {T(g.hedef, 2)} için gereken
    güç. Banka <b>{T(sec['toplam'])} kvar</b> olarak kurulur.</p>""", unsafe_allow_html=True)

    st.selectbox("Kademe dizisi", etiketler, key="dizi")

    # Pano resmi: her kademe bir kutu; genişliği kvar ile orantılı, devrede olanlar mavi
    satirlar_html = ""
    for d in s["durumlar"]:
        kalan = list(d["secilen"])
        kutular = ""
        for q in sec["kademeler"]:
            on = q in kalan
            if on:
                kalan.remove(q)
            kutular += f'<div class="kd{" on" if on else ""}" style="flex:{q} 1 0">{T(q)}</div>'
        satirlar_html += (f'<div class="sira"><b>{d["ad"]}<span>{T(d["devrede"])} / {T(d["ihtiyac"], 1)} kvar</span></b>'
                          f'<div class="kutular">{kutular}</div></div>')
    st.markdown(f'<div class="pano">{satirlar_html}<p class="ipucu">Yeşil: rölenin devreye aldığı kademe · Koyu: devre dışı</p></div>',
                unsafe_allow_html=True)

    rakamlar = [
        ("Röle", esc(m["role"]["kod"]) if m["role"] else "—"),
        ("Akım trafosu · C/k", f"{m['ct_oran']}/5 A · {T(m['ck'], 3)} A" if m["ct_oran"] else "&gt; 1500/5 A"),
        ("Kondansatör gerilimi", f"{m['un']} V ({esc(m['kond_marka'])})"),
        ("cosφ sonrası", " / ".join(T(d["cosfi2"], 3) for d in s["durumlar"])),
        ("Ana şalter", f"{T(1.43 * m['ic_t'], 0)} A üzeri"),
        ("Pano", f"{m['pano_adet']} hücre"),
        ("Toplam, KDV hariç", f"{T(s['toplam']['net'], 0)} TL"),
        (f"KDV dahil (%{s['toplam']['kdv']})", f"{T(s['toplam']['kdvli'], 0)} TL"),
    ]
    st.markdown('<dl class="rakam">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rakamlar) + "</dl>",
                unsafe_allow_html=True)

    uyarilar = h["uyarilar"] + [f"{d['ad']}: Q/P = %{T(d['oran'], 1)}, EPDK sınırı dışında." for d in s["durumlar"] if not d["uygun"]]
    if uyarilar:
        st.warning("\n".join(f"- {u}" for u in uyarilar))

    st.download_button("⬇ Excel malzeme ve fiyat tablosunu indir", data=excel_olustur(s),
                       file_name=f"Kompanzasyon_Malzeme_Listesi_{g.marka}.xlsx", type="primary",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ======================================================================
# SEKMELER
# ======================================================================
t1, t2, t3 = st.tabs(["Malzeme listesi", "Hesap adım adım", "Tesiste toplanacak veriler"])

with t1:
    st.caption(f"{K.MARKALAR[g.marka]['aciklama']} Fiyatlar liste fiyatıdır, KDV hariç; döviz kalemleri girilen kurla TL'ye çevrildi.")
    tablo = []
    for r in m["satirlar"]:
        fiyat = r["liste"]
        tablo.append({"Grup": r["grup"], "Malzeme": r["tanim"], "Ürün kodu": r["kod"], "Marka": r["marka"], "Adet": r["adet"],
                      "Birim fiyat (TL)": "teklif" if fiyat is None else T(fiyat, 2),
                      "Tutar (TL)": "—" if fiyat is None else T(fiyat * r["adet"], 2), "Not": r["not"]})
    st.dataframe(pd.DataFrame(tablo), hide_index=True, width="stretch", height=min(38 + 35 * len(tablo), 640))
    t = s["toplam"]
    st.markdown(f"""<div class="toplam">
      <span>Toplam, KDV hariç</span><span>{T(t['net'], 2)} TL</span>
      <span>KDV %{t['kdv']}</span><span>{T(t['kdvli'] - t['net'], 2)} TL</span>
      <span class="son">Genel toplam</span><span class="son">{T(t['kdvli'], 2)} TL</span></div>""", unsafe_allow_html=True)

with t2:
    a, b = h["durumlar"]
    da, db = s["durumlar"]
    adim = [
        ("Aktif güç P", "ölçüm", f"{T(a['p'], 1)} kW", f"{T(b['p'], 1)} kW"),
        ("Reaktif güç Q", "Q = P·tanφ1", f"{T(a['q'], 1)} kvar", f"{T(b['q'], 1)} kvar"),
        ("Görünür güç S", "S = √(P² + Q²)", f"{T(a['s'], 1)} kVA", f"{T(b['s'], 1)} kVA"),
        ("Hat akımı I", "I = 1000·S / (√3·U)", f"{T(a['akim'], 0)} A", f"{T(b['akim'], 0)} A"),
        ("Gerekli güç Qc", f"Qc = P·(tanφ1 − tanφ2), tanφ2 = {T(M.tan_fi(g.hedef), 3)}", f"{T(a['qc'], 1)} kvar", f"{T(b['qc'], 1)} kvar"),
        ("Devredeki kademeler", "hedefi aşmadan en büyükten", f"{T(da['devrede'])} kvar", f"{T(db['devrede'])} kvar"),
        ("Karşılanamayan", "Qc − devrede (< en küçük kademe)", f"{T(da['kalan'], 1)} kvar", f"{T(db['kalan'], 1)} kvar"),
        ("Sonraki cosφ", "P / √(P² + (Q − Qdevrede)²)", T(da["cosfi2"], 3), T(db["cosfi2"], 3)),
        ("Reaktif oran", "Q/P ≤ %20 (EPDK, 50 kVA üstü)", f"%{T(da['oran'], 1)}", f"%{T(db['oran'], 1)}"),
        ("Sonraki akım", "I2 = 1000·P / (√3·U·cosφ2)", f"{T(a['akim2'], 0)} A", f"{T(b['akim2'], 0)} A"),
    ]
    st.dataframe(pd.DataFrame(adim, columns=["Büyüklük", "Bağıntı", "Maksimum yük", "Minimum yük"]),
                 hide_index=True, width="stretch")
    st.markdown(
        f"**Faz başına kapasite:** QΔ = 3·U²·ω·C (üçgen) → {T(h['kap_d'], 0)} µF; yıldızda 3 katı, {T(h['kap_y'], 0)} µF.  \n"
        f"**Kondansatör anma gerilimi:** şebeke × 1,05 = {T(1.05 * g.u, 0)} V → bir üst standart sınıf **{m['un']} V**; "
        f"plaka gücü Qplaka = Q·(Uan/U)².  \n"
        f"**Röle C/k:** (1000·q1 / (√3·U)) / (CT oranı) = {T(m['ck'], 3)} A.")
    kd = pd.DataFrame([{"Kademe (kvar)": T(d["q"]), "Adet": d["adet"], "Ic (A)": T(d["ic"], 1), "Id = 1,43·Ic (A)": T(d["id"], 1),
                        "Plaka (kvar)": T(d["qp"], 1), "Şebekede (kvar)": T(d["q_gercek"], 1), "Sigorta (A)": d["sigorta"],
                        "Kontaktör (kvar)": T(d["kontaktor"]), "Kablo (mm²)": T(d["kesit"])} for d in m["detay"]])
    st.dataframe(kd, hide_index=True, width="stretch")

with t3:
    st.caption("Bir tesise kompanzasyon panosu için gittiğinizde bu listeyi doldurun. Her verinin hangi hesapta kullanıldığı altında yazar.")
    VERI = [
        ("Şebeke gerilimi (V)", "Ana pano voltmetresi veya analizör", "Kondansatör akımı Ic = 1000·Qc/(√3·U), anma gerilimi, kablo ve sigorta seçimi"),
        ("Trafo gücü (kVA)", "Trafo etiketi", "EPDK reaktif sınırı (50 kVA üstü %20) ve kademe sonrası uygunluk kontrolü"),
        ("En yüksek yükte P (kW) ve cosφ", "En az bir hafta enerji analizörü kaydı veya sayaç demant değeri", "Gerekli güç Qc = P·(tanφ1 − tanφ2), bankanın toplam gücü"),
        ("En düşük yükte P (kW) ve cosφ", "Gece, hafta sonu veya vardiya arası ölçüm", "En küçük kademe; hafif yükte aşırı kompanzasyonu önlemek için"),
        ("Son 12 ayın aktif (kWh) ve reaktif (kVArh) enerjisi", "Elektrik faturaları", "Ortalama cosφ, reaktif ceza durumu ve ölçümlerin sağlaması"),
        ("Ana besleme akımı ve bara/kablo ölçüsü", "Ana pano, kompakt şalter etiketi", "Akım trafosu oranı, CT'nin takılacağı yer ve röle C/k ayarı"),
        ("Bağlantı (sözleşme) gücü ve dağıtım şirketi", "Abonelik sözleşmesi, fatura", "EPDK reaktif sınırları: endüktif %20, kapasitif %15 (50 kVA üstü)"),
        ("Mevcut kompanzasyon (varsa)", "Yerinde inceleme: kademeler, arızalı kondansatör, röle ayarları", "Mevcut panonun yenilenmesi veya büyütülmesi kararı"),
        ("Pano yeri ve ortam sıcaklığı", "Yerinde inceleme", "Havalandırma (fan, termostat), IP sınıfı ve pano boyutu"),
    ]
    st.markdown('<ul class="veri">' + "".join(
        f"<li><b>{a_}</b><span>Nereden: {b_}</span><em>Kullanıldığı yer: {c_}</em></li>" for a_, b_, c_ in VERI) + "</ul>",
        unsafe_allow_html=True)

st.caption("Bu çıktı bir ön seçimdir. Nihai seçimde kondansatör toleransı, anahtarlama geçici akımı ve kısa devre koordinasyonu "
           "üretici kataloglarıyla doğrulanmalıdır. Harmonik analizi bu uygulamanın kapsamı dışındadır.")
