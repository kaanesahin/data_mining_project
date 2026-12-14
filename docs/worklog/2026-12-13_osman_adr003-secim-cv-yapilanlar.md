# Çalışma Raporu — Osman (K2) — 13 Aralık 2026 — ADR-003, değişken seçimi, CV ve deney kaydı

## 1. Özet

Bu adımda RQ1'in kuralı ve onu uygulayacak üç modül hazırlandı. **ADR-003** RQ1 kriterini gerçek sonuç görülmeden sabitliyor: teknikler mi, l1, rf; k = 10, 25, 50, 100; seçim yalnızca fold'un eğitim satırlarında; "karşılaştırılabilir" = tam kümenin en iyi modelinde AUC ve F1 düşüşü ≤ 0,02; hiperparametre ayarı ve anlamlılık testi yok. `rq1.yaml`'da değişken seçimi için Random Forest 500 ağaca çıkarıldı (plan). **`src/rq1/selection.py`** üç teknikle her fold'da en iyi k değişkeni seçip kaydı `exp_id, fold, technique, k, rank, feature, score` sütunlarıyla üretiyor. **`src/evaluation/cv_runner.py`** sabit fold'larda ön işleme ve modelleri yalnızca eğitim satırlarına uydurup fold metriklerini ve OOF olasılıklarını üretiyor; ADR-003'ün en iyi model ve karşılaştırma kuralını uyguluyor. **`src/evaluation/registry.py`** resmi deneyleri `experiments/registry.csv`'ye yazıyor ve commit edilmemiş değişiklik varsa reddediyor. 29 yeni test yazıldı; ruff temiz, tüm repoda 167 test geçti (3'ü feature_types.csv beklediği için atlandı). Gerçek veriyle deney yapılmadı.

## 2. Bağlam

- 13 Aralık görev listesinde K2'ye "bugün bitmesi şart" olarak ADR-003 ve rq1.yaml'daki RF ağaç sayısı verildi; ardından selection.py, cv_runner.py ve registry.py.
- Kaan'ın `preprocess.py`'si (`d57cc23`) main'de. `preprocessor_for(columns, cfg)` her fold'da yalnızca eğitim satırlarına uyduruluyor; bu modüller onu kullanıyor.
- `feature_types.csv` Sude'nin PR #1'inde; henüz main'de değil. Bu yüzden testler sahte veriyle ve basit bir ölçekleyiciyle yazıldı (Kaan'ın testlerindeki gibi).
- ADR-003'ün değeri, ilk gerçek sonuçtan önce repoya girmesinde. Bu nedenle bu adımda gerçek veriyle hiçbir seçim ya da sınıflandırma çalıştırılmadı.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `docs/decisions/ADR-003.md` | Değişti (şablondu) | RQ1 teknikleri, k, sızıntı kuralı, en iyi model ve karşılaştırma kriteri |
| `configs/rq1/rq1.yaml` | Değişti | `rf.n_estimators` 300 → 500 |
| `src/rq1/selection.py` | Değişti (şablondu) | mi / l1 / rf seçimi, fold döngüsü, seçim kaydı |
| `src/evaluation/cv_runner.py` | Değişti (şablondu) | fold_series, run_cv, summarize, best_model, compare_to_full, write_results |
| `src/evaluation/registry.py` | Değişti (şablondu) | start_run, finish_run, git_state |
| `tests/unit/test_selection.py` | Yeni | 16 test |
| `tests/unit/test_cv_runner.py` | Yeni | 8 test |
| `tests/unit/test_registry.py` | Yeni | 5 test |
| `docs/ai_usage_log.md` | Değişti | 13.12 satırı |
| `docs/worklog/2026-12-13_osman_adr003-secim-cv-yapilanlar.md` | Yeni | Bu rapor |

## 4. Kodlar

### 4.1 ADR-003 (özet)

| Konu | Karar |
|---|---|
| Teknikler | mi (Mutual Information), l1 (L1-LR, C yolu), rf (RF önemi, 500 ağaç) |
| k | 10, 25, 50, 100; referans 778 değişken |
| Sızıntı | Ön işleme ve seçim yalnızca fold'un eğitim satırlarında |
| En iyi model | Tam kümede ortalama AUC en yüksek; eşitlikte F1, sonra models.yaml sırası; küçük kümeler çalıştırılmadan seçilir |
| Karşılaştırılabilir | En iyi modelde AUC(tam) − AUC(küçük) ≤ 0,02 **ve** F1(tam) − F1(küçük) ≤ 0,02; küçük küme daha iyiyse sağlanmış sayılır |
| Hipotez | H1: en az bir teknikle ≤ 50 değişkenlik küme kriteri sağlar |
| Yok | Hiperparametre ayarı, anlamlılık testi |

Planda olmayan üç ayrıntı (en iyi modelin tam kümeye göre sabitlenmesi, eşitlik kuralları, tek yönlü fark) ADR'de "K2 tarafından eklendi" diye işaretli.

