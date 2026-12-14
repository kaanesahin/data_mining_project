# Çalışma Raporu — Osman (K2) — 14 Aralık 2026 — RQ1 deneyleri (SEL-01, BASE-CLS-01, RQ1-CLS-01)

## 1. Özet

Bu adımda RQ1'in üç resmi deneyi yazıldı ve çalıştırıldı. **EXP-RQ1-SEL-01** üç teknikle (mi, l1, rf) her fold'da en iyi 10/25/50/100 değişkeni seçti (2775 satırlık seçim kaydı, Kaan'ın Extension 1'i bunu kullanıyor). **EXP-BASE-CLS-01** 12 modeli ve Dummy'yi 778 değişkenin hepsiyle çalıştırdı. En iyi model **AdaBoost** (AUC 0,6596, F1 0,5791), Dummy CA 0,5379 (beklenen 0,538). Hiçbir AUC 0,80'i geçmedi, sızıntı işareti yok. **EXP-RQ1-CLS-01** aynı modelleri seçilen küçük kümelerle çalıştırdı ve ADR-003 kararını verdi. **L1 ile 10, MI ve RF ile 25 değişken tam kümeyle karşılaştırılabilir**, yani H1 destekleniyor. Resmi deneyden önce yapılan deneme koşusunda MI'nın kategorik değişkenleri sürekli saydığı ve seçimin çok kararsız olduğu görüldü. Kategorik değişkenler artık kategorik sayılıyor, değişiklik ADR-003'e tarihiyle yazıldı, kriter değişmedi. Halil'in bağımsız doğrulaması iki sınıflandırma deneyini de onayladı (0 fark). Ayrıca AI kaydında silinen 4 satır geri eklendi.

## 2. Bağlam

