# Çalışma Raporu — Osman (K2) — 12 Aralık 2026 — Modeller ve RQ1 ayarları

## 1. Özet

Bu adımda sınıflandırmanın model tarafı hazırlandı. `configs/shared/models.yaml` 12 sınıflandırıcıyı ve Dummy referansını sabit parametrelerle listeliyor. `src/evaluation/models.py` bu dosyayı okuyup kontrol ediyor (tam 12 model, benzersiz adlar, yalnızca scikit-learn sınıfları) ve modelleri kuruyor; `random_state` base.yaml'daki seed (42) ile destekleyen her modele veriliyor. `tests/unit/test_models.py` içinde 8 test var; 13 modelin hepsi sahte veride eğitildi ve olasılık verdi. Ayrıca `configs/rq1/rq1.yaml` dolduruldu: teknikler mi, l1, rf; k = 10, 25, 50, 100; konsensüs için min_folds = 3. ruff temiz; tüm repoda 98 testin 98'i geçti. Gerçek veride (1978 × 778) 13 modelin hepsi hatasız eğitildi.

## 2. Bağlam

- ADR-001'e göre K2: ortam, CI, metrikler, sınıflandırma modelleri, CV ve değişken seçimi.
- Önceki adımlar: `requirements.txt` (`af1c661`), `metrics.py` (`7ef8606`), CI (`d852155`).
- Kaan'ın dışlama adımıyla (`143d989`) geçerli değişken sayısı 778 oldu; X, `split_features_target(df, cfg)` ile alınıyor.
- `cv_runner.py` ön işlemeye (`preprocess.py`, Kaan) bağlı; o da `feature_types.csv`'yi (Halil) bekliyor. Bu yüzden bu adım yalnızca modeller ve RQ1 ayarlarını kapsıyor.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `configs/shared/models.yaml` | Değişti | 12 model + Dummy: ad, scikit-learn sınıfı, sabit parametreler |
| `src/evaluation/models.py` | Değişti | `load_model_settings`, `build_models` |
| `tests/unit/test_models.py` | Yeni | 8 birim testi, yalnızca sahte veri |
| `configs/rq1/rq1.yaml` | Değişti | RQ1 seçim ayarları: teknikler, k listesi, L1 C yolu, RF ağaç sayısı, konsensüs kuralı |
| `docs/ai_usage_log.md` | Değişti | Osman'ın 10–11.12 satırlarındaki iki boş sütun dolduruldu; 12.12 satırı eklendi |
| `docs/worklog/2026-12-12_osman_models-yapilanlar.md` | Yeni | Bu çalışma raporu |

## 4. Kodlar ve ayarlar

### 4.1 `models.yaml`

| # | Ad | Sınıf | Sabit parametreler |
|---|---|---|---|
| 1 | LogisticRegression | linear_model.LogisticRegression | C=0.1, max_iter=2000 |
| 2 | LDA | discriminant_analysis.LinearDiscriminantAnalysis | solver=lsqr, shrinkage=auto |
| 3 | GaussianNB | naive_bayes.GaussianNB | varsayılan |
| 4 | kNN | neighbors.KNeighborsClassifier | n_neighbors=15 |
| 5 | DecisionTree | tree.DecisionTreeClassifier | max_depth=6 |
| 6 | RandomForest | ensemble.RandomForestClassifier | n_estimators=300 |
| 7 | ExtraTrees | ensemble.ExtraTreesClassifier | n_estimators=300 |
| 8 | AdaBoost | ensemble.AdaBoostClassifier | varsayılan |
| 9 | GradientBoosting | ensemble.GradientBoostingClassifier | varsayılan |
| 10 | HistGradientBoosting | ensemble.HistGradientBoostingClassifier | varsayılan |
| 11 | SVM_RBF | svm.SVC | kernel=rbf, probability=True |
| 12 | MLP | neural_network.MLPClassifier | hidden_layer_sizes=(64,), early_stopping=True |
| ref | Dummy | dummy.DummyClassifier | strategy=most_frequent (12'ye sayılmaz) |

Seed models.yaml'da değil, base.yaml'da (tek kaynak).

### 4.2 `load_model_settings(cfg: dict) -> dict`

- **Amaç:** models.yaml'ı okuyup kontrol etmek.
- **Yol:** `cfg["paths"]["models_config"]` varsa o, yoksa `configs/shared/models.yaml`. base.yaml'a dokunulmadı (Kaan'ın dosyası); Kaan isterse `paths` altına `models_config` ekleyebilir.
- **Hata durumları:** `ValueError`: model sayısı 12 değilse; ad tekrarlanıyorsa; `name`/`class` eksikse; sınıf `sklearn.` ile başlamıyorsa (dosyadan rastgele kod çalıştırılmasın diye).

### 4.3 `build_models(cfg: dict, include_reference: bool = True) -> dict`

- **Amaç:** Her çağrıda yeni, eğitilmemiş modeller döndürmek (`{ad: model}`, models.yaml sırasıyla; Dummy en sonda).
- **Seed:** `random_state` parametresi olan her modele `cfg["seed"]` verilir (LR, DecisionTree, RF, ExtraTrees, AdaBoost, GB, HGB, SVC, MLP, Dummy).
- **Not:** YAML liste döndürdüğü için MLP'nin `hidden_layer_sizes` değeri tuple'a çevrilir.
- **Kim kullanacak:** `cv_runner.py` (K2), RQ1 deneyleri.