### 4.2 `src/rq1/selection.py`

- `load_rq1_settings(cfg)`: rq1.yaml'ı okur (`paths.rq1_config` varsa o); bilinmeyen teknik ve geçersiz k için `ValueError`.
- `mi_scores`, `rf_scores`, `l1_scores`: değişken başına puan (yüksek = önemli). L1: C `c_start`'tan başlayıp `c_factor` ile büyür; en az k sıfır olmayan katsayıya ulaşınca |katsayı| puan olur. scikit-learn 1.9'da `penalty` kullanımdan kalktığı için `l1_ratio=1.0, solver="liblinear"` kullanıldı.
- `top_k(scores, k)`: en yüksek k değişken; eşitlikte sütun sırası korunur (deterministik).
- `select_features(X, y, technique, k_values, settings, seed)`: tek fold'un eğitim satırları için; mi ve rf puanları k'dan bağımsız olduğu için bir kez hesaplanır.
- `run_selection(X, y, folds, cfg, exp_id, ...)`: her fold'da ön işlemeyi yalnızca eğitim satırlarına uydurur, sonra seçer. Çıktı: seçim kaydı (`LOG_COLUMNS`), satır sayısı = fold × teknik × Σk (gerçek veride 5 × 3 × 185 = 2775).
- `features_by_fold(log, technique, k)`: cv_runner'a verilecek `{fold: [değişkenler]}`.
- `write_selection_log(log, cfg)`: `results/raw/selection_log.csv`.

### 4.3 `src/evaluation/cv_runner.py`

- `fold_series(raw, cfg)`: fold'u `child_id` ile birleştirir (satır sırasına güvenmez); fold'u olmayan id için `ValueError`.
- `run_cv(X, y, folds, cfg, exp_id, models=None, features_by_fold=None, ...)`: her fold'da ön işleme ve her model yalnızca eğitim satırlarına uydurulur; test satırlarında `compute_all`. Çıktı: fold metrikleri (model × fold) ve OOF olasılıkları (id, fold, y_true, y_prob). `features_by_fold` verilirse RQ1 küçük kümeleri fold başına farklı değişkenle çalışır.
- `summarize(metrics)`: model başına ortalama ve standart sapma.
- `best_model(summary)`: ADR-003 kuralı; Dummy aday değil.
- `compare_to_full(full, subset, model)`: AUC ve F1 düşüşü ve `comparable` hükmü (eşik 0,02).
- `write_results(...)`: `results/raw/<exp_id>_fold_metrics.csv` ve `<exp_id>_oof.csv`.

### 4.4 `src/evaluation/registry.py`

- `start_run(...)`: git commit'i, dirty durumu, ham veri ve folds.csv SHA256'sı, config dosyalarının ortak SHA256'sı, seed, ortam (Python/sklearn/pandas sürümü) ve tarihle `running` satırı ekler. İzlenen dosyalarda commit edilmemiş değişiklik varsa `DirtyWorkingTreeError`; aynı exp_id ikinci kez kullanılamaz.
- `finish_run(exp_id, cfg, status="done"|"failed")`.
- `git_state(repo_root)`: yeni (izlenmeyen) sonuç dosyaları "dirty" sayılmaz.

## 5. Testler

| Dosya | Test | Kontrol |
|---|---|---|
| test_selection | test_settings_from_rq1_yaml | rq1.yaml: 3 teknik, k listesi, RF 500, min_folds 3 |
| | test_exactly_k_features_and_signals_first [mi, l1, rf] | Tam k değişken, rank 1..k, tekrarsız; k = 2'de iki gerçek sinyal seçiliyor |
| | test_same_input_same_output [mi, l1, rf] | Aynı girdi aynı sonucu veriyor |
| | test_bad_k_rejected [0, −3, 15, 100] | k < 1 veya k > değişken sayısı → ValueError |
| | test_unknown_technique_rejected | Bilinmeyen teknik → ValueError |
| | test_top_k_ties_keep_column_order | Eşit puanda sütun sırası |
| | test_run_selection_log_shape_and_columns | Sütunlar ve satır sayısı (5 × 3 × 7) |
| | test_selection_ignores_test_rows | Yalnızca test fold'unda hedefe eşit olan sütun o fold'da seçilmiyor |
| | test_write_selection_log | Dosya yazılıyor ve geri okunuyor |
| test_cv_runner | test_one_row_per_model_and_fold | model × fold satır, metrik sütunları |
| | test_oof_every_row_once_per_model | Her satır her modelde bir kez, doğru fold'da |
| | test_preprocessor_fitted_on_training_rows_only | Ön işleme tam olarak eğitim satırlarına uyduruluyor |
| | test_features_by_fold_used | Fold başına değişken listesi uygulanıyor |
| | test_model_beats_dummy_on_easy_data | Kolay veride LR AUC > 0,9; Dummy AUC 0,5 |
| | test_best_model_rule_and_ties | ADR-003 en iyi model ve eşitlik kuralı |
| | test_compare_to_full_threshold | 0,02 sınırı, aşım ve küçük kümenin daha iyi olması |
| | test_fold_series_joins_on_id | id ile birleştirme, eksik id hatası |
| test_registry | test_clean_repo_start_and_finish | Temiz repoda satır, commit, SHA256'lar, done |
| | test_dirty_repo_rejected | İzlenen dosya değişmişse ret, satır yazılmıyor |
| | test_untracked_files_do_not_count_as_dirty | Yeni sonuç dosyası dirty değil |
| | test_allow_dirty_records_flag | Deneme koşusunda dirty bayrağı kaydediliyor |
| | test_duplicate_id_and_bad_finish_rejected | Tekrar id, olmayan id, geçersiz durum, bitmiş koşu |

