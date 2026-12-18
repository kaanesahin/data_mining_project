# Çalışma Raporu — Osman (K2) — 18 Aralık 2026 — Veri sürümü 2 için K2 kodu

## 1. Özet

Ders yeni veri dosyasını verdi (32.934 çocuk, 132 geçerli değişken). Kaan veri katmanını kurdu (`2d947b5`) ve eski çalışmayı arşivledi (`951e110`). Bu adımda 17 Aralık görev listesindeki K2 işleri yapıldı. Yeni veride hiçbir seçim ya da sınıflandırma sonucu üretilmeden ve görülmeden ADR-003'e üç karar yazıldı. Bunlar: SVM çıktı ve 11 model kaldı, MI'da bütün değişkenler ayrık puanlanıyor, sızıntı alarmı 0,90 oldu. Kod da buna göre güncellendi: models.yaml, models.py, experiments.py, selection.py, rq1.yaml ve plots.py. Actions'ı kıran iki test (730 → 121/132) düzeltildi. Bütün repoda 268 test geçiyor.

## 2. Bağlam

- 17 Aralık görev listesi, Osman 1 ve 2: ADR-003 kararları ve kod düzeltmeleri. Osman 3 (EXP-RQ1-SEL-01) bu commit push edildikten sonra çalıştırılacak.
- Kaan, 17 Aralık 22:11: "test_selection.py'de iki yerde 730 yazıyor, 121 olacak. Actions şu an bu yüzden kırmızı."
- Yeni dosyadaki 11 sürekli değişkenin hepsi küçük sayaçlar: 4 ile 16 arası farklı değer (`MedRiskct_23`, `CondCnt_23`, `ACEct_23` vb.). Bu, "bütün değişkenler ayrık" kararının gerekçesi.

## 3. Değişen dosyalar

| Dosya | Değişiklik |
|---|---|
| `docs/decisions/ADR-003.md` | 132 değişken, 11 model; "Değişiklik kaydı, 18 Aralık 2026" (üç karar ve tahmin dosyası kararı) |
| `configs/shared/models.yaml` | SVM_RBF çıktı; RandomForest ve ExtraTrees'e `n_jobs: -1` |
| `src/evaluation/models.py` | `EXPECTED_MODELS = 11` |
| `configs/rq1/rq1.yaml` | `mi.discrete_categorical: true` yerine `mi.discrete: all` (`all`, `categorical`, `none`) |
| `src/rq1/selection.py` | `categorical_features` yerine `discrete_features` (üç seçenek, bilinmeyen değerde hata) |
| `src/evaluation/experiments.py` | `DUMMY_CA_EXPECTED = 0.577`, `AUC_ALERT = 0.90`; kayıt metinleri 11 model; RQ1 tahmin dosyası yalnızca en iyi model |
| `src/evaluation/plots.py` | Başlıklardaki elle yazılmış 778 yerine `feature_types.csv`'deki gerçek sayı |
| `scripts/run_rq1.py`, `scripts/run_baseline.py` | Açıklama satırları 11 model |
| `tests/unit/test_selection.py`, `test_models.py`, `test_classification_experiments.py`, `test_plots.py` | Yeni sayılar ve yeni davranışlar için testler |

## 4. Ayrıntılar

- **RQ1 tahmin dosyası:** 12 küme × 12 model (11 + Dummy) × 32.934 çocuk ≈ 4,7 milyon satır, ~270 MB. GitHub'ın dosya sınırı 100 MB. `results/raw/EXP-RQ1-CLS-01_oof.csv` artık yalnızca tam kümedeki en iyi modelin tahminlerini tutuyor (12 × 32.934 satır). Bütün modellerinki `data/processed/EXP-RQ1-CLS-01_oof_all.csv`'ye yazılıyor. Bu klasör zaten git dışında (`.gitignore`), .gitignore'a dokunulmadı. Fold metrikleri ve tablolar eskisi gibi bütün modelleri içeriyor.
- **Halil'in doğrulaması için not:** `verify_metrics.py`, tahmin dosyasında bütün modelleri bekliyor. EXP-RQ1-CLS-01 için `--oof data/processed/EXP-RQ1-CLS-01_oof_all.csv` verilmeli. EXP-BASE-CLS-01 değişmedi (~395 bin satır, repoda kalıyor).
- **MI seçeneği:** `discrete_features` ayarı her çağıran için aynı (Extension 1'in karışık etiket referansı dahil). Kaan'ın kodunda değişiklik gerekmiyor.
- **Değişmeyenler:** ADR-003 kriteri (madde 6–8), teknikler, k = 10/25/50/100, fold kuralı, RF 500 ağaç, L1 C yolu.

## 5. Testler ve kontroller

- `ruff check .` temiz. `pytest -q`: 268 geçti.
- Yeni ve değişen testler: `discrete_features` üç seçenek ve hata (2), varsayılan 132 değişken, models.yaml'da SVM yok ve `n_jobs = -1`, 10 modelde hata mesajı "11 models", sağlık kontrolü 0,577 / 0,90, RQ1 tahmin dosyası yalnızca en iyi model ve `oof_all` bütün modeller, şekil başlıklarında gerçek değişken sayısı.
- Duman testi (resmi değil, sonuç saklanmadı): gerçek veriden 3000 çocukluk alt örnekle `run_selection` 11 saniyede bitti, 132 değişken ayrık, kayıt 2775 satır. Sınıflandırma çalıştırılmadı.

## 6. Sonraki adımlar

- Push, Actions yeşil, gruba haber.
- EXP-RQ1-SEL-01 (Osman 3). Bitince "SEÇİM HAZIR".
- Yarın: EXP-BASE-CLS-01, EXP-RQ1-CLS-01, şekiller, results_classification.md, README, ADR-005, run_all.py.