### 4.4 `rq1.yaml`

- `techniques: [mi, l1, rf]`, `k_values: [10, 25, 50, 100]`, `consensus.min_folds: 3` (görev listesinden).
- Şablonun istediği diğer ayarlar `selection.py` yazılırken kullanılacak ve gerekirse değiştirilecek: L1 C yolu (`c_start` 0,001, `c_factor` 2, `c_max_steps` 30), RF için `n_estimators` 300, konsensüs eksik kalırsa ortalama sıraya göre tamamlama (`fill: mean_rank`).

## 5. Testler

| # | Test adı | Neyi kontrol ediyor | Beklenen | Gerçek |
|---|---|---|---|---|
| 1 | test_twelve_models_plus_dummy | Model sayısı ve Dummy'nin yeri | 13 (Dummy son); referanssız 12 | passed |
| 2 | test_seed_set_where_supported | random_state olan her modelde seed | 42 | passed |
| 3 | test_fixed_parameters_from_yaml | YAML parametreleri modele geçiyor mu | C 0,1; k 15; 300 ağaç; (64,); probability True | passed |
| 4 | test_every_model_fits_and_gives_probabilities | 13 modelin sahte veride (200 × 20) fit + predict_proba | Şekil (200, 2), satır toplamı 1 | passed |
| 5 | test_same_seed_gives_same_predictions | Aynı seed ile iki RF aynı olasılığı veriyor mu | Birebir aynı | passed |
| 6 | test_wrong_model_count_rejected | 11 modelli dosya | ValueError | passed |
| 7 | test_non_sklearn_class_rejected | `os.system` sınıf olarak yazılırsa | ValueError | passed |
| 8 | test_duplicate_name_rejected | Aynı ad iki kez | ValueError | passed |

## 6. Doğrulama çıktıları

- `ruff check .`: All checks passed.
- `pytest -q tests/unit/test_models.py`: 8 passed.
- `pytest -q` (tüm repo): 98 passed.
- Gerçek veri denemesi (yalnızca kontrol, sonuç değil): `load_raw` → `map_special_codes` → `split_features_target` ile X (1978, 778); eksikler geçici olarak medyanla dolduruldu. 13 modelin hepsi hatasız eğitildi. Eğitim süreleri (s): LR 2,5 · LDA 0,2 · GNB 0,0 · kNN 0,0 · DT 0,1 · RF 1,7 · ET 1,7 · Ada 0,7 · GB 3,1 · HGB 1,9 · SVM 6,1 · MLP 0,2 · Dummy 0,0.

## 7. Beklenenle karşılaştırma

Görev listesi: "13 modelin hepsi fit + predict_proba çalışmalı" → sağlandı. Proje tanımı "en az 10 sınıflandırma algoritması" istiyor; 12 model var (2 yedek).

## 8. Varsayımlar ve sınırlamalar

- **SVC(probability=True) uyarısı:** scikit-learn 1.9'da bu parametre kullanımdan kaldırılma sürecine girdi (1.11'de kalkacak) ve FutureWarning veriyor. requirements.txt 1.9.1'e sabit olduğu için çalışıyor; testte bu uyarı bilerek susturuldu. Sürüm yükseltilirse `CalibratedClassifierCV(SVC(), ensemble=False)` kullanılmalı.
- Gerçek veri denemesinde LR "converge etmedi" uyarısı verdi; veri ölçeklenmediği için beklenen bir durum. Ön işlemedeki ölçekleme (`preprocess.py`) bunu giderecek.
- Hiperparametre ayarı yapılmıyor (ADR-003).

## 9. Açık konular ve sonraki adımlar

1. `cv_runner.py`: her fold'da `preprocess` hattı + model yalnızca eğitim satırlarına fit, test satırlarında `compute_all`. `preprocess.py` (Kaan) gelince.
2. `src/rq1/selection.py`: rq1.yaml'daki üç teknik.

## 10. Nasıl tekrar üretilir

```bash
source .venv/Scripts/activate
ruff check .
pytest -q tests/unit/test_models.py -v
pytest -q
```

Beklenen: ruff "All checks passed!", test_models 8 passed, tüm repo hiç failed yok.

## 11. AI kullanımı

models.yaml, models.py, test_models.py, rq1.yaml ve bu rapor Claude (claude.ai) ile hazırlandı; Osman tarafından incelendi ve kendi `.venv`'inde çalıştırıldı.

Osman'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest: test_models 8 passed; tüm repo 98 passed
- [x] GitHub Actions yeşil (CI #7, commit `a12de0b`, 37 s)

## 12. Commit bilgisi

- Modeller ve RQ1 ayarları: `e7c7746`, "feat: fixed parameters for 12 classifiers", 12 Aralık 2026 18:21, `main`'e push edildi (`models.yaml`, `models.py`, `test_models.py`, `rq1.yaml`).
- Rapor ve AI kaydı: `a12de0b`, "docs: Osman models worklog, AI log and commit hashes", 12 Aralık 2026 18:21, `main`'e push edildi. CI #7 yeşil.
