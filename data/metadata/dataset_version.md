# Veri Sürümü

## Sürüm

2 (17 Aralık 2026'dan itibaren kullanılan veri). Sürüm 1 (1978 çocuk, 811 sütun) ve onunla yapılan çalışmalar `archive/v1_1978x811` klasöründedir.

## Kaynak

Dersin öğretim elemanının 16 Aralık 2026'da paylaştığı dosya, data/raw/nsch_2023_ml_ready_strict.csv. Öğretim elemanı 17 Aralık 2026'da gereksiz değişkenlerin bu dosyadan çıkarıldığını ve değişken seçiminin bunun üzerinden yapılabileceğini yazdı.

## Boyut

32934 satır × 155 sütun (10833168 bayt)

## SHA256

36bf8bfc0fc020435106f2d718cb7e5262c26fba12827854fd6228042adc4eab

## NSCH kökeni

2023 National Survey of Children's Health (NSCH), çocuk anketi; derste makine öğrenmesine hazır hale getirilmiş ve değişken sayısı azaltılmış sürüm.

## Sürüm notu

- 155 sütunun hepsi sürüm 1'de de vardı; isimler ve anlamlar aynı. Yaş, cinsiyet, ırk ve gelir sütunları bu sürümde yok.
- Dosyada yaş bilgisi yok. Sürüm 1 ile birebir eşleşen 1263 çocuğun hepsi 6-17 yaş anket formlarında olduğu için dosyanın bu yaşları kapsadığı düşünülüyor.
- Değişkenler dosyada hedefle ilişkilerine çok yakın bir sırada duruyor (Cramér's V ile sıra uyumu 0,996). Ön eleme hedefe bakılarak yapılmış olabilir; raporda sınırlılık olarak belirtilecek.
- Census, NSCH 2023 topical dosyalarını Aralık 2025'te K4Q01 değişkeni için yeniden yayımladı. Ders dosyasının hangi Census sürümünden türediği bilinmiyor; raporda sınırlılık olarak belirtilecek.