- 14 Aralık görev listesi (K2): EXP-BASE-CLS-01, EXP-RQ1-SEL-01, EXP-RQ1-CLS-01; Kaan önce SEL-01'i istedi.
- Kaan'ın kuralı: kod önce commit ve push edilir, sonra deney çalıştırılır. Sonuçlar ve `experiments/registry.csv` deneyden sonra commit edilir.
- ADR-003 kriteri (13 Aralık, `7fdbffc`) sonuç görülmeden repoya girmişti. Bugün değiştirilmedi.
- Kaan 20:01'de Extension 1'i (`bbcec20`) push etti. Onun karışık etiket referansı `run_selection`'ı çağırıyor. Bu yüzden MI ayarı `run_selection`'ın içine alındı (bkz. 4.2).

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/evaluation/experiments.py` | Yeni | Üç deneyin akışı: veri, kayıt (registry), seçim, CV, tablolar, sağlık kontrolleri |
| `scripts/run_rq1.py` | Değişti | `EXP-RQ1-SEL-01` ve `EXP-RQ1-CLS-01` komutları |
| `scripts/run_baseline.py` | Değişti | `EXP-BASE-CLS-01` Kaan'ın EXPERIMENTS sözlüğüne eklendi |
| `src/rq1/selection.py` | Değişti | MI'da kategorik değişkenler `discrete_features`; `categorical_features`; `run_selection` ayarı kendisi okur |
| `configs/rq1/rq1.yaml` | Değişti | `mi.discrete_categorical: true` |
| `docs/decisions/ADR-003.md` | Değişti | MI maddesi ve "Değişiklik kaydı, 14 Aralık 2026" |
| `tests/unit/test_classification_experiments.py` | Yeni | 8 test |
| `tests/unit/test_selection.py` | Değişti | 3 yeni test |
| `results/...`, `experiments/registry.csv` | Yeni/Değişti | Üç resmi deneyin çıktıları |
| `docs/ai_usage_log.md` | Değişti | Silinen 4 satır geri eklendi; 14.12 satırı |
| `.github/workflows/ci.yml` | Değişti | `checkout@v6`, `setup-python@v6` (Node 20 uyarısı) |

## 4. Kodlar

### 4.1 `src/evaluation/experiments.py`

- `run_selection_experiment(exp_id)`: seçim kaydı (`results/raw/selection_log.csv`), konsensüs kümeleri (`results/tables/consensus_sets.csv`, Kaan'ın `consensus.py`'si) ve özet (`results/tables/selection_summary.csv`).
- `run_full_set_classification(exp_id)`: 12 model ve Dummy, 778 değişken, sabit 5 fold. `results/raw/<exp>_fold_metrics.csv`, `<exp>_oof.csv`, `results/tables/cls_full.csv` (`best` sütunu, ADR-003 kuralı, Dummy aday değil).
- `run_rq1_classification(exp_id)`: seçim kaydındaki her teknik ve k için fold başına seçilen değişkenlerle CV; `cls_rq1.csv`, `rq1_verdict.csv` (AUC/F1 düşüşü ve `comparable`), `rq1_answer.csv` (en küçük karşılaştırılabilir k, H1).
- `sanity_checks`: Dummy CA 0,538'den 0,005'ten fazla saparsa ya da bir AUC 0,80'i geçerse uyarı verir ("STOP and tell the group").
- Her deney `start_run` / `finish_run` ile kayda geçer; hata olursa `failed` yazılır.

### 4.2 MI değişikliği

Deneme koşusunda 778 değişkenin hepsi sürekli sayıldığında MI'nın ilk 10'u 5 fold'da 47 farklı değişken çıkardı, hiçbiri 5 fold'un hepsinde yoktu. `feature_types.csv`'deki 730 kategorik değişken `mutual_info_classif`'e `discrete_features` olarak verildi, 48 sürekli değişken k-en yakın komşu tahminiyle kaldı. Sayı 25'e indi. `run_selection`, `discrete` verilmezse listeyi `categorical_features`'tan alıyor. Böylece Kaan'ın karışık etiket referansı da resmi seçimle aynı MI'yı kullanıyor, onun kodunda değişiklik gerekmedi. `feature_types` yolu olmayan küçük test ayarlarında her şey sürekli kalıyor. Bu değişiklik RQ1 kriterini (0,02) değiştirmiyor. Deneme sırasında sınıflandırma sonucu bakılarak bir şey seçilmedi.

## 5. Resmi deneyler

| Deney | Commit (kayıt) | Süre | Sonuç |
|---|---|---|---|
| EXP-RQ1-SEL-01 | `c12e5c8` | ~20 s | 2775 satır; konsensüs 555 satır |
| EXP-BASE-CLS-01 | `4dfb09f` | ~1 dk | En iyi AdaBoost, AUC 0,6596 |
| EXP-RQ1-CLS-01 | `c0859ed` | ~2,5 dk | mi 25, l1 10, rf 25; H1 destekleniyor |

Üçünde de `dirty = False`, `status = done`. Sonuç commit'leri: `4dfb09f`, `c0859ed`, `72e99fd`.

**Tam küme (ortalama, 5 fold):**

| Model | AUC | F1 | CA | GPS |
|---|---|---|---|---|
| AdaBoost (en iyi) | 0,6596 | 0,5791 | 0,6264 | 0,6182 |
| GradientBoosting | 0,6545 | 0,5674 | 0,6153 | 0,6072 |
| RandomForest | 0,6518 | 0,5472 | 0,6213 | 0,6041 |
| ExtraTrees | 0,6483 | 0,5466 | 0,6143 | 0,5994 |
| SVM_RBF | 0,6431 | 0,5379 | 0,6092 | 0,5931 |
| Dummy | 0,5000 | 0,0000 | 0,5379 | 0,0000 |

**ADR-003 kararı (AdaBoost, düşüş = tam − küçük):**

| Teknik | k=10 | k=25 | k=50 | k=100 |
|---|---|---|---|---|
| mi | AUC 0,0231 ✗ | 0,0078 / −0,0003 ✓ | 0,0000 / 0,0139 ✓ | −0,0049 / 0,0012 ✓ |
| l1 | −0,0013 / 0,0063 ✓ | 0,0037 / 0,0000 ✓ | 0,0078 / −0,0046 ✓ | 0,0124 / 0,0031 ✓ |
| rf | AUC 0,0212 ✗ | 0,0125 / 0,0084 ✓ | −0,0004 / −0,0077 ✓ | −0,0065 / −0,0167 ✓ |

(Her hücrede AUC düşüşü / F1 düşüşü. ✗ olan iki hücrede AUC düşüşü 0,02'yi geçiyor.)

## 6. Testler ve kontroller

- ruff temiz; tüm repoda 233 test geçti (Kaan'ın Extension 1 testleri dahil). CI #24 yeşil.
- Resmi deneylerden önce üç deney geçici bir kopyada gerçek veriyle denendi (resmi olanlarla birebir aynı sayılar). Bu sonuçlar push edilmedi, kopya silindi.
- Halil'in `verify_metrics.py`'si (bağımsız hesap, projenin metrics.py'si ve sklearn metrikleri kullanılmadan): EXP-BASE-CLS-01 910 değer, EXP-RQ1-CLS-01 10.920 değer, ikisinde de 0 fark (`docs/validation/`).
- GPS: bizim GPS-UPM formülü 4/(1/P + 1/R + 1/Spec + 1/NPV), Halil'in pozitif ve negatif F1'in harmonik ortalamasıyla cebirsel olarak aynı.

## 7. Diğer

- `docs/ai_usage_log.md`: Halil'in 20:28'deki temizliğinde silinen 4 satır (Sude 14.12, Kaan Extension 1, Halil Excel, Halil metrik doğrulama) 20:03 sürümünden (`dd09545`) aynen geri eklendi (`107a786`).
- `ci.yml`: GitHub Actions'ın Node 20 uyarısı için `actions/checkout@v6` ve `actions/setup-python@v6`. Dosya uzaktan yazılamadığı için Osman elle değiştirdi.

## 8. Sonraki adımlar

- Grafikler: tam kümede ilk 5 modelin ROC eğrisi, AdaBoost'un karışıklık matrisi, k'ya göre AUC/F1.
- `results_classification.md` ve raporun sınıflandırma bölümü.
- ADR-005 (GPS formülü, De Diego vd., 2022), README, `run_all.py`.
