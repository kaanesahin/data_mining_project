# Çalışma Raporu — Kaan (K4) — 19 Aralık 2026 — Kümeleme, Extension 1 ve rapor bölümleri

## 1. Özet

K4'ün üç resmi deneyi yeni veriyle çalıştırıldı: tam kümeyle kümeleme (EXP-BASE-CLU-01), seçim kararlılığı (EXP-E1-01) ve küçük kümelerle kümeleme (EXP-RQ1-CLU-01). Altı şekil üretildi. Raporun kümeleme ve Extension 1 bölümleri İngilizce yazıldı. Sonuçlar ayrı kodla yeniden hesaplandı, fark çıkmadı. Tüm repoda 290 test geçti.

## 2. Bağlam

- Görev listesi (19 Aralık): Kaan'ın üç deneyi, şekiller, `results_clustering.md` ve `extension1.md`.
- Kriterler (ADR-004) bu verideki sonuçlar görülmeden yazılmıştı ve değiştirilmedi.
- Bu işe bağlı olanlar: Halil (kümeleme ve Extension 1 slaytları), Sude (Conclusion, Abstract, raporun birleştirilmesi).

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/clustering/runner.py` | Değişti | Uzaklıklar 21 çözüm için bir kez hesaplanıyor |
| `src/clustering/experiments.py`, `scripts/run_rq1.py` | Değişti | EXP-RQ1-CLU-01 |
| `src/clustering/plots.py`, `src/extension1/plots.py` | Yeni | Altı şekil |
| `scripts/make_figures.py` | Değişti | Şekil grupları; sonucu olmayan grup atlanır |
| `scripts/describe_clusters.py` | Yeni | Kümelerin ham birimlerle özeti (rapor tablosu) |
| `docs/decisions/ADR-004.md` | Değişti | Uygulama notları; kriter aynı |
| `tests/unit/` (4 dosya) | Yeni/Değişti | Kümeleme, şekil ve özet testleri |
| `experiments/registry.csv` | Değişti | Üç deney satırı |
| `results/raw/`, `results/tables/`, `results/figures/` | Yeni | Deney çıktıları, tablolar, şekiller |
| `reports/draft/results_clustering.md`, `reports/draft/extension1.md` | Değişti | Rapor bölümleri (İngilizce) |
| `docs/worklog/2026-12-19_kaan_kumeleme-extension1-yapilanlar.md`, `docs/ai_usage_log.md` | Yeni/Değişti | Bu rapor ve AI kaydı |

## 4. Yapılanlar

### 4.1 EXP-BASE-CLU-01: 132 değişkenle kümeleme

| Algoritma | k | Küme boyutları | Silhouette | Flourishing oranları |
|---|---|---|---|---|
| **Ward (öne çıkan)** | 2 | 5.612 / 27.322 | 0,387 | %16,4 / %66,1 |
| K-Means | 2 | 7.636 / 25.298 | 0,373 | %19,9 / %69,1 |
| GMM | 2 | 13.851 / 19.083 | 0,219 | %36,1 / %73,3 |

Kümeler sağlık ve gelişim ihtiyaçlarını ayırıyor. Ward'ın küçük kümesinde çocukların %96,2'sinin özel sağlık ihtiyacı var, büyük kümede %17,6'sının.

### 4.2 EXP-E1-01: seçim kararlılığı

- **MI ve L1** fold'dan fold'a benzer değişkenleri seçiyor (k = 10'da Jaccard 1,00 ve 0,85) ve bu, karışık etiketli kıyasın (0,40 ve 0,25) çok üstünde.
- **Random Forest** de kararlı (0,87), ama karışık etiketle daha da kararlı (1,00). Bu yüzden kararlılığı hedefle ilişkinin kanıtı sayılmıyor.
- **Çekirdek küme:** k = 10'da 3, k = 25'te 8 değişken. k = 50 ve 100'dekiler karışık etiketle çıkandan büyük değil; raporda yorumlanmıyor.

### 4.3 EXP-RQ1-CLU-01: küçük kümelerle kümeleme

Karşılaştırılabilir en küçük değişken sayısı:

| Teknik | Ward | K-Means | GMM |
|---|---|---|---|
| MI | 25 | 10 | 25 |
| L1 | 10 | 10 | 50 |
| Random Forest | 25 | 25 | 100 |

Flourishing sırası 36 karşılaştırmanın hepsinde korundu. Ward'ın uyumu değişken sayısıyla düzenli artmıyor (L1: 0,61 / 0,47 / 0,50 / 0,64); K-Means sınırı geçtikten sonra hep üstünde kalıyor. İkisi de raporda açıkça yazıldı.

## 5. Testler

| # | Test | Neyi kontrol ediyor | Sonuç |
|---|---|---|---|
| 1 | test_clustering.py | Ortak uzaklıkla Silhouette scikit-learn ile aynı | passed |
| 2 | test_rq1_clustering.py (9 test) | Hükümler, en küçük küme, çıktılar, tekrar çalıştırmanın reddi | passed |
| 3 | test_cluster_plots.py | Altı şekil üretiliyor, eksik sonuçta grup atlanıyor | passed |
| 4 | test_describe_clusters.py | Oranlarda özel kodlar sayılmıyor | passed |

## 6. Doğrulama çıktıları

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!

$ .venv\Scripts\python -m pytest -q   (üç parça hâlinde, aynı anda)
106 passed, 75 passed, 109 passed
```

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| 36 ARI ve hüküm, kayıtlı etiketlerden yeniden | Aynı | Aynı | Evet |
| 24 Jaccard satırı, ayrı kodla (gerçek ve karışık) | Aynı | En büyük fark 1,1e-16 | Evet |
| Rapor tablolarındaki 197 kontrol (hücreler ve hüküm işaretleri) | Aynı | Aynı | Evet |
| Deney kayıtları | done, temiz kod | done, temiz kod | Evet |

