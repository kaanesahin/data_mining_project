# Çalışma Raporu — Kaan (K1 + K4) — 17 Aralık 2026 — Yeni veriye geçiş

## 1. Özet

Proje yeni veri dosyasına geçti: `nsch_2023_ml_ready_strict.csv`, 32.934 çocuk ve 155 sütun. Eski veriyle yapılan çalışmalar `archive/v1_1978x811` klasörüne taşındı. Ayarlar, veri sürümü, fold'lar, dışlama tablosu ve değişken türleri yeniden oluşturuldu: 23 sütun dışlandı, 132 geçerli değişken kaldı. Kümeleme kodu yeni veriye uyarlandı ve Ward'ın süresi kısaltıldı. Tüm repoda 264 test geçti; 2 test Osman'ın dosyasında, onun bu akşamki işinde düzelecek. Yeni veriyle henüz hiçbir gerçek deney çalıştırılmadı.

## 2. Bağlam

- Öğretim elemanı yeni dosyayı 16 Aralık'ta paylaştı, 17 Aralık'ta gereksiz değişkenlerin çıkarıldığını ve değişken seçiminin bu dosya üzerinden yapılabileceğini yazdı.
- Görev listesi (17 Aralık): Kaan 1 (arşiv), Kaan 2 (veri katmanı), Kaan 3 (kümeleme kodu). Üçü de yapıldı.
- Bu işe bağlı olanlar: Osman (bütün deneyler), Halil (veri profili, sızıntı taraması, Data.xlsx), Kaan (kümeleme ve Extension 1).

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `archive/v1_1978x811/` | Yeni | 48 eski dosya ve neden arşivlendiğini anlatan README |
| `data/raw/nsch_2023_ml_ready_strict.csv` | Yeni | Yeni ham veri, bayt bayt korunur |
| `configs/shared/base.yaml` | Değişti | Dosya yolu, boyut, boş muafiyet listesi |
| `data/metadata/dataset_version.md` | Değişti | Sürüm 2: kaynak, boyut, SHA256 |
| `data/metadata/folds.csv` | Değişti | 32.934 çocuk için yeni 5 fold (seed 42) |
| `data/metadata/exclusion_table.csv` | Değişti | 23 sütun |
| `data/metadata/feature_types.csv` | Değişti | 132 değişken; `ASDDrType_23` eklendi |
| `src/common/exclusion.py` | Değişti | `duplicate` kategorisi |
| `src/clustering/runner.py` | Değişti | Ward ağacı bir kez kuruluyor |
| `src/clustering/experiments.py`, `scripts/run_baseline.py` | Değişti | Yaş formu kısmı ve EXP-BASE-CLU-02 çıkarıldı |
| `configs/clustering/clustering.yaml`, `configs/extension1/e1.yaml`, `scripts/run_e1.py` | Değişti | Ayar ve süre notları |
| `docs/decisions/ADR-002.md`, `docs/decisions/ADR-004.md`, `docs/methodology/clustering_design.md` | Değişti | Veri sürümü 2 kararları |
| `tests/` (9 dosya) | Değişti | Yeni sayılar ve yeni kontroller |
| `experiments/registry.csv` | Değişti | Boş başlıyor; eski satırlar arşivde |
| `results/`, `docs/validation/`, `data_profile.csv`, `exempt_columns_check.csv` | Taşındı | Arşivde |
| `.gitattributes` | Değişti | Arşiv dosyaları da bayt bayt korunur |
| `docs/worklog/2026-12-17_kaan_veri-surumu-2-yapilanlar.md`, `docs/ai_usage_log.md` | Yeni/Değişti | Bu rapor ve AI kaydı |

## 4. Yapılanlar

### 4.1 Arşiv

48 dosyanın hepsi git'teki hâliyle birebir aynı (SHA256 ile karşılaştırıldı). Eski ham veri `data/raw` içinde duruyor. Deney numaraları aynı kalıyor; hangi veriye ait oldukları kayıttaki `dataset_sha256` sütunundan anlaşılır.

**Neden eski sonuçlar kullanılmayacak:** Örnek ağırlığı, tabaka ve eyalet koduyla iki dosyada birebir eşleşen 1263 çocuğun bütün ortak değişkenleri aynı, hedefleri ise yalnızca %54,6 oranında aynı. Şansla %53,1 beklenirdi. Yeni hedef bu çocuklarda dayandığı dört soruyla tam uyumlu, eskisi değil.

### 4.2 Veri katmanı

| Ölçü | Sürüm 1 | Sürüm 2 |
|---|---|---|
| Çocuk × sütun | 1978 × 811 | 32.934 × 155 |
| Dışlanan / geçerli | 33 / 778 | 23 / 132 |
| Sürekli / kategorik | 48 / 730 | 11 / 121 |
| Hedef 0 / 1 | 1064 / 914 | 13.944 / 18.990 |
| Eksik hücre (geçerli değişkenlerde) | 13.492 | 40.905 |

- **18 kopya sütun çıkarıldı.** Her biri, dosyada kendisinden önce gelen bir sütunla bütün çocuklarda aynı.
- **`ASDDrType_23` geri alındı.** Sürüm 1'de hedefi tek başına belirleyen değerleri vardı, yeni veride yok. 96 kodu tam olarak otizmi olmayan 31.242 çocuğa karşılık geliyor.
- **Muaf sütun ve metin sütunu kalmadı.** Gerçek cevapların en büyüğü 23, en küçük kod 90.

