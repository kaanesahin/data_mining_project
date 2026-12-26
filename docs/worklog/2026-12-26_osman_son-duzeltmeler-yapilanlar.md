# Çalışma Raporu — Osman (K2) — 26 Aralık 2026 — Rapordaki son düzeltmeler

## 1. Özet

24 Aralık kalan görevler listesindeki Osman 1 ve 3 yapıldı. İki yuvarlama hatası düzeltildi. Halil'in doğrulaması geçtiği için `method.md`'deki not silindi; doğrulama cümlesi kaldı. Kaan'ın method kontrolündeki iki ifade notu ve kümelemede hedefin dolaylı kullanımını açıkça söyleyen cümle eklendi. Rapor Word'de birleştirildiği için aynı değişikliklerin listesi Sude'ye gönderilecek.

## 2. Bağlam

- Kalan görevler listesi (24 Aralık), Osman 1 (iki yuvarlama hatası) ve Osman 3 (doğrulama cümlesi).
- Halil'in doğrulama raporları (`docs/validation`): üç deneyde 840 değer, 0 fark.
- Kaan'ın 24 Aralık raporu, 4.3: "1,000 pairs of random sets" ve "10 random starts" ifadeleri.
- Sude'nin sonuç bölümü, kümelemede kullanılan küçük kümelerin hedefle seçildiğini zaten sınırlılık olarak yazıyor. `method.md`'deki "Clustering does not use the target" cümlesi bununla uyumlu hâle getirildi.

## 3. Değişen dosyalar

| Dosya | Değişiklik |
|---|---|
| `reports/draft/results_classification.md` | Table P2, RF k = 25: AUC düşüşü 0.006 → 0.005 (`rq1_verdict.csv`: 0.005487) |
| `reports/draft/appendix.md` | Table A2, MLP, RF 50: 0.846 → 0.847 (`cls_rq1.csv`: 0.84748) |
| `reports/draft/method.md` | Figure 1 başlığı ve kümeleme paragrafı: algoritmalar hedefi girdi olarak hiç almıyor; küçük kümeler hedefle seçildi. "10 initialisations with k-means++". Rastgele kümeler: ortalama formülle tam hesaplanıyor, 1.000 rastgele çift %95'lik değeri veriyor. Halil'e bırakılan not silindi. |

## 4. Kontroller

- Table A2'nin bütün değerleri (11 model × 13 sütun) `cls_rq1.csv` ve `cls_full.csv` ile karşılaştırıldı: 0 fark.
- Table P2'nin bütün AUC ve F1 düşüşleri `rq1_verdict.csv` ile karşılaştırıldı: 0 fark.
- "k-means++" ve "10" `configs/clustering/clustering.yaml` (`kmeans_n_init: 10`) ve `src/clustering/runner.py` ile; rastgele küme ifadesi `src/extension1/stability.py` (`expected_random_jaccard`, `random_p95`) ile kontrol edildi.

## 5. Sonraki adımlar

- Sude: aynı değişiklikleri Word'deki birleşik rapora işlemesi (liste gruba yazıldı).
- Osman: Python Files.zip.
