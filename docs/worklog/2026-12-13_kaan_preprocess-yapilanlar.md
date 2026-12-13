# Çalışma Raporu — Kaan (K1 + K4) — 13 Aralık 2026 — Ön işleme ve kümeleme kararları

## 1. Özet

Fold içi ön işleme hattı (`src/common/preprocess.py`) yazıldı ve gerçek veri ile gerçek fold'larda test edildi. Hat eksikleri yalnızca eğitim satırlarından öğrendiği değerlerle dolduruyor, veriyi ölçekliyor ve metin sütununu sayıya çeviriyor. 96 kodu kararı veriden kanıtla verildi (`-1` olarak kaldı). Kümelemenin karşılaştırma kriteri (ADR-004), gerçek veride hiçbir kümeleme çalıştırılmadan yazıldı. Küme profilleri ve bu kriteri hesaplayan kod (`src/clustering/profiles.py`) hazır. 43 yeni test var: 40'ı geçti, 3'ü `feature_types.csv` gelince kendiliğinden çalışacak. Tüm repoda 138 test geçti, 3 test atlandı; ruff temiz.

## 2. Bağlam

- Görev listesi (13 Aralık): `preprocess.py`, 96 kararı, ADR-004, `models_config` yolu; vakit kalırsa `clustering_design.md` ve `profiles.py`. Altısı da yapıldı.
- Önceki adımlar: özel kodlar (`4371f0e`), fold'lar (`f2f1838`), dışlama (`143d989`), kümeleme motoru (`07554f2`), Osman'ın modelleri (`e7c7746`).
- Bu işe bağlı olanlar: Osman (baseline, CV, değişken seçimi) ve Kaan (gerçek veride kümeleme).
- Gerçek deneyler için eksik olan tek girdi Halil'in `feature_types.csv` dosyası.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/common/preprocess.py` | Değişti | Ön işleme hattı |
| `src/clustering/profiles.py` | Değişti | Küme profilleri, flourishing oranları, ADR-004 karşılaştırması |
| `configs/clustering/clustering.yaml` | Değişti | `profile_top_n: 20`, `comparable_min_ari: 0.5` eklendi |
| `configs/shared/base.yaml` | Değişti | `paths.models_config` eklendi (Osman'ın isteği); diğer ayarlar aynı |
| `docs/decisions/ADR-002.md` | Değişti | 96 kararı, doldurma kuralı, gösterge sütunu kararı, metin sütunu |
| `docs/decisions/ADR-004.md` | Değişti | Küçük kümelerde kümeleme kararı ve kriteri |
| `docs/methodology/clustering_design.md` | Değişti | Kümeleme tasarımı |
| `tests/unit/test_preprocess.py` | Yeni | 17 test |
| `tests/integration/test_preprocess_folds.py` | Yeni | 13 test, gerçek veri ve gerçek fold'lar (TI-01) |
| `tests/validation/test_feature_types.py` | Yeni | 3 test, dosya gelene kadar atlanır |
| `tests/unit/test_profiles.py` | Yeni | 10 test |
| `docs/worklog/2026-12-13_kaan_preprocess-yapilanlar.md` | Yeni | Bu rapor |
| `docs/ai_usage_log.md` | Değişti | Bu adımın AI kaydı |

## 4. Kodlar

### 4.1 Ön işleme nasıl kullanılır

```python
from src.common.preprocess import prepare_features, preprocessor_for

X, y = prepare_features(load_raw(cfg), cfg)      # 778 sütun, eksikler hâlâ NaN
prep = preprocessor_for(X.columns, cfg)          # seçilen değişken listesiyle de çalışır
prep.fit(X.loc[egitim])                          # yalnızca eğitim satırları
prep.transform(X.loc[test])                      # eksiksiz, ölçeklenmiş, sütun adları korunur
```

Fold'lar `child_id` ile eşleştirilir: `raw["child_id"].map(load_folds(cfg).set_index("child_id")["fold"])`.

### 4.2 `preprocess.py`

| Fonksiyon | Ne yapar |
|---|---|
| `text_columns_to_numeric(df, cfg)` | Metin sütununu sayıya çevirir: boş hücre NaN, "90" metni 90 olur. Sayı olmayan bir metin varsa hata verir. |
| `prepare_features(raw, cfg)` | Metin dönüşümü, özel kod eşleme, dışlama. Veriden hiçbir şey öğrenmez, bu yüzden tüm satırlarda bir kez çalıştırılabilir. |
| `load_feature_types(cfg)` | `feature_types.csv`'yi okur ve doğrular (boş hücre, tekrar, bilinmeyen tür). |
| `build_preprocessor(continuous, categorical, cfg)` | Doldurma ve ölçekleme hattını kurar. |
| `preprocessor_for(columns, cfg)` | Aynı hattı `feature_types.csv`'ye göre kurar. Türü olmayan değişken varsa hata verir. |
| `ApplicableValueImputer` | Doldurma değerini yalnızca gerçek cevaplardan hesaplar. |

**Tasarım kararları**

- **Doldurmada `-1` sayılmaz.** 186 sütunda en sık değer `-1`. Düz yöntem 1605 gerçek eksik cevabı "uygulanamaz" diye doldururdu. Örnek: BREASTFEDEND_MO_S'de medyan `-1` yerine 6 ay çıkıyor.
- **Bir değişken = bir sütun.** Gösterge sütunu eklenmez; RQ1'deki "k değişken" ve Extension 1'deki liste karşılaştırması bozulmaz (ADR-002).
- **Sütun adları korunur.** Değişken seçimi ve profiller adlarla çalışabilir. Çıktıda sürekli sütunlar önce gelir.

### 4.3 `profiles.py`

| Fonksiyon | Ne yapar |
|---|---|
| `standardized_means`, `cluster_profiles` | Her kümenin genel ortalamadan kaç standart sapma uzakta olduğunu ve en ayırt edici 20 değişkeni verir. |
| `flourishing_by_cluster` | Kümeler oluştuktan sonra flourishing oranını hesaplar. |
| `match_clusters` | İki kümelemeyi en çok ortak çocuğa göre bire bir eşleştirir. |
| `compare_clusterings` | ADR-004 kriteri: ARI ≥ 0,5 ve oran sıralamasının korunması. Küme sayıları farklıysa yalnızca ARI verir. |

### 4.4 96 kodu kararı

Census belgesinde 96 = "Suppressed for confidentiality". Ham veride 14 sütundaki 6543 hücrenin 4'ü dışında hepsi bir kurala bağlı çıktı (ay/hafta/gün ayrıntısının verilmemesi, eyalet, 0–2 yaş, sorulmayan takip sorusu). NaN yapılsaydı üç sütun %60'ın üzerinde eksik kalır ve olmayan bilgi uydurulurdu. Bu yüzden `-1` kaldı. Tablo ADR-002'de.

## 5. Testler

| # | Test | Neyi kontrol ediyor | Sonuç |
|---|---|---|---|
| 1 | test_median_ignores_not_applicable | Medyan yalnızca gerçek cevaplardan | passed |
| 2 | test_most_frequent_ignores_not_applicable | En sık değer yalnızca gerçek cevaplardan | passed |
| 3 | test_not_applicable_cells_are_kept | `-1` hücreleri değişmiyor | passed |
| 4 | test_column_without_real_answers_gets_not_applicable | Hiç cevap olmayan sütun çökmüyor | passed |
| 5 | test_unknown_strategy_rejected | Geçersiz yöntem reddediliyor | passed |
| 6 | test_text_column_becomes_numeric | "2", " ", "90" doğru çevriliyor, girdi değişmiyor | passed |
| 7 | test_text_column_with_words_rejected | Sayı olmayan metin hata veriyor | passed |
| 8 | test_preprocessor_fills_scales_and_keeps_names | Eksik yok, ortalama 0, sapma 1, adlar aynı | passed |
| 9 | test_one_column_type_is_enough | Yalnızca bir tür varken de çalışıyor | passed |
| 10 | test_column_under_both_types_rejected | İki türde birden sütun reddediliyor | passed |
| 11 | test_works_inside_a_cloned_model_pipeline | Modelle aynı hatta, kopyalanınca da çalışıyor | passed |
| 12 | test_types_file_drives_the_preprocessor | Türler dosyadan geliyor, BOM sorun olmuyor | passed |
| 13 | test_feature_without_type_rejected | Türü olmayan değişken hata veriyor | passed |
| 14–17 | test_bad_types_file_rejected (4 durum) | Eksik sütun, boş hücre, tekrar, bilinmeyen tür | passed |
| 18 | test_features_are_numeric_and_complete | Gerçek veri (1978, 778), hepsi sayısal | passed |
| 19–23 | test_medians_come_from_training_rows_only (5 fold) | TI-01: medyanlar yalnızca eğitim satırlarının | passed |
| 24 | test_changing_test_rows_does_not_change_training_features | Test satırları bozulunca eğitim satırları değişmiyor | passed |
| 25 | test_transform_does_not_relearn | Test verisini dönüştürmek öğrenileni değiştirmiyor | passed |
| 26–30 | test_transformed_folds_have_no_missing_values (5 fold) | Her test fold'u eksiksiz, 778 sütun | passed |
| 31–33 | test_feature_types.py (3 test) | 778 değişkenin hepsinin türü var; muaf sütunlar sürekli; gerçek veri işlenebiliyor | dosya bekleniyor |
| 34–43 | test_profiles.py (10 test) | Elle hesaplanan ortalama ve oranlar, eşleştirme, ADR-004 kriterinin her iki koşulu, farklı küme sayısı, ayar değerleri | passed |

31–33 numaralı testler boşa yazılmasın diye geçici bir tür dosyasıyla (repoya girmedi) denendi: üçü de geçti ve 5 satırı eksik dosyayı yakaladı.

## 6. Doğrulama çıktıları

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!

$ .venv\Scripts\python -m pytest -q
138 passed, 3 skipped in 16.74s
```

Gerçek veride `prepare_features` çıktısı:

```text
X (1978, 778) | NaN hücre: 13492 | NaN içeren sütun: 684 | -1 hücre: 328702
nomObesity6to17_23: {2: 1062, -1: 542, 1: 300, NaN: 74}
```

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Geçerli değişken | 778 | 778 | Evet |
| Ön işleme sonrası eksik | 0 | 0 (5 fold'un hepsinde) | Evet |
| Medyanların kaynağı | Yalnızca eğitim satırları | Yalnızca eğitim satırları | Evet |
| Metin sütunu | 542 `-1`, 74 eksik | 542 `-1`, 74 eksik | Evet |
| ADR-004 sonuçlardan önce | Gerçek kümeleme sonucu yok | Yok; gerçek veride kümeleme çalıştırılmadı | Evet |
| 96 kararının Sude'ye bağlı olması | CAHMI kod kitabı gerekli | Cevap ham veriden bulundu | Hayır (bekleme kalktı) |

## 8. Varsayımlar ve sınırlamalar

- **Gerçek tür dosyası henüz yok.** Entegrasyon testi, 10'dan fazla farklı değeri olan sütunları geçici olarak sürekli sayıyor. Sızıntı kontrolü türe bağlı değil; gerçek dosya gelince yalnızca doldurma yöntemi değişir.
- **`-1` sayı olarak kalıyor.** Doğrusal ve mesafe tabanlı modellerde sınırlılık (ADR-002).
- **Kategorikler sayı olarak ölçekleniyor.** Plandaki yöntem bu; one-hot yapılmıyor, çünkü değişken sayısı artar.
- **ADR-004'teki üç ayrıntı planda yoktu:** küme eşleştirme yöntemi, ana varyant ve öne çıkan algoritmanın seçimi. ADR'de açıkça belirtildi.
- **Kümeler yaş formunu yansıtabilir.** Kontrolü `clustering_design.md`'ye yazıldı.

## 9. Açık konular ve sonraki adımlar

- **Halil:** `feature_types.csv`. Push edildiğinde 3 test otomatik çalışır; dosya eksikse CI kırmızı olur ve hangi sütunların eksik olduğunu yazar.
- **Osman:** CV'de geçici ön işleme yerine `prepare_features` ve `preprocessor_for` kullanılabilir. `models_config` artık `base.yaml`'da.
- **Osman:** ADR-003, gerçek sınıflandırma sonuçlarından önce.
- **Kaan:** tam kümede kümeleme (tür dosyası gelince), ardından `consensus.py` ve `stability.py` (Osman'ın seçim kaydı gelince).
- **Sude:** 96 için CAHMI kod kitabı artık engel değil; bulunursa ADR-002 doğrulanır.

## 10. Nasıl tekrar üretilir

```powershell
py -3.11 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m pytest -q
```

Beklenen: ruff "All checks passed!"; `feature_types.csv` yokken "138 passed, 3 skipped".

## 11. AI kullanımı

Kod, testler, ADR metinleri ve bu rapor Claude Code ile taslak olarak hazırlandı. Rapordaki sayılar bu oturumda çalıştırılan komutların çıktılarından alındı.

Kaan'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest çıktısı (138 passed, 3 skipped)
- [x] ADR-002'deki 96 kararı
- [x] ADR-004'teki kriter

## 12. Commit bilgisi

Commit: `d57cc234a8316b75ad3c7294f614dffe358cad60` (kısa: `d57cc23`), "feat: fold-wise preprocessing, cluster profiles, ADR-004 and code 96 decision", 13 Aralık 2026 14:01, `main`'e push edildi. Bu commit, bu rapordaki 13 dosyanın hepsini içerir.
