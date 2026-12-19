# Çalışma Raporu — Osman (K2) — 19 Aralık 2026 — Sınıflandırma deneyleri, şekiller ve sampling

## 1. Özet

Veri sürümü 2 (32.934 çocuk, 132 geçerli değişken) ile iki resmi sınıflandırma deneyi çalıştırıldı ve sınıflandırma şekilleri üretildi. Kaan'ın isteği üzerine sampling ek analizi de yapıldı: kod, testler, ADR-003 bölümü ve iki ek deney.

- **EXP-BASE-CLS-01:** En iyi model GradientBoosting (AUC 0,854, F1 0,818). Dummy CA 0,577. Hiçbir AUC 0,90'ı geçmedi.
- **EXP-RQ1-CLS-01:** Tam kümeyle karşılaştırılabilir en küçük küme L1 ve RF ile 10, MI ile 25 değişken. H1 destekleniyor.
- **EXP-BASE-CLS-02 (sınıf dengeleme):** Eğitim fold'unda çoğunluk sınıfı azaltılınca Specificity 6-8 puan arttı, Recall 4-7 puan düştü, AUC değişmedi (±0,002).
- **EXP-BASE-CLS-03 (öğrenme eğrisi):** Yorum kuralına göre yeterli örneklem RandomForest'ta 2.500 çocuk, LogisticRegression ve GradientBoosting'de 5.000 çocuk (tam eğitim fold'u ~26.347).

## 2. Bağlam

- 19 Aralık görev listesi, Osman 1-3: iki deney ve şekiller.
- Kaan, 16:24-16:26: "iki tane daha test isticem", "hoca derste samplingle ilgili konuşmuştu eksik bırakmayalım". Görev dosyası `sampling_2026-12-19.txt`.
- Kural: sampling yalnızca eğitim fold'unda; ana sonuçlar (en iyi model, RQ1 hükmü, kümeleme, E1) değişmez. SVM geri gelmez.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/evaluation/sampling.py` | Yeni | `undersample_majority`, `stratified_subsample` (iç içe, sınıf oranı korunur), `make_sampler`, `load_sampling_settings` |
| `configs/shared/sampling.yaml` | Yeni | Yöntem, örneklem boyutları (1000/2500/5000/10000), öğrenme eğrisi modelleri, yorum eşiği 0,01 |
| `src/evaluation/cv_runner.py` | Değişti | `run_cv`'ye isteğe bağlı `train_sampler`; test fold'una dokunulmaz, verilmezse eskisiyle aynı |
| `src/evaluation/experiments.py` | Değişti | `run_balanced_classification`, `run_learning_curve`, `learning_curve_table`, `balanced_vs_full`, `auc_alerts` |
| `src/evaluation/plots.py` | Değişti | Öğrenme eğrisi şekli; `make_figures --only classification` tablosu varsa onu da üretir |
| `scripts/run_baseline.py` | Değişti | EXP-BASE-CLS-02 ve EXP-BASE-CLS-03 |
| `docs/decisions/ADR-003.md` | Değişti | "Sampling (ek analiz)" bölümü (deneyden önce) ve bir düzeltme (aşağıda) |
| `tests/unit/test_sampling.py` | Yeni | 10 test |
| `tests/unit/test_classification_experiments.py` | Değişti | İki deney ve yorum kuralı için 4 test |
| `results/...`, `experiments/registry.csv` | Yeni/Değişti | Dört resmi deneyin çıktıları ve sınıflandırma şekilleri |

## 4. Sonuçlar

**EXP-BASE-CLS-02**, GradientBoosting (dengeli / tam): CA 0,775 / 0,779; Precision 0,807 / 0,780; Recall 0,803 / 0,859; Specificity 0,738 / 0,670; NPV 0,734 / 0,778; F1 0,805 / 0,818; GPS 0,769 / 0,766; AUC 0,854 / 0,854. Diğer modellerde de aynı yön görüldü (`cls_balanced_vs_full.csv`). NPV beklenenin tersine düştü: model daha çok 0 dediği için 0 tahminlerinin içinde gerçek 1'ler arttı.

**EXP-BASE-CLS-03**, ortalama AUC (5 test fold):

| Model | 1.000 | 2.500 | 5.000 | 10.000 | Tamamı (~26.347) |
|---|---|---|---|---|---|
| LogisticRegression | 0,827 | 0,837 | **0,842** | 0,845 | 0,848 |
| RandomForest | 0,831 | **0,837** | 0,840 | 0,842 | 0,845 |
| GradientBoosting | 0,834 | 0,844 | **0,849** | 0,852 | 0,854 |

Kalın: yorum kuralına göre yeterli olan en küçük örneklem. "Tamamı" satırı EXP-BASE-CLS-01 ile birebir aynı (GradientBoosting 0,8542, LogisticRegression 0,8477). Yani örnekleme kodu, örnekleme yapılmadığında sonucu değiştirmiyor.

## 5. Testler ve kontroller

- `ruff check .` temiz, `pytest -q` 304 geçti.
- Testler şunları doğruluyor: test fold'una dokunulmuyor; dengeli sınıf sayıları eşit; stratified oran korunuyor; örneklemler iç içe; aynı seed aynı sonucu veriyor; örnekleme verilmezse ya da bütün satırları tutan bir örnekleme verilirse `run_cv` birebir aynı sonucu veriyor; eğitim dışı satır veren bir örnekleme reddediliyor.
- Deneylerden önce gerçek veride metriklere bakmadan duman testi yapıldı: dengeli eğitim fold'u 22.310 çocuk, test fold'u 6.587 çocuk.
- Dört deneyin hepsi temiz kodla çalıştı (`dirty = False`).

## 6. ADR-003 düzeltmesi (dürüstlük notu)

Sampling bölümündeki bir cümle, dengeli eğitimde Dummy'nin "hep 1 diyeceğini" söylüyordu. EXP-BASE-CLS-02'de Dummy'nin hep 0 dediği görüldü (CA 0,423). Bunun sebebi şu: `most_frequent`, sınıflar eşitken ilk sınıfı seçiyor. Cümle düzeltildi ve ADR'de düzeltme olarak işaretlendi. Kurallar ve yorum kuralı değişmedi.

## 7. Sonraki adımlar

- Push, Actions, gruba haber. Halil, `verify_metrics.py`'yi CLS-02 tahminlerinde çalıştırabilir (`results/raw/EXP-BASE-CLS-02_oof.csv`, bütün modeller).
- `results_classification.md` (sampling sonuçları dahil), `method.md`, README, ADR-005, `run_all.py`, appendix.