## 6. Doğrulama çıktıları

- `ruff check .`: All checks passed.
- `pytest -q tests/unit/test_selection.py tests/unit/test_cv_runner.py tests/unit/test_registry.py`: 29 passed.
- `pytest -q` (tüm repo): 167 passed, 3 skipped (feature_types.csv'yi bekleyen Kaan testleri).

## 7. Beklenenle karşılaştırma

Görev listesindeki test şartları: "tam k değişken dönmeli" (test 2), "aynı girdi aynı sonucu vermeli" (test 3), "k değişken sayısından büyükse hata vermeli" (test 4) → sağlandı. Kayıt sütunları listedekiyle birebir: `exp_id, fold, technique, k, rank, feature, score`.

## 8. Varsayımlar ve sınırlamalar

- Puan birimleri tekniğe göre farklı (MI nat, L1 |katsayı|, RF önem); teknikler arasında puan karşılaştırılmaz, yalnızca sıra kullanılır.
- MI'da tüm değişkenler sürekli kabul edilir (scikit-learn varsayılanı); ölçeklenmiş kategorik kodlar da bu şekilde puanlanır.
- L1'de C yolu bitince hâlâ k'dan az sıfır olmayan katsayı varsa uyarı verilir ve sıralamada sıfır puanlılar da yer alır.
- `best_model` Dummy'yi aday saymaz.
- `registry` git'in PATH'te olmasını ister (Git Bash ve CI'da var).

## 9. Açık konular ve sonraki adımlar

1. PR #1 main'e girince gerçek veride baseline: `run_cv` ile 12 model + Dummy (EXP-BASE-CLS-01), registry ile.
2. Gerçek veride seçim: `run_selection` (EXP-RQ1-SEL-01) ve `selection_log.csv` → Kaan'ın konsensüs ve Extension 1 kodu.
3. RQ1 sınıflandırma: her teknik ve k için `features_by_fold` ile `run_cv`, `compare_to_full` ile hüküm.
4. Bu adımları tek komutla çalıştıracak `scripts/run_baseline.py` ve `scripts/run_rq1.py`.
5. Vakit kalırsa ADR-005 (GPS-UPM formülü ve kaynağı).

## 10. Nasıl tekrar üretilir

```bash
source .venv/Scripts/activate
ruff check .
pytest -q tests/unit/test_selection.py tests/unit/test_cv_runner.py tests/unit/test_registry.py
pytest -q
```

Beklenen: ruff "All checks passed!", 29 passed; tüm repo hiç failed yok.

## 11. AI kullanımı

ADR-003, rq1.yaml değişikliği, selection.py, cv_runner.py, registry.py, testler ve bu rapor Claude (claude.ai) ile hazırlandı; Osman tarafından incelendi ve kendi `.venv`'inde çalıştırıldı.

Osman'ın kontrol ettiği çıktılar:

- [x] ADR-003 okundu, kriter onaylandı (eşik 0,02 ekip planındaki gibi bırakıldı)
- [x] ruff çıktısı ("All checks passed!")
- [x] pytest: 29 yeni test geçti; tüm repo 167 passed, 3 skipped
- [x] GitHub Actions yeşil (CI #13, commit `b6c3fd6`, 44 s)

## 12. Commit bilgisi

- ADR-003, seçim, CV ve kayıt: `7fdbffc`, "feat: ADR-003, RQ1 feature selection, CV runner and experiment registry", 13 Aralık 2026 19:16, `main`'e push edildi (`ADR-003.md`, `rq1.yaml`, `selection.py`, `cv_runner.py`, `registry.py`, 3 test dosyası). ADR-003 böylece gerçek veriyle hiçbir seçim ya da sınıflandırma çalıştırılmadan repoya girdi.
- Rapor ve AI kaydı: `b6c3fd6`, "docs: Osman worklog and AI log for 13 Dec", 13 Aralık 2026 19:16, `main`'e push edildi. CI #13 yeşil.
