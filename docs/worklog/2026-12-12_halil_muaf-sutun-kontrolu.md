# Muaf sütun kontrolü — Halil (K3)

Tarih: 12 Aralık 2026

## Amaç

FPL_I1–FPL_I6 ve BIRTHWT_OZ_S sütunlarındaki 90, 95, 96 ve 99
değerlerinin geçerli ölçüm olarak korunması kararını doğrulamak.

## Kaynak kontrolü

U.S. Census Bureau'nun 2023 NSCH Topical Variable List belgesinde:

- FPL_I1–FPL_I6, aile gelirinin yoksulluk eşiğine oranının altı
  çoklu atama sürümüdür. Yayımlanan değer aralığının uçları
  50 ve altı ile 400 ve üstüdür.
- BIRTHWT_OZ_S, ons cinsinden standartlaştırılmış doğum ağırlığıdır.
  Yayımlanan değer aralığının uçları 72 ve altı ile 155 ve üstüdür.

Bu sütunlarda 90, 95, 96 ve 99 geçerli ölçüm değerleridir.
Mevcut muafiyet kararı güncel ADR-002 ile uyumludur.

Kaynak:
https://www2.census.gov/programs-surveys/nsch/technical-documentation/codebook/2023-NSCH-Topical-Variable-List.pdf

- FPL_I1–FPL_I6: PDF sayfası 24, basılı sayfa numarası 23.
- BIRTHWT_OZ_S: PDF sayfası 11, basılı sayfa numarası 10.

## Hazırlanan dosya

data/metadata/exempt_columns_check.csv

Dosya, yedi sütun için incelenen değerlerin hücre sayılarını,
ölçüm tanımlarını, kararı ve kaynak bağlantılarını içerir.

## Yerel doğrulama

Kontrol, proje kökünde .venv açıkken çalıştırıldı.

- Ayarlar load_config ile okundu.
- Ham veri load_raw ile yüklenip doğrulandı.
- Kontrol tablosunda sütun tekrarının ve boş hücrenin olmadığı doğrulandı.
- Tablo sütunları, base.yaml içindeki exempt_columns listesiyle karşılaştırıldı.
- Her sütundaki 90/95/96/99 sayımları ham veriyle karşılaştırıldı.
- map_special_codes sonrasında bu hücrelerin değerlerinin korunduğu doğrulandı.

Sonuç:

- Verified columns: 7
- Preserved measurement cells: 148
- Exemption check passed.

FPL_I1–FPL_I6 toplamında 63, BIRTHWT_OZ_S sütununda 85 hücre korunmaktadır.

## Karar ve kapsam

Mevcut exempt_columns ve exempt_codes ayarları desteklenmektedir.
Bu kontrol kapsamında ortak ayarlarda değişiklik yapılmadı.

Muafiyet yalnızca bu yedi sütundaki 90, 95, 96 ve 99 değerlerine ilişkindir.
9999 gibi diğer proje özel kodları ADR-002 ve base.yaml kurallarına
göre dönüştürülmeye devam eder.

Çalışma ChatGPT desteğiyle hazırlandı; sayım ve koruma kontrolleri
Halil'in yerel Python ortamında çalıştırıldı.
