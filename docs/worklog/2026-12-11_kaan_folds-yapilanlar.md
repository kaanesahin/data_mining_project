# Çalışma Raporu — Kaan (K1) — 11 Aralık 2026 — Sabit fold'lar

## 1. Özet

Bu adımda sınıflandırma deneylerinin kullanacağı sabit, katmanlı 5 fold'luk atama üretildi. `src/common/folds.py` yazıldı; `data/metadata/folds.csv` seed 42 ile bir kez oluşturuldu ve üzerine yanlışlıkla yazılması engellendi. Her fold'da hedef oranı 0,4608 ile 0,4633 arasında; plandaki 0,462 ± 0,01 hedefini karşılıyor. 17 yeni test yazıldı; ruff temiz, önceki adımla birlikte 46 testin 46'sı geçti.

## 2. Bağlam

- Proje kapsamı RQ1 + Extension 1. Sınıflandırma sonuçları 5 fold'luk çapraz doğrulamayla ölçülecek; tüm deneyler aynı fold'ları kullanmalı.
- K1 (Kaan) fold'lardan sorumlu. K2 (Osman), `cv_runner.py` için bu dosyayı bekliyor (ekip notu, 10 Aralık).
- Önceki adımda veri yükleme ve özel kod eşlemesi yazıldı (commit `4371f0e`, hash kaydı `bc4fba6`). Bu adım `load_raw` ve `base.yaml`'daki `seed: 42`, `n_folds: 5`, `paths.folds` ayarlarını kullanıyor; base.yaml'a yeni anahtar eklenmedi.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/common/folds.py` | Değişti | `make_folds`, `write_folds`, `load_folds`, `fold_summary`; `python -m src.common.folds` ile bir kez üretim |
| `data/metadata/folds.csv` | Yeni | Dondurulmuş fold ataması: `child_id`, `fold` (0–4), 1978 satır |
| `.gitattributes` | Değişti | `folds.csv` satır sonları korunur; SHA256 her platformda aynı kalır |
| `tests/unit/test_folds.py` | Yeni | Sentetik veriyle 13 birim testi (TU-04) |
| `tests/validation/test_folds_csv.py` | Yeni | Gerçek `folds.csv` üzerinde 4 doğrulama testi |
| `docs/worklog/2026-12-11_kaan_folds-yapilanlar.md` | Yeni | Bu çalışma raporu |
| `docs/ai_usage_log.md` | Değişti | Bu adımın AI kullanım kaydı |

## 4. Kodlar

### 4.1 `make_folds(df: pd.DataFrame, cfg: dict) -> pd.DataFrame`

- **Amaç:** Her çocuğu hedefe göre katmanlı olarak tam bir fold'a atamak.
- **Girdi:** `df` (kimlik ve hedef sütunlu tablo, genellikle `load_raw` çıktısı); `cfg` (`id_column`, `target`, `seed`, `n_folds`).
- **Çıktı:** İki sütun: `child_id` ve `fold` (0–4). Her çocuk için bir satır, `child_id`'ye göre sıralı.
- **Hata durumları:** `ValueError`: kimlik veya hedef sütunu yoksa, kimlik tekrar ediyorsa, hedefte eksik değer varsa, bir sınıfta `n_folds`'tan az satır varsa.
- **Kim kullanacak:** `write_folds`; doğrulama testi (dosyanın yeniden üretimle aynı olduğunu kontrol eder).
- **Tasarım kararları:**
  - scikit-learn `StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=seed)` kullanılır; her fold'da sınıf oranı genel orana yakın kalır.
  - Satırlar bölmeden önce `child_id`'ye göre sıralanır. Böylece sonuç, tablonun satır sırasından etkilenmez.
  - Fold numaraları 0'dan başlar (0–4), scikit-learn ile aynı.
  - Yalnızca kimlik ve hedef kullanılır. Özel kod eşlemesi ve dışlama fold'ları etkilemez, çünkü satır çıkarılmıyor.
  - Fold'lar ön işlemeden önce sabitlenir. Doldurma, ölçekleme ve değişken seçimi her fold'un yalnızca eğitim satırlarıyla yapılacak (sızıntı önlemi).

### 4.2 `write_folds(cfg: dict | None = None, overwrite: bool = False) -> pd.DataFrame`

- **Amaç:** `data/metadata/folds.csv`'yi doğrulanmış ham veriden bir kez üretmek.
- **Girdi:** `cfg` (None ise `load_config()`); `overwrite` (var olan dosyanın üzerine yazılsın mı).
- **Çıktı:** Yazılan fold tablosu.
- **Hata durumları:** Dosya zaten varsa ve `overwrite=False` ise `FileExistsError`. Ham veri doğrulanamazsa ya da fold üretilemezse `ValueError`.
- **Kim kullanacak:** Yalnızca K1, bir kez (`python -m src.common.folds`).
- **Tasarım kararları:**
  - Plana göre fold'lar oluşturulduğu anda donar. Var olan dosya bu yüzden varsayılan olarak hiç değiştirilmez; değiştirmek için ADR ve ekip onayı gerekir.
  - Dosya her platformda `\n` satır sonuyla yazılır. `.gitattributes`'taki `data/metadata/folds.csv -text` kuralı git'in dönüştürmesini engeller. Böylece registry'deki `folds_sha256` Windows'ta ve Linux'ta aynı olur.
  - Ayrı bir script eklenmedi. Üretim bir kerelik olduğu için modül doğrudan `python -m src.common.folds` ile çalıştırılıyor.

### 4.3 `load_folds(cfg: dict | None = None) -> pd.DataFrame`

- **Amaç:** Dondurulmuş fold dosyasını okuyup kontrol etmek.
- **Girdi:** `cfg` (None ise `load_config()`).
- **Çıktı:** `child_id` ve `fold` sütunları, ham verideki her çocuk için bir satır.
- **Hata durumları:** Dosya yoksa `FileNotFoundError`. `ValueError`:
  - sütunlar `child_id, fold` değilse,
  - eksik değer varsa,
  - bir çocuk birden fazla kez geçiyorsa,
  - fold numarası tam sayı değilse ya da 0–4 dışındaysa,
  - satır sayısı `raw_shape.rows` (1978) değilse.
- **Kim kullanacak:** K2 (Osman), `cv_runner.py`; fold kullanan diğer tüm kodlar.
- **Tasarım kararları:** Fold'lar veriye `child_id` ile birleştirilmeli, satır sırasına güvenilmemeli. Ham veriyi yeniden yüklemeden hızlı kontrol yapar.

### 4.4 `fold_summary(folds: pd.DataFrame, df: pd.DataFrame, cfg: dict) -> pd.DataFrame`

- **Amaç:** Her fold'daki satır sayısını ve hedef oranını göstermek.
- **Girdi:** `folds` (make_folds/load_folds çıktısı); `df` (kimlik ve hedef sütunlu tablo); `cfg`.
- **Çıktı:** `fold`, `n`, `n_positive`, `positive_rate` sütunları.
- **Hata durumları:** Kimlik eşleşmesi bire bir değilse pandas `MergeError`.
- **Kim kullanacak:** Testler; K3 (Data bölümü ve Method'daki fold tablosu).

## 5. Testler

| # | Test dosyası | Test adı | Neyi kontrol ediyor | Neden önemli | Beklenen sonuç | Gerçek sonuç |
|---|---|---|---|---|---|---|
| 1 | tests/unit/test_folds.py | test_every_child_in_exactly_one_fold | Sütunlar, satır sayısı, her kimlik bir kez, fold numaraları 0–4 | TU-04: her çocuk tam bir fold'da | 1000 satır, benzersiz kimlik, fold 0–4 | passed |
| 2 | tests/unit/test_folds.py | test_folds_are_stratified_and_balanced | Fold başına hedef oranı genel orana ±0,01; fold boyut farkı en fazla 1 | TU-04: katmanlama çalışıyor | En büyük sapma ≤ 0,01; boyut farkı ≤ 1 | passed |
| 3 | tests/unit/test_folds.py | test_same_seed_gives_same_folds | Aynı seed ile iki çalıştırma aynı mı | Tekrar üretilebilirlik | Aynı tablo | passed |
| 4 | tests/unit/test_folds.py | test_different_seed_gives_different_folds | Seed değişince fold'lar değişiyor mu | Seed'in gerçekten kullanıldığını gösterir | Farklı atama | passed |
| 5 | tests/unit/test_folds.py | test_row_order_does_not_change_folds | Satırlar karıştırılınca sonuç aynı mı | Sonuç tablo sırasına bağlı olmamalı | Aynı tablo | passed |
| 6 | tests/unit/test_folds.py | test_input_frame_not_modified | Girdi tablosu değişmiyor mu | Yan etki yok | assert_frame_equal geçer | passed |
| 7 | tests/unit/test_folds.py | test_make_folds_rejects_duplicate_ids | Tekrarlanan kimlikte hata | Aynı çocuk iki fold'a düşmemeli | ValueError | passed |
| 8 | tests/unit/test_folds.py | test_make_folds_rejects_missing_target | Hedef sütunu yoksa hata | Katmanlama hedefe dayanır | ValueError | passed |
| 9 | tests/unit/test_folds.py | test_write_then_load_round_trip | Yazılan dosya okununca aynı tablo mu | Kayıt ve okuma tutarlı | Aynı tablo | passed |
| 10 | tests/unit/test_folds.py | test_write_folds_refuses_to_overwrite | Var olan dosyanın üzerine yazma reddediliyor mu; overwrite=True ile yazılabiliyor mu | Dondurulmuş fold'lar kazara değişmemeli | FileExistsError ("frozen") | passed |
| 11 | tests/unit/test_folds.py | test_written_file_uses_lf_line_endings | Dosyada `\r` yok mu | SHA256 her platformda aynı olmalı | CR yok | passed |
| 12 | tests/unit/test_folds.py | test_load_folds_rejects_bad_fold_number | Fold numarası 5 olunca hata | Bozuk dosya fark edilmeli | ValueError ("Fold numbers") | passed |
| 13 | tests/unit/test_folds.py | test_load_folds_rejects_wrong_row_count | Satır sayısı config'le uyuşmazsa hata | Eksik ya da fazla çocuk fark edilmeli | ValueError ("rows") | passed |
| 14 | tests/validation/test_folds_csv.py | test_folds_cover_every_child_once | Gerçek dosyada 1978 satır, kimlikler ham veriyle aynı, fold 0–4 | TU-04 gerçek veride | Hepsi sağlanır | passed |
| 15 | tests/validation/test_folds_csv.py | test_frozen_file_matches_regeneration | Dosya, seed 42 ile yeniden üretilen fold'larla aynı mı | Dosya gerçekten tanımlanan yöntemle üretildi; kütüphane sürümü değişirse fark edilir | Aynı tablo | passed |
| 16 | tests/validation/test_folds_csv.py | test_fold_class_balance | Her fold'da hedef oranı 0,462 ± 0,01; boyutlar 395/396 | Plandaki TU-04 eşiği | Hepsi eşik içinde; [395, 395, 396, 396, 396] | passed |
| 17 | tests/validation/test_folds_csv.py | test_folds_file_uses_lf_line_endings | Gerçek dosyada `\r` yok mu | Platformlar arası aynı SHA256 | CR yok | passed |

## 6. Doğrulama çıktıları

Ortam: Python 3.11.9 (.venv), pandas 3.1.2, numpy 2.4.6, scikit-learn 1.9.1, pytest 9.2.0, ruff 0.17.7.

**ruff**

```text
$ .venv\Scripts\python -m ruff check src/common tests
All checks passed!
```

`ruff format --check --line-length 100` yeni üç dosya için temiz ("3 files already formatted").

**pytest**

```text
$ .venv\Scripts\python -m pytest tests/unit/test_folds.py -v
...
============================= 13 passed in 14.43s =============================

