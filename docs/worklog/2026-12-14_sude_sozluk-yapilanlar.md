# 14.12.2026 - Sude - Veri Sözlüğü ve Data Raporu

## 1. Git Güncellemesi

- Güncel main branch alındı.
- k1-dictionary-completion branch'i oluşturuldu.

## 2. Veri Sözlüğü

- 778 değişkenin tamamı korundu.
- 456 eksik özel kod bilgisi ham veri üzerinden tamamlandı.
- Özel kod gözlenmeyen 55 değişken none olarak işaretlendi.
- BodyImage_23, DiffDress_23 ve DiffErrand_23 değişkenlerine 90 kodu eklendi.
- sys0to11care2_23 değişkenine 95 kodu eklendi.
- FPL_I1-FPL_I6 ve BIRTHWT_OZ_S ölçüm istisnaları korundu.
- Toplam 467 satırın özel kod bilgisi güncellendi.
- 376 eksik domain bilgisi mevcut konu başlıkları kullanılarak tamamlandı.
- hrsareg değişkenine kaynak belirsizliği belirtilerek açıklama eklendi.

## 3. Data Raporu

- nomObesity6to17_23 değişkenindeki 74 boş metin hücresi dikkate alındı.
- Eksiksiz sütun sayısı tam veri setinde 101 yerine 100 olarak düzeltildi.
- Dışlama sonrası eksiksiz sütun sayısı 95 yerine 94 olarak düzeltildi.
- Düzeltmenin nedeni rapora eklendi.

## 4. Dosya Temizliği

- Güncelliğini kaybeden feature_types_draft.csv kaldırıldı.
- Nihai feature_types.csv dosyası değiştirilmedi.

## 5. Veri Sözlüğü Kontrolleri

- Toplam değişken: 778
- Continuous: 48
- Categorical: 730
- Tekrar eden değişken: 0
- Boş hücre: 0
- Eksik domain: 0
- Feature types ile eşleşen değişken: 778
- Tür uyuşmazlığı: 0

## 6. Sınırlılıklar

- Yeni domain atamaları değişken açıklamalarına dayalı tematik sınıflandırmalardır.
- Özel kod bilgileri mevcut ham veride gözlenen değerler üzerinden tamamlanmıştır.
- hrsareg değişkeninin kesin kaynak tanımı henüz doğrulanmamıştır.
- Önceki SPSS user-missing açıklamaları korunmuştur.
- Modelleme ve resmi deney sonuçları değiştirilmemiştir.
## 7. Test Sonuçları

- Ruff: All checks passed.
- Pytest: 198 passed in 28.52s.
- Başarısız test: 0.