# Çalışma Raporu — Osman (K2) — 11 Aralık 2026

## 1. Özet

Bu raporda K2'nin üç adımı kaydedildi. Birincisi ortak Python ortamıdır: Python 3.11.9 ile `.venv` kuruldu, gerekli paketler yüklendi ve sürümleri `pip freeze` ile `requirements.txt` dosyasına sabitlendi (10 Aralık, commit `af1c661`). İkincisi sınıflandırma metrikleridir: `src/evaluation/metrics.py` CA, Precision, Recall, F1, Specificity, NPV, GPS-UPM ve ROC AUC değerlerini hesaplıyor; sıfıra bölmede 0 döndürüp uyarı veriyor. Metrikler için `tests/unit/test_metrics.py` içinde 7 test yazıldı. Görev listesindeki referans durum (TP 40, FP 10, TN 35, FN 15) için GPS-UPM 0,7492 çıkıyor. ruff kontrolü temiz; 7 testin 7'si geçti ve ekibin mevcut testleriyle birlikte 53 testin 53'ü geçti. Üçüncüsü test altyapısıdır: `pyproject.toml` doldurularak düz `pytest` komutu çalışır hale geldi ve ruff satır uzunluğu 100 yapıldı; `.github/workflows/ci.yml` ile her push'ta GitHub üzerinde `ruff check .` ve `pytest -q` otomatik çalışıyor; `.pre-commit-config.yaml` ruff kancalarıyla dolduruldu. Değişken seçimi K2'ye geçtiği için `src/rq1/selection.py` ve `configs/rq1/rq1.yaml` dosyalarındaki sahip satırları düzeltildi.

## 2. Bağlam

- Proje kapsamı RQ1 + Extension 1 (ADR-001). K2 sınıflandırma tarafından sorumlu: ortam/CI, metrikler, 12 algoritma, CV ve değişken seçimi.
- Ortam adımı herkesten önce yapıldı; diğer üyeler `pip install -r requirements.txt` ile aynı sürümleri kurar.
- Metrikler `cv_runner.py` (sonraki adım) tarafından her fold'un test kısmında çağrılacak. Kaan'ın veri katmanı (`4371f0e`) ve fold'ları (`f2f1838`) main'de.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `requirements.txt` | Değişti (`af1c661`) | Python 3.11 ortamının paket sürümleri (`pip freeze`, 28 paket) |
| `src/evaluation/metrics.py` | Değişti | `safe_div`, `confusion_counts`, `metrics_from_counts`, `compute_all`, `METRIC_NAMES` |
| `tests/unit/test_metrics.py` | Yeni | metrics.py birim testleri (7 test, yalnızca sentetik sayılar) |
| `pyproject.toml` | Değişti | pytest: `pythonpath = ["."]`, `testpaths = ["tests"]`; ruff: `line-length = 100`, `target-version = "py311"` |
| `.github/workflows/ci.yml` | Yeni | CI: Python 3.11, `pip install -r requirements.txt`, `ruff check .`, `pytest -q` (main'e push ve PR'larda) |
| `.pre-commit-config.yaml` | Değişti | İsteğe bağlı ruff kancaları (`ruff --fix`, `ruff-format`), rev v0.17.7 |
| `src/rq1/selection.py`, `configs/rq1/rq1.yaml` | Değişti | Sahip satırı K3 → K2 (Osman) |
| `docs/worklog/2026-12-11_osman_kodlar-testler-yapilanlar.md` | Yeni | Bu çalışma raporu |
| `docs/ai_usage_log.md` | Değişti | 10–11.12.2026 tarihli AI kullanım kayıtları |

## 4. Kodlar

### 4.1 `safe_div(numerator, denominator, name="metric") -> float`

- **Amaç:** Paydası 0 olan oranlarda programın çökmesini önlemek (TU-05).
- **Girdi:** pay, payda ve uyarıda görünecek metrik adı.
- **Çıktı:** `numerator / denominator`; payda 0 ise 0.0 ve `RuntimeWarning`.
- **Kim kullanacak:** `metrics_from_counts`.

### 4.2 `confusion_counts(y_true, y_pred) -> (TP, FP, TN, FN)`

- **Amaç:** Gerçek ve tahmin edilen etiketlerden karışıklık matrisi sayılarını çıkarmak; pozitif sınıf 1.
- **Tasarım kararı:** `confusion_matrix(..., labels=[0, 1])` kullanılır; bir fold'da tek sınıf tahmin edilse bile matris her zaman 2×2 olur.

### 4.3 `metrics_from_counts(tp, fp, tn, fn) -> dict`

- **Amaç:** Dört sayıdan CA, Precision, Recall, F1, Specificity, NPV ve GPS hesaplamak.
- **GPS-UPM:** `4 / (1/Precision + 1/Recall + 1/Specificity + 1/NPV)`. Bileşenlerden biri 0 ise GPS 0 döner ve uyarı verilir (harmonik ortalamada 1/0 tanımsız).
- **Kim kullanacak:** `compute_all`; testler.

### 4.4 `compute_all(y_true, y_prob, threshold=0.5) -> dict`

- **Amaç:** Tüm metrikleri tek çağrıda döndürmek. `cv_runner.py` her fold için bunu çağıracak.
- **Girdi:** gerçek etiketler (0/1), pozitif sınıf olasılıkları, eşik (varsayılan 0,5; eşik ve üstü 1 sayılır).
- **Çıktı:** `METRIC_NAMES` sırasıyla CA, Precision, Recall, F1, Specificity, NPV, GPS, AUC ve ayrıca TP, FP, TN, FN.
- **Hata durumu:** `y_true` tek sınıf içeriyorsa AUC tanımsızdır; NaN döner ve uyarı verilir.
- **Tasarım kararı:** AUC olasılıklardan, diğer metrikler eşikli tahminlerden hesaplanır.

### 4.5 Test altyapısı ve CI

- **pyproject.toml:** `pythonpath = ["."]` sayesinde testlerdeki `from src...` importu repo kökünden bulunur; düz `pytest` ve `python -m pytest` aynı sonucu verir. `line-length = 100`, Kaan'ın uyarısına göre: varsayılan 88 ile 4 dosyası `ruff format`'ta kırmızı olurdu.
- **ci.yml:** GitHub Actions, her `main` push'unda ve her PR'da Ubuntu üzerinde Python 3.11 kurar, `requirements.txt`'i yükler, `ruff check .` ve `pytest -q` çalıştırır. Ekipte PR onayı olmadığı için güvenlik ağı budur. `ruff format --check` bilerek eklenmedi: `scripts/leakage_scan.py` şu an biçimlendirme farkı veriyor (K3'e bildirildi).
- **.pre-commit-config.yaml:** Yalnızca isteğe bağlı yerel kanca; kurmak zorunlu değil. nbstripout eklenmedi (requirements.txt'te yok, notebooks/ boş).

## 5. Testler

| # | Test adı | Neyi kontrol ediyor | Beklenen | Gerçek |
|---|---|---|---|---|
| 1 | test_gps_upm_reference_value | TP 40, FP 10, TN 35, FN 15 için GPS | 0,7492 (±1e-4) | passed |
| 2 | test_basic_ratios_reference_values | Aynı durumda CA, Precision, Recall, Specificity, NPV, F1 | 0,75 / 0,8 / 40/55 / 35/45 / 0,7 / formül | passed |
| 3 | test_safe_div_zero_denominator_warns_and_returns_zero | Sıfıra bölme | 0 ve RuntimeWarning | passed |
| 4 | test_no_positive_predictions_gives_zero_precision_and_gps | Hiç pozitif tahmin yoksa | Precision 0, GPS 0, uyarı | passed |
| 5 | test_compute_all_counts_and_keys | Olasılıklardan sayılar ve anahtarlar | (40, 10, 35, 15), GPS 0,7492, AUC 0–1 | passed |
| 6 | test_compute_all_threshold_changes_predictions | Eşik 0,85 | FP 0 | passed |
| 7 | test_auc_single_class_is_nan_with_warning | Tek sınıflı y_true | AUC NaN, uyarı | passed |

## 6. Doğrulama çıktıları

- `ruff check` (line-length 100): All checks passed.
- `python -m pytest tests/unit/test_metrics.py -v`: 7 passed.
- `python -m pytest -q` (tüm repo): 53 passed.
- pyproject.toml sonrası düz `pytest -q`: 53 passed; `ruff check .` (tüm repo): All checks passed.

## 7. Beklenenle karşılaştırma

Görev listesindeki referans değer (GPS-UPM ≈ 0,7492) birebir tuttu. Elle hesap: P = 0,8; R = 0,7273; Specificity = 0,7778; NPV = 0,7 → 4 / (1,25 + 1,375 + 1,2857 + 1,4286) = 0,7492.

## 8. Varsayımlar ve sınırlamalar

- Pozitif sınıf 1'dir (`flourishing_all4 = 1`).
- Eşik varsayılan 0,5; eşik ayarı yapılmıyor (ADR-003: hiperparametre ayarı yok).
- CI ilk çalışması (#1) yeşil geçti; ekibin sonraki 5 push'u da yeşil.

## 9. Açık konular ve sonraki adımlar

1. `configs/shared/models.yaml` + `src/evaluation/models.py` (12 algoritma + Dummy).
2. `src/evaluation/cv_runner.py` (folds.csv ile).

## 10. Nasıl tekrar üretilir

Repo kökünde (Git Bash):

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
ruff check src/evaluation/metrics.py tests/unit/test_metrics.py
python -m pytest tests/unit/test_metrics.py -v
```

Beklenen: ruff "All checks passed!", pytest "7 passed".

## 11. AI kullanımı

`requirements.txt` adımı Claude Code ile, `metrics.py`, testler ve bu rapor Claude (claude.ai) ile taslak olarak hazırlandı; Osman tarafından incelendi ve kendi `.venv`'inde çalıştırıldı.

Osman'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest çıktısı (test_metrics: 7 passed; tüm repo: hiç failed yok)
- [x] GPS-UPM referans değeri (0,7492)
- [x] CI ilk çalışması yeşil (Actions sekmesi, CI #1, commit `22e4ec7`, 39 s)

## 12. Commit bilgisi

- Ortam: `af1c661`, "chore: pin Python 3.11 environment", 10 Aralık 2026 21:42, `main`'e push edildi.
- Metrikler: `7ef8606`, "feat: evaluation metrics incl. GPS-UPM", 11 Aralık 2026 21:42, `main`'e push edildi (`metrics.py`, `test_metrics.py`).
- Test altyapısı/CI: `d852155`, "ci: run ruff and pytest on every push", 11 Aralık 2026 21:43, `main`'e push edildi (`pyproject.toml`, `ci.yml`, `.pre-commit-config.yaml`, `rq1.yaml`, `selection.py`).
- Rapor ve AI kaydı: `22e4ec7`, "docs: Osman worklog and AI usage log", 11 Aralık 2026 21:43, `main`'e push edildi. Bu commit CI'ın ilk çalışmasını (#1) başlattı ve yeşil geçti; sonraki 5 çalışma da (#2–#6) yeşil.