### 4.3 Kümeleme kodu

- Yaş formu sütunu yeni dosyada yok; yaş formu dağılımı ve ek analiz (EXP-BASE-CLU-02) koddan çıkarıldı.
- Ward ağacı k'ya bağlı olmadığı için bir kez kuruluyor ve k = 2–8 için kesiliyor. Yaklaşık 4,3 GB bellek gerekiyor.
- %5 küme boyutu şartı artık 1647 çocuk. Kriterler değişmedi.

## 5. Testler

| # | Test | Neyi kontrol ediyor | Sonuç |
|---|---|---|---|
| 1 | test_load_raw_shape_and_sha256_verified | Yeni dosyanın boyutu ve SHA256'sı | passed |
| 2 | test_target_counts | 18.990 / 13.944 | passed |
| 3 | test_no_exempt_column_is_needed | Gerçek cevaplar kodlarla karışamaz | passed |
| 4 | test_codes_found_in_the_features | 95: 40.760, 96: 31.242, 99: 40.905 | passed |
| 5 | test_table_has_23_rows_and_132_valid_features, test_category_counts | Dışlama tablosu | passed |
| 6 | test_duplicates_are_exact_copies_and_none_is_left | 18 kopya gerçekten aynı, geriye kopya kalmamış | passed |
| 7 | test_no_feature_value_determines_the_target | Sızıntı taraması temiz | passed |
| 8 | test_columns_named_in_project_description_are_not_features | Proje tanımındaki 8 sütun girdide yok | passed |
| 9 | test_no_type_for_a_column_that_is_not_a_feature | Tür dosyası tam 132 değişken | passed |
| 10 | test_folds_cover_every_child_once, test_fold_class_balance, test_frozen_file_matches_regeneration | Yeni fold'lar | passed |
| 11 | test_preprocess_folds.py (13 durum) | Doldurma yalnızca eğitim satırlarından, 5 fold | passed |
| 12 | test_one_ward_tree_equals_separate_ward_runs | Tek ağaç, her k için ayrı Ward ile aynı | passed |
| 13 | test_selection.py (2 test) | 730 kategorik değişken bekliyor, artık 121 | **failed, Osman'ın işinde** |

## 6. Doğrulama çıktıları

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!

$ .venv\Scripts\python -m pytest -q
2 failed, 264 passed in 33.18s
```

Fold'lar: 4 fold 6587, 1 fold 6586 çocuk; her birinde hedefi 1 olan 3798 çocuk. `folds.csv` SHA256: `6d646d3f51edeb8632c3d3eb2082adf22b6adeb28f4ed3ce7d9da4e846bb316d`.

Kümeleme deneyi (EXP-BASE-CLU-01), reponun geçici bir kopyasında ve her sütunu ayrı ayrı karıştırılmış veriyle tam boyutta denendi: 390 saniye sürdü (eski kodla 744 saniye), 5 dosya ve kayıt satırı oluştu. Gerçek sonuç görülmedi.

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Geçerli değişken | 132 | 132 | Evet |
| Ön işleme sonrası eksik | 0 | 0 | Evet |
| Arşivlenen dosyalar | Aynı | Aynı | Evet |
| Değişecek test | 22 | 22'si düzeltildi | Evet |

## 8. Varsayımlar ve sınırlamalar

- **Yaş aralığı dolaylı bilgi.** Dosyada yaş sütunu yok; 6–17 yaş, sürüm 1 ile eşleşen çocukların anket formlarından çıkarıldı.
- **Ön eleme hedefe bakılarak yapılmış olabilir.** Sütun sırası hedefle ilişkiyi izliyor; raporda sınırlılık.
- **Benzer değişkenler duruyor.** Yalnızca birebir kopyalar çıkarıldı.

## 9. Açık konular ve sonraki adımlar

- **Osman:** `test_selection.py`'deki 730 → 121, kod düzeltmeleri ve EXP-RQ1-SEL-01.
- **Sude:** `data_dictionary.csv` (132 değişken), ADR-006, `docs/special_code_validation.md`.
- **Halil:** `data_profile.csv` ve `leakage_scan.csv` yeni veriyle yeniden üretilecek; eskileri arşivde.
- **Kaan:** EXP-BASE-CLU-01, küçük kümelerde kümelemenin kodu, EXP-E1-01.

## 10. Nasıl tekrar üretilir

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m pytest -q
```

Eski hâle dönmek için: `v1-eski-veri` git etiketi.

## 11. AI kullanımı

Arşiv, veri katmanı, kod, testler ve belgeler Claude Code ile hazırlandı. Sayılar bu oturumda çalıştırılan komutların çıktılarından alındı. 18 kopya sütunun çıkarılmasına ve `ASDDrType_23`'ün geri alınmasına Kaan karar verdi.

Kaan'ın kontrol ettiği çıktılar:

- [x] pytest çıktısı (264 passed, 2 failed)
- [x] ADR-002 "Güncel karar" bölümü

## 12. Commit bilgisi

- Arşiv: `951e110`, "chore: archive all work done on the old data set (1978 x 811)", 17 Aralık 2026 22:07.
- Yeni veri: `2d947b5`, "feat: switch to data version 2 (32,934 children, 132 valid features)", 17 Aralık 2026 22:07.
- Eski hâlin etiketi: `v1-eski-veri` (`3a3f7d8`).
- Beklenen iki test hatası Osman'ın `a691f22` commit'iyle düzeldi; CI yeşil.
