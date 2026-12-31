# Kompanzasyon Panosu Seçici

Alçak gerilim tesisleri için kompanzasyon panosunu boyutlandıran ve markalı malzeme listesi çıkaran karar destek arayüzü. Kocaeli Üniversitesi Elektrik Mühendisliği lisans projesi olarak hazırlanmıştır.

![Arayüz](ekran.png)

## Ne yapar?

- Ölçülen güç ve güç katsayısından gerekli kondansatör gücünü hesaplar.
- Kademe dizisini belirler.
- ENTES, EKON ve Schneider Electric ürünlerinden malzeme listesi hazırlar.
- Listeyi fiyatlarıyla birlikte Excel dosyası olarak verir.

## Bilgisayarda çalıştırma

```
pip install -r requirements.txt
streamlit run app.py
```

Hesap testleri için: `python test_motor.py`

## Dosyalar

| Dosya | Görevi |
|---|---|
| app.py | Arayüz |
| motor.py | Hesaplar ve malzeme seçimi |
| katalog.py | Ürünler ve fiyatlar |
| excel_cikti.py | Excel çıktısı |
| test_motor.py | Hesap testleri |

## Not

Fiyatlar Aralık 2026'da derlenmiştir ve güncel satış fiyatı yerine geçmez. Sonuçlar ön boyutlandırma içindir; uygulama projesi yetkili bir mühendis tarafından hazırlanmalıdır.

Hazırlayan: Emir Ayaz