$ .venv\Scripts\python -m pytest tests/unit tests/validation -v
...
============================= 46 passed in 6.38s ==============================
```

46 testin 29'u önceki adımdan (io, codes, ham veri), 17'si bu adımdan.

**folds.csv üretimi**

```text
$ .venv\Scripts\python -m src.common.folds
Wrote data/metadata/folds.csv: 1978 rows, 5 folds.
 fold   n  n_positive  positive_rate
    0 396         183       0.462121
    1 396         183       0.462121
    2 396         183       0.462121
    3 395         182       0.460759
    4 395         183       0.463291
```

- Genel hedef oranı: 914 / 1978 = 0,4621.
- Dosya: 1979 satır (başlık dahil), satır sonlarında `\r` yok.
- `git check-attr text`: `unset`, yani git satır sonlarını dönüştürmüyor.
- SHA256: `837e9aac67f49ff8186d821abfec37177ed5a745413c40769c4d85854206f5db`

**Dondurma koruması** (aynı komutun ikinci çalıştırması)

```text
FileExistsError: data\metadata\folds.csv already exists. Folds are frozen once created; changing them needs an ADR and team approval (then call write_folds with overwrite=True).
```

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Fold sayısı | 5 (base.yaml `n_folds`) | 5 (0–4) | Evet |
| Her çocuk tam bir fold'da | 1978 benzersiz kimlik, ham veriyle aynı | 1978 benzersiz kimlik, ham veriyle aynı | Evet |
| Fold başına hedef oranı | 0,462 ± 0,01 | 0,4608 – 0,4633 | Evet |
| Fold boyutları | Dengeli (fark ≤ 1) | 396, 396, 396, 395, 395 | Evet |
| Aynı seed → aynı fold'lar | Aynı | Aynı | Evet |
| Farklı seed → farklı fold'lar | Farklı | Farklı | Evet |
| Dosya = seed 42 ile yeniden üretim | Aynı | Aynı | Evet |
| Satır sonu | Yalnızca `\n` | Yalnızca `\n` | Evet |
| Dondurma | İkinci yazma reddedilir | FileExistsError | Evet |

## 8. Varsayımlar ve sınırlamalar

- **Katmanlama yalnızca hedefe göre:** Yaş, eyalet gibi başka değişkenlere göre katmanlama yapılmadı; plan yalnızca hedefe göre katmanlama istiyor.
- **Tekrar üretilebilirlik kütüphane sürümüne bağlı:** Aynı seed'in aynı fold'ları vermesi scikit-learn 1.9.1 ve numpy 2.4.6 ile doğrulandı (requirements.txt'te sabit). Sürüm değişirse 15 numaralı test bunu fark eder. Dosya donmuş olduğu için deneyler etkilenmez.
- **Fold'lar tüm 1978 çocuk üzerinden:** Dışlama sütunları çıkarır, satır çıkarmaz; bu yüzden fold'lar dışlama kararından etkilenmez.
- **Fold numaraları 0–4:** Raporda ya da sunumda "Fold 1–5" yazılacaksa numaralara 1 eklenmeli.
- **Testler `python -m pytest` ile çalışmalı:** `pyproject.toml`'da pytest `pythonpath` ayarı hâlâ yok (K2).
- **Kümeleme bu fold'ları kullanmıyor:** Planda kümeleme tüm veri üzerinde yapılıyor.

## 9. Açık konular ve sonraki adımlar

- **K2 (Osman):** `cv_runner.py`'de fold'lar `load_folds(cfg)` ile okunmalı ve veriye `child_id` ile birleştirilmeli. Registry'deki `folds_sha256` için yukarıdaki SHA256 beklenir.
- **K2 (Osman):** `pyproject.toml` (`pythonpath`, `testpaths`, `line-length = 100`) ve CI hâlâ yok. Gelince bu 17 test de her push'ta otomatik koşacak.
- **K1 (Kaan):** `exclusion.py` ve `exclusion_table.csv`, K3'ün `leakage_scan.csv`'sinden sonra.
- **K1 (Kaan):** `preprocess.py`, K3'ün `feature_types.csv`'sinden sonra; doldurma ve ölçekleme her fold'un eğitim satırlarıyla.
- **Fold'ları değiştirmek:** Ancak ADR ve ekip onayıyla, `write_folds(cfg, overwrite=True)` kullanılarak. Değişirse tüm deneyler yeniden koşulmalı.
- Bu adımda yeni bir sorun bulunmadı.

## 10. Nasıl tekrar üretilir

Temiz bir klondan, repo kökünde:

```powershell
git clone https://github.com/kaanesahin/data_mining_project.git
cd data_mining_project
py -3.11 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m ruff check src/common tests
.venv\Scripts\python -m pytest tests/unit tests/validation -v
```

Beklenen: ruff "All checks passed!", pytest "46 passed". `folds.csv` repoda olduğu için yeniden üretilmez. Doğruluğunu 15 numaralı test, yeniden üretip karşılaştırarak kontrol eder.

## 11. AI kullanımı

Bu adımdaki kod (`folds.py`), testler, `.gitattributes` satırı ve bu rapor Claude Code ile taslak olarak hazırlandı; Kaan tarafından incelendi ve çalıştırıldı. Rapordaki tüm sayılar Claude Code oturumunda çalıştırılan komutların gerçek çıktılarından alındı.

Kaan'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest çıktısı (46 passed)
- [x] Fold tablosu (hedef oranları 0,4608–0,4633; boyutlar 395/396)
- [x] `folds.csv` SHA256 değeri
- [x] Dondurma koruması (ikinci üretim denemesi reddedildi)

## 12. Commit bilgisi

Commit: `f2f183849f34e880251a2cb121051d056b9c42f7` (kısa: `f2f1838`), "feat: fixed stratified 5-fold assignment (folds.csv) and tests", 11 Aralık 2026 14:54, `main`'e push edildi. Bu commit, bu rapordaki 7 dosyanın hepsini içerir.