## 8. Varsayımlar ve sınırlamalar

- Küçük kümelerin değişkenleri hedefe bakılarak seçildi; kümeler dolaylı etiket bilgisi taşır.
- 0,5 ve %5 uzlaşma değerleridir. Ward'ın iki sonucu (0,501 ve 0,502) sınırın hemen üstünde.
- İki küme varken flourishing sırasının korunması kolay bir koşuldur.
- Çekirdek kümenin en güçlü üç değişkeni de flourishing soruları gibi ebeveyn beyanıdır.

## 9. Açık konular ve sonraki adımlar

- **Osman:** EXP-BASE-CLS-01 ve EXP-RQ1-CLS-01.
- **Halil:** Kümeleme ve Extension 1 slaytları hazırlanabilir; `data.md` yeni veriye güncellenecek.
- **Sude:** İki bölüm rapora alınabilir; Conclusion için Osman'ın sonuçları bekleniyor.

## 10. Nasıl tekrar üretilir

```powershell
.venv\Scripts\python -m scripts.make_figures --only clustering
.venv\Scripts\python -m scripts.make_figures --only extension1
.venv\Scripts\python -m scripts.describe_clusters
```

Deneyler aynı numarayla ikinci kez çalıştırılamaz; kayıt buna izin vermez.

## 11. AI kullanımı

Deney kodu, şekiller, testler, iki rapor bölümü ve bu rapor Claude Code ile hazırlandı. Deneyleri Kaan çalıştırdı. Rapor metnindeki sayılar sonuç dosyalarıyla karşılaştırıldı.

Kaan'ın kontrol ettiği çıktılar:

- [ ] Üç deneyin ekran çıktısı
- [ ] `results/figures` içindeki altı şekil
- [ ] `results_clustering.md` ve `extension1.md`

## 12. Commit bilgisi

- `412464d` EXP-BASE-CLU-01 sonuçları
- `b0ae9c0` küçük kümelerde kümeleme kodu ve şekil kodu
- `1613d48` EXP-E1-01 sonuçları
- `2859c5f` EXP-RQ1-CLU-01 sonuçları
- `f434481` şekiller
- Rapor bölümleri, küme özeti ve bu rapor: commit sonrası eklenecek.
