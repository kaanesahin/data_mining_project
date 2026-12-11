# Çalışma Raporu — Kaan (K1) — 11 Aralık 2026

## 1. Özet

Bu adımda veri katmanının ilk parçası yazıldı: ham CSV'yi yükleyip doğrulayan `src/common/io.py` ve NSCH özel kodlarını eşleyen `src/common/codes.py`. Ham verinin SHA256 özeti ve boyutu `data/metadata/dataset_version.md` dosyasına kaydedildi; `load_raw` her yüklemede dosyanın özetini bu kayıtla karşılaştırıyor. İlk ölçümde 7 sürekli sütunda (FPL_I1–FPL_I6, BIRTHWT_OZ_S) 148 hücrenin aslında gerçek ölçüm olduğu halde kod olarak eşlendiği görüldü. Bu yüzden `base.yaml`'a muaf sütun ve kod listesi eklendi, eşleme bu listeye göre güncellendi ve karar gerekçesiyle `docs/decisions/ADR-002.md`'ye yazıldı. Son durumda üç test dosyasında 29 test var; ruff kontrolü temiz, 29 testin 29'u geçti. Gerçek veride şekil (1978 × 811), hedef dağılımı (1064 / 914) ve `child_id` tekliği beklenenle uyuştu.

## 2. Bağlam

- Proje kapsamı RQ1 + Extension 1: NSCH 2023 verisinde az sayıda değişkenle tam değişken kümesine yakın sınıflandırma ve kümeleme sonucu alınıp alınamayacağı (RQ1) ve seçilen değişkenlerin kararlılığı (Extension 1).
- K1 (veri) ortak veri katmanını hazırlıyor. Bu adımdaki fonksiyonları diğer üyeler doğrudan kullanacak:
  - K3: `scripts/profile_data.py` içinde `load_raw`, `map_special_codes`, `count_special_codes`.
  - K2 (sınıflandırma) ve K4 (kümeleme): `load_config`, `load_raw`, `map_special_codes`.
- Önceki adımda `configs/shared/base.yaml` dolduruldu ve push edildi (commit `a2732e6`, "chore: fill base config (seed, paths, special codes)"). Ardından Python 3.11 ortamı sabitlendi (commit `af1c661`, "chore: pin Python 3.11 environment").
- Bu adım bu iki commit'in üzerine kuruldu; tüm sabitler base.yaml'dan okunuyor. Bu adımda base.yaml'ın `special_codes` bölümüne iki anahtar eklendi: `exempt_columns` ve `exempt_codes` (bkz. bölüm 4.5).

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `data/metadata/dataset_version.md` | Değişti | Ham CSV'nin kaynağı, boyutu, SHA256 özeti, NSCH kökeni ve sürüm notu |
| `configs/shared/base.yaml` | Değişti | `special_codes` altına `exempt_columns` ve `exempt_codes` eklendi (gerçek değerin kodla çakıştığı sürekli sütunlar) |
| `src/common/io.py` | Değişti | `load_config`, `file_sha256`, `expected_sha256`, `load_raw`: ayar okuma, parmak izi, doğrulamalı yükleme |
| `src/common/codes.py` | Değişti | `map_special_codes`, `count_special_codes`: özel kod eşleme ve sayımı, muaf sütunlar dahil |
| `tests/unit/test_io.py` | Yeni | io.py birim testleri, yalnızca geçici dosyalarla (12 test) |
| `tests/unit/test_codes.py` | Yeni | codes.py birim testleri, elle kurulmuş küçük tablolarla (11 test) |
| `tests/validation/test_raw.py` | Yeni | Gerçek ham veri üzerinde doğrulama testleri (6 test) |
| `docs/decisions/ADR-002.md` | Değişti | Özel kod kararı: uygulanamaz → -1, gerçek eksik → NaN, hedef/kimlik hariç, muaf sütunlar; dışlama bölümü #14'e bırakıldı |
| `docs/worklog/2026-12-11_kaan_kodlar-testler-yapilanlar.md` | Yeni | Bu çalışma raporu |
| `docs/ai_usage_log.md` | Değişti | 11.12.2026 tarihli AI kullanım kaydı |

## 4. Kodlar

### 4.1 `load_config(path: str = "configs/shared/base.yaml") -> dict` (io.py)

- **Amaç:** Ortak ayar dosyasını okuyup sözlük olarak döndürmek. Seed, yollar, beklenen şekil, hedef ve kimlik sütunu ile özel kodlar yalnızca buradan gelir; kodda sabit sayı veya yol kalmaz.
- **Girdi:** `path` (str): YAML dosyasının yolu, repo köküne göre.
- **Çıktı:** `dict`: ayrıştırılmış ayarlar.
- **Hata durumları:** Dosya yoksa `FileNotFoundError`. YAML üst düzeyde bir sözlük değilse `TypeError` (ruff'ın TRY004 kuralı tip hatası için `TypeError` istiyor).
- **Kim kullanacak:** Tüm script'ler ve modüller; K2, K3, K4 ve K1'in sonraki modülleri (`folds.py`, `preprocess.py`).
- **Tasarım kararları:** Dosya UTF-8 ile açılır. `yaml.safe_load` kullanılır, böylece YAML içinden Python nesnesi oluşturulamaz. Varsayılan yol görelidir, çünkü base.yaml'daki kurala göre script'ler her zaman repo kökünden çalışır.

### 4.2 `file_sha256(path: str, chunk_size: int = 1 << 20) -> str` (io.py)

- **Amaç:** Bir dosyanın SHA256 parmak izini hesaplamak. Ham verinin hiç değişmediğini kanıtlamak için kullanılır (TV-01).
- **Girdi:** `path` (str): dosya; `chunk_size` (int): her adımda okunan bayt sayısı (1 MiB).
- **Çıktı:** `str`: 64 karakterlik küçük harfli onaltılık özet.
- **Hata durumları:** `chunk_size` sıfır veya negatifse `ValueError` (sıfır baytlık okuma sessizce boş içeriğin özetini döndürürdü). Dosya yoksa `FileNotFoundError`.
- **Kim kullanacak:** `load_raw`; K1 (veri sürümü kaydı); ileride `registry.py` (K2, `dataset_sha256` sütunu).
- **Tasarım kararları:** Dosya ikili modda parça parça okunur; büyük dosyalar belleğe tek seferde yüklenmez ve satır sonu dönüşümü olmaz.

### 4.3 `expected_sha256(version_md_path: str) -> str | None` (io.py)

- **Amaç:** `dataset_version.md` içinde kayıtlı SHA256 özetini okumak.
- **Girdi:** `version_md_path` (str): `data/metadata/dataset_version.md` yolu.
- **Çıktı:** `"## SHA256"` başlığından sonraki ilk boş olmayan satır (boşlukları temizlenmiş) ya da `None`.
- **Hata durumları:** Hata atmaz. Dosya yoksa, başlık yoksa veya başlıktan sonra değer gelmiyorsa (dosya bitiyor ya da önce bir sonraki başlık geliyor) `None` döner.
- **Kim kullanacak:** `load_raw`, testler.
- **Tasarım kararları:** Başlıktan sonra önce başka bir başlık gelirse `None` döner; böylece boş şablonda "## NSCH kökeni" satırı yanlışlıkla özet sanılmaz. `None` döndüğünde `load_raw` SHA kontrolünü atlar; bu yüzden doğrulama testi kayıtlı özetin var olduğunu ayrıca kontrol ediyor.

### 4.4 `load_raw(cfg: dict | None = None, verify: bool = True) -> pd.DataFrame` (io.py)

- **Amaç:** Ham CSV'yi olduğu gibi yüklemek ve kullanılmadan önce doğru dosya olduğunu doğrulamak.
- **Girdi:** `cfg` (dict veya None): ayarlar; `None` ise `load_config()` çağrılır. `verify` (bool): doğrulamaların yapılıp yapılmayacağı.
- **Çıktı:** `pd.DataFrame`: ham veri, değiştirilmeden (özel kod eşlemesi yapılmaz).
- **Hata durumları:** `verify=True` iken `ValueError`: şekil `raw_shape`'ten farklıysa; hedef veya kimlik sütunu yoksa; kimlik sütununda tekrar varsa; `dataset_version.md` bir SHA256 kaydediyor ve dosyanın özeti farklıysa. CSV yoksa `FileNotFoundError`.
- **Kim kullanacak:** K3 (`profile_data.py`), K2 (sınıflandırma), K4 (kümeleme), K1 (`folds.py`).
- **Tasarım kararları:**
  - CSV `low_memory=False` ile okunur, böylece sütun tipleri parça parça tahmin edilip karışık tip uyarısı çıkmaz.
  - Özel kodlar burada eşlenmez. Ham veri ile işlenmiş veri ayrı tutulur ve profil ham kodları sayabilir.
  - Tüm beklenen değerler `cfg`'den gelir.
  - SHA kontrolü dosyanın baytları üzerinde yapılır. Repodaki `.gitattributes` (`data/raw/** -text`) satır sonlarını koruduğu için özet her platformda aynıdır.

### 4.5 `map_special_codes(df: pd.DataFrame, cfg: dict) -> pd.DataFrame` (codes.py)

- **Amaç:** NSCH özel kodlarını analizde kullanılabilir değerlere çevirmek (ADR-002).
- **Girdi:** `df` (DataFrame): genellikle `load_raw` çıktısı; `cfg` (dict): `target`, `id_column`, `special_codes` anahtarları (`exempt_columns` ve `exempt_codes` dahil).
- **Çıktı:** Aynı sütun ve indeksle yeni bir DataFrame. "Uygulanamaz" kodlar (90, 95, 96) `-1` olur, "gerçek eksik" kodlar (99, 995, 996, 999, 9990, 9999) NaN olur. Muaf sütunlarda 90, 95, 96 ve 99 değer olarak kalır. NaN alan sütunlar float tipine döner.
- **Hata durumları:** Kendisi hata atmaz; `cfg`'de gerekli anahtar yoksa `KeyError` oluşur.
- **Kim kullanacak:** K2, K4, K3 (eşleme sonrası eksik oranı), K1 (`preprocess.py`).
- **Tasarım kararları:**
  - **Değerler base.yaml'dan gelir.** Kod listesi ve muaf sütunlar değişirse tek bir yerden güncellenir.
  - **Girdi kopyalanır.** Ham veri değişmez ve aynı veriyle arka arkaya çağrılar güvenlidir; bu hem birim hem doğrulama testinde kontrol ediliyor.
  - **Hedef ve kimlik dışlanır.** `child_id` 0–1977 arasında olduğu için gerçek veride 7 kimlik değeri (90, 95, 96, 99, 995, 996, 999) kod gibi görünüyor; eşlenselerdi kimlikler bozulurdu. Hedef hiçbir zaman değiştirilmez.
  - **"Uygulanamaz" `-1`, "gerçek eksik" NaN olur.** "Uygulanamaz", sorunun o çocuğa sorulmadığı anlamına gelir; bu kendi başına bilgi taşıyan bir kategoridir. Tüm kodlar eksik sayılsaydı, kod uygulanan 808 sütunun 182'si %50'den fazla eksik olurdu (bu çalışmada ölçüldü). Bu kuralla %50'yi aşan sütun yok.
  - **Muaf sütunlar.** FPL_I1–FPL_I6 (gelirin yoksulluk sınırına oranı; kod dışı değerler 50–400) ve BIRTHWT_OZ_S (doğum ağırlığı; kod dışı değerler 72–155 ons) sütunlarında 90, 95, 96 ve 99, değer aralığının tam içinde kalıyor. Bunlar büyük olasılıkla gerçek ölçüm (ör. 96 ons = 6 libre; bu değerde 51 çocuk var). Bu sütunlarda `exempt_codes` değer olarak korunur; aralık dışındaki diğer kodlar (BIRTHWT_OZ_S'deki 9999 gibi) yine eşlenir. Liste koddan değil base.yaml'dan okunur.
  - **Eksik değer doldurma (imputation) burada yapılmaz.** Medyan veya en sık değer tüm veride hesaplanırsa test fold'unun bilgisi eğitime sızar. Doldurma `preprocess.py`'de (#15) her fold'un yalnızca eğitim satırlarıyla yapılacak (TI-01).
  - **Sayısal olmayan sütunlara dokunulmaz.** Veride tek böyle sütun `nomObesity6to17_23` (metin: "2", "90", "1", " ").
  - **Float değerler de eşlenir.** 90.0 ve 9999.0 gibi değerler `isin` ile eşleşir, mevcut NaN korunur.

### 4.6 `count_special_codes(df: pd.DataFrame, cfg: dict) -> pd.DataFrame` (codes.py)

- **Amaç:** Her sütunda her özel koddan kaç hücre olduğunu saymak. Veri profili ve ADR-002 için kanıt üretir.
- **Girdi:** `df` (DataFrame): genellikle ham veri; `cfg` (dict).
- **Çıktı:** Uzun tablo: `column`, `code`, `kind` ("not_applicable" / "true_missing"), `count`. Yalnızca `count > 0` satırları, önce sütun adına sonra koda göre sıralı. Kod yoksa bu sütunlarla boş tablo döner.
- **Hata durumları:** `cfg`'de gerekli anahtar yoksa `KeyError`.
- **Kim kullanacak:** K3 (`profile_data.py`), K1 (ADR-002 kanıtı).
- **Tasarım kararları:**
  - `map_special_codes` ile aynı sütun ve kod kümesini kullanır (ortak yardımcı `_codes_for_column`): sayısal sütunlar, hedef ve kimlik hariç; muaf sütunlarda `exempt_codes` sayılmaz. Böylece eşlemeden sonra sayım boş dönmeli; bu da iki fonksiyonun tutarlılığını test edilebilir kılıyor.
  - Metin sütunundaki "90" değerleri sayısal 90 koduna eşit olmadığı için sayılmaz (bkz. bölüm 9).

## 5. Testler

İstenen test listesine ek olarak hata durumlarını, kenar durumları ve muafiyeti kapsayan 12 test daha yazıldı: `test_io.py` içinde 2, 5 ve 8–12 numaralı satırlar; `test_codes.py` içinde 18 ve 21–23; `test_raw.py` içinde 28.

İstenen 27 numaralı testin beklentisi muafiyet kararıyla değişti. İlk hali "hedef ve kimlik dışında hiçbir sütunda kod kalmaz" diyordu ve 26/26 geçmişti. Muaf sütunlarda 90/95/96/99 bilerek değer olarak kaldığı için test artık şunu kontrol ediyor: muaf olmayan sütunlarda hiç kod kalmıyor, muaf sütunlarda ise yalnızca `exempt_codes` dışındaki kodlar kalmıyor.

| # | Test dosyası | Test adı | Neyi kontrol ediyor | Neden önemli | Beklenen sonuç | Gerçek sonuç |
|---|---|---|---|---|---|---|
| 1 | tests/unit/test_io.py | test_file_sha256_matches_hashlib | Küçük geçici dosyanın özeti hashlib ile aynı mı | Ham veri parmak izinin doğru hesaplandığını gösterir (TV-01'in temeli) | hashlib özetiyle aynı | passed |
| 2 | tests/unit/test_io.py | test_file_sha256_small_chunks_give_same_digest | 7 baytlık parçalarla okumada özet değişmiyor mu | Parça parça okuma mantığındaki hatayı yakalar | Aynı özet | passed |
| 3 | tests/unit/test_io.py | test_expected_sha256_reads_digest | "## SHA256" altındaki özet okunuyor mu | load_raw'ın karşılaştıracağı değer doğru okunmalı | Yazılan özet döner | passed |
| 4 | tests/unit/test_io.py | test_expected_sha256_missing_section_returns_none | Başlık yoksa None dönüyor mu | Eksik şablonda yanlış değer okunmaz | None | passed |
| 5 | tests/unit/test_io.py | test_expected_sha256_empty_section_returns_none | Başlık var, değer yok (sonraki başlık geliyor) | Boş şablonda başka bir satır özet sanılmaz | None | passed |
| 6 | tests/unit/test_io.py | test_expected_sha256_missing_file_returns_none | Dosya yoksa None dönüyor mu | Kayıt dosyası yoksa hata yerine kontrol atlanır | None | passed |
| 7 | tests/unit/test_io.py | test_load_config_reads_real_base_yaml | Varsayılan yolla gerçek base.yaml okunuyor mu | Tüm modüllerin tek ayar kaynağı | seed 42, target "flourishing_all4" | passed |
| 8 | tests/unit/test_io.py | test_load_raw_passes_when_all_checks_match | Doğru şekil, sütun, kimlik ve SHA ile küçük CSV yükleniyor ve değerler değişmeden geliyor mu | Doğrulama geçerli veriyi reddetmemeli; kodlar load_raw'da eşlenmemeli | Şekil (3, 3), A1 = [90, 2, 9999] | passed |
| 9 | tests/unit/test_io.py | test_load_raw_rejects_wrong_shape | Yanlış şekilde ValueError | Eksik ya da fazla satır/sütunlu dosya fark edilmeden kullanılmaz | ValueError ("shape") | passed |
| 10 | tests/unit/test_io.py | test_load_raw_rejects_missing_target | Hedef sütunu yoksa ValueError | Yanlış dosyanın yüklenmesini engeller | ValueError | passed |
| 11 | tests/unit/test_io.py | test_load_raw_rejects_duplicate_ids | Tekrarlanan child_id'de ValueError | Fold ataması child_id'ye dayanır; tekrar, aynı çocuğu hem eğitimde hem testte bırakabilir | ValueError | passed |
| 12 | tests/unit/test_io.py | test_load_raw_rejects_sha256_mismatch | Kayıtlı özetle uyuşmayan dosyada ValueError | Ham veri değişirse tüm sonuçlar geçersiz olur | ValueError ("SHA256") | passed |
| 13 | tests/unit/test_codes.py | test_not_applicable_codes_become_minus_one | 90, 95, 96 → -1 | ADR-002 kuralı | -1 | passed |
| 14 | tests/unit/test_codes.py | test_true_missing_codes_become_nan | 99, 995, 996, 999, 9990, 9999 → NaN | Gerçek eksikler sonradan fold içinde doldurulabilmeli | NaN | passed |
| 15 | tests/unit/test_codes.py | test_float_codes_mapped_and_existing_nan_kept | 90.0 → -1, 9999.0 → NaN, 96.0 → -1; mevcut NaN korunur; 1.5 değişmez | Gerçek veride float sütunlar var (FWC, HEIGHT, WEIGHT) | Beklenen değerler | passed |
| 16 | tests/unit/test_codes.py | test_normal_values_unchanged | 1, 2, 5 gibi normal değerler değişmiyor mu | Eşleme yalnızca kodlara dokunmalı | Aynı değerler | passed |
| 17 | tests/unit/test_codes.py | test_target_and_id_columns_untouched | Hedefte 99, kimlikte 90/99/9999 olsa bile değişmiyor mu | Gerçek veride child_id'de 7 kod benzeri değer var | Aynı seri | passed |
| 18 | tests/unit/test_codes.py | test_non_numeric_column_unchanged | Metin sütunu ("90" dahil) değişmiyor mu | Spesifikasyon gereği; metin sütunu ön işlemede ele alınacak | Aynı seri | passed |
| 19 | tests/unit/test_codes.py | test_input_frame_not_modified | Girdi DataFrame çağrıdan sonra aynı mı | Yan etki yok; ham veri tekrar kullanılabilir | assert_frame_equal geçer | passed |
| 20 | tests/unit/test_codes.py | test_count_special_codes_counts_and_kinds | Sayım, tür ve sıralama elle hesaplanan tabloyla aynı mı | K3'ün profil tablosu buna dayanacak | 13 satırlık beklenen tablo | passed |
| 21 | tests/unit/test_codes.py | test_count_special_codes_empty_after_mapping | Eşlemeden sonra sayım boş ve sütunlar doğru mu | İki fonksiyonun tutarlılığı | Boş tablo, 4 sütun | passed |
| 22 | tests/unit/test_codes.py | test_exempt_column_keeps_real_values | Muaf sütunda 90/95/96/99 korunuyor, 9999 NaN oluyor; aynı değerler sıradan sütunda eşleniyor mu | Gerçek ölçümlerin kod sanılıp bozulmasını engeller | Muaf: [90, 95, 96, 99, NaN, 150]; sıradan: [-1, -1, -1, NaN, NaN, 150] | passed |
| 23 | tests/unit/test_codes.py | test_count_special_codes_skips_exempt_codes | Sayım muaf sütunda yalnızca 9999'u sayıyor mu | Profil sayıları eşlemeyle tutarlı kalmalı | 6 satırlık beklenen tablo | passed |
| 24 | tests/validation/test_raw.py | test_load_raw_shape_and_sha256_verified | Gerçek veri (1978, 811); kayıtlı SHA256 var ve dosyayla aynı | TV-01; doğrulamanın gerçekten SHA ile çalıştığını gösterir | (1978, 811), özetler eşit | passed |
| 25 | tests/validation/test_raw.py | test_target_counts | Hedefte 1064 sıfır, 914 bir, başka değer yok | TV-03; sınıf dengesi | {0: 1064, 1: 914} | passed |
| 26 | tests/validation/test_raw.py | test_child_id_unique | child_id benzersiz mi | TV-02; fold ataması kimliğe dayanır | True | passed |
| 27 | tests/validation/test_raw.py | test_no_special_codes_left_after_mapping | Eşlemeden sonra muaf olmayan sütunlarda hiç kod, muaf sütunlarda muaf olmayan kod kalıyor mu (güncellendi) | Eşlemenin gerçek veride tam olduğunu kanıtlar | Sayım boş; iki isin kontrolü False | passed |
| 28 | tests/validation/test_raw.py | test_exempt_columns_keep_real_values | Muaf sütunlar ham veride var mı; korunan hücre sayısı 148 mi; eşlemeden sonra aynı hücreler korunuyor mu | base.yaml'daki yazım hatası veya veri değişikliği fark edilir | 7 sütun mevcut, 148 hücre, aynı maske | passed |
| 29 | tests/validation/test_raw.py | test_mapping_does_not_change_loaded_frame | load_raw çıktısı eşlemeden sonra aynı mı | Ham verinin bütünlüğü | assert_frame_equal geçer | passed |

## 6. Doğrulama çıktıları

Ortam: Python 3.11.9 (.venv), pandas 3.1.2, numpy 2.4.6, scikit-learn 1.9.1, PyYAML 6.0.4, pytest 9.2.0, ruff 0.17.7.

**ruff**

```text
$ .venv\Scripts\python -m ruff check src/common/io.py src/common/codes.py tests
All checks passed!
```

İlk çalıştırmada ruff tek bir bulgu verdi: `src/common/io.py` içinde TRY004 ("Prefer `TypeError` exception for invalid type"). `load_config`'teki tip kontrolünün attığı hata `ValueError`'dan `TypeError`'a çevrildi. Yukarıdaki çıktı muafiyet değişikliğinden sonraki son çalıştırmadır. `ruff format --check --line-length 100` de 5 kod ve test dosyası için temiz ("5 files already formatted").

**pytest**

```text
$ .venv\Scripts\python -m pytest tests/unit/test_io.py tests/unit/test_codes.py tests/validation/test_raw.py -v
platform win32 -- Python 3.11.9, pytest-9.2.0, pluggy-1.7.0
collected 29 items
...
============================= 29 passed in 4.62s ==============================
```

Muafiyetten önceki çalıştırma: 26 test, "26 passed in 2.74s".

**Ham CSV**

- SHA256: `2d8de6763029f053e8625bbd7770e3d8a5f389bd0a58de0b87e836b1cb838448`
- Boyut: 3669985 bayt; şekil 1978 × 811.

**Gerçek veri özeti** (`load_raw` doğrulamayla, ardından `map_special_codes`)

| Ölçü | Muafiyet öncesi | Muafiyet sonrası (son durum) |
|---|---|---|
| `-1`'e eşlenen hücre | 350401 | **350288** |
| NaN'a eşlenen hücre | 13731 | **13696** |
| Toplam özel kod hücresi (1600202 özellik hücresinden) | 364132 (%22,76) | 363984 (%22,75) |
| Kod içeren sütun | 740 | 734 |
| Eşleme sonrası eksik oranı > 0 olan sütun | 716 | 710 |
| Eşleme sonrası eksik oranı > %50 olan sütun (hedef/kimlik hariç) | 0 | **0** |
| BIRTHWT_OZ_S'de NaN | 82 | 63 |

İki durum arasındaki fark tam olarak 148 hücre (113'ü `-1`, 35'i NaN) ve yalnızca 7 muaf sütunda. Bu fark, `exempt_columns` boş bırakılarak bellekte yeniden eşlenip karşılaştırılarak ölçüldü. Her iki durumda da `-1` ve NaN sayıları, `count_special_codes` ile ve eşleme öncesi/sonrası doğrudan karşılaştırmayla aynı çıktı. Ham veride önceden `-1` veya NaN olan hücre yok.

- Eşlemenin uygulandığı sayısal sütun sayısı: 808 (hedef, kimlik ve metin sütunu hariç).
- Sayısal olmayan sütunlar: `nomObesity6to17_23` (tip `str`; değerler "2": 1062, "90": 542, "1": 300, " ": 74).
- Karşılaştırma için: tüm kodlar eksik sayılsaydı %50'nin üzerinde eksik olacak sütun sayısı 182 / 808.

En yüksek eksik oranlı 10 sütun (son durum, eşlemeden sonra):

| Sütun | Eksik oranı | Eksik / toplam |
|---|---|---|
| HEIGHT | 0,3033 | 600 / 1978 |
| WEIGHT | 0,2877 | 569 / 1978 |
| A2_AGE | 0,2144 | 424 / 1978 |
| ASDAge_23 | 0,0607 | 120 / 1978 |
| BMICLASS | 0,0374 | 74 / 1978 |
| BMI4_6to17_23 | 0,0374 | 74 / 1978 |
| BMI3_6to17_23 | 0,0374 | 74 / 1978 |
| ActiveWork_23 | 0,0369 | 73 / 1978 |
| A1_EMPLOYED_R | 0,0344 | 68 / 1978 |
| A2_EMPLOYED_R | 0,0334 | 66 / 1978 |

**Muaf sütunlar** (`exempt_codes`: 90, 95, 96, 99)

| Sütun | Değer olarak korunan hücre | Eşlemeden sonra NaN | Eşlemeden sonra `-1` | Eşlemeden sonra değer aralığı (NaN hariç) |
|---|---|---|---|---|
| FPL_I1 | 13 | 0 | 0 | 50 – 400 |
| FPL_I2 | 10 | 0 | 0 | 50 – 400 |
| FPL_I3 | 10 | 0 | 0 | 50 – 400 |
| FPL_I4 | 7 | 0 | 0 | 50 – 400 |
| FPL_I5 | 12 | 0 | 0 | 50 – 400 |
| FPL_I6 | 11 | 0 | 0 | 50 – 400 |
| BIRTHWT_OZ_S | 85 | 63 (9999) | 0 | 72 – 155 |

Toplam 148 hücre değer olarak korundu.

**Hedef ve kimlik**

- Hedef dağılımı: 0 → 1064, 1 → 914; başka değer yok.
- `child_id` benzersiz: Evet (0 tekrar). `child_id` içinde kod değerine eşit 7 satır var (bu yüzden eşleme dışında tutuluyor).
- Eşlemeden sonra `load_raw` çıktısı değişmedi (yeniden yüklenen veriyle karşılaştırıldı).

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Şekil | 1978 × 811 | 1978 × 811 | Evet |
| SHA256 | dataset_version.md ile aynı | Aynı (`2d8de676…b838448`) | Evet |
| Hedef dağılımı | 0: 1064, 1: 914, başka değer yok | 0: 1064, 1: 914, başka değer yok | Evet |
| child_id tekliği | Benzersiz | Benzersiz (0 tekrar) | Evet |
| Eşlemeden sonra özel kod kalmaması | Muaf olmayan sütunlarda hiç kod yok; muaf sütunlarda yalnızca `exempt_codes` dışında kod yok | count_special_codes boş; iki isin kontrolü False | Evet |
| Girdinin değişmemesi | load_raw çıktısı aynı kalır | assert_frame_equal geçti | Evet |
| -1 ve NaN sayılarının tutarlılığı | İki yöntemle aynı sayı | 350288 ve 13696, iki yöntemle aynı | Evet |
| Kod hücrelerinin gerçekten kod olması | Her eşlenen hücre bir NSCH kodu | İlk ölçümde Hayır: 7 sürekli sütunda 148 gerçek değer kod gibi eşleniyordu. `exempt_columns`/`exempt_codes` eklendikten sonra bu hücreler değer olarak kalıyor ve muaf sütunların aralıkları 50–400 ile 72–155 | Evet (bu adımda düzeltildi) |
| "Tüm kodlar eksik sayılırsa %50'den fazla eksik sütun" (ADR-002 gerekçesi) | 172 (uygulama planı) | 182 / 808 | Hayır |

## 8. Varsayımlar ve sınırlamalar

- **Sayısal sütun tanımı:** pandas'ın `is_numeric_dtype` kontrolünden geçen ve bool olmayan sütunlar. Gerçek veride 805 int64 ve 3 float64 sütun (hedef ve kimlik hariç), toplam 808.
- **Muafiyet kararı değer aralığına dayanıyor:** FPL_I1–FPL_I6 ve BIRTHWT_OZ_S'de 90, 95, 96 ve 99'un gerçek değer olduğu, kod dışı değerlerin aralığından (50–400 ve 72–155) ve dağılımdan (ör. 96 onsta 51 çocuk) çıkarıldı. NSCH 2023 kod kitabıyla henüz karşılaştırılmadı.
- **Metin sütunu eşlenmedi:** `nomObesity6to17_23` spesifikasyon gereği olduğu gibi bırakıldı. İçinde 542 adet "90" ve 74 adet " " var; `count_special_codes` bunları saymaz.
- **Veri sürümü belirsiz:** Census, NSCH 2023 topical dosyalarını Aralık 2025'te K4Q01 için yeniden yayımladı; ders dosyasının hangi sürümden türediği bilinmiyor.
- **SHA kontrolü kayda bağlı:** `load_raw` SHA kontrolünü yalnızca `dataset_version.md` bir özet kaydediyorsa yapar. Doğrulama testi kaydın var olduğunu ayrıca kontrol ediyor.
- **Testler `python -m pytest` ile çalışmalı:** `pyproject.toml` henüz pytest ayarı (`pythonpath`) içermediği için `.venv\Scripts\pytest` doğrudan çağrıldığında `src` modülü bulunamıyor ve toplama hatası veriyor. `python -m pytest` repo kökünü yola eklediği için testler bu şekilde çalışıyor.
- **ruff varsayılan kurallarla çalıştı:** `pyproject.toml`'da ruff ayarı yok. 100 karakter sınırı ayrıca kontrol edildi; hiçbir satır 100'ü aşmıyor.
- **Yollar:** Kod yolları repo köküne göre okur; doğrulama testleri, çalışılan klasöre bağlı kalmamak için yolları mutlak hale getirir.
- **`load_config` hata tipi:** Spesifikasyon belirtmediği için ruff kuralına uyularak `TypeError` seçildi.
- **Sıralama:** `count_special_codes` sütun adlarını Python'un metin sıralamasıyla (büyük harf önce) sıralar.

## 9. Açık konular ve sonraki adımlar

Bu adımda bulunan ve çözülen sorun:

- **Sürekli sütunlarda kod ile gerçek değer çakışması.** FPL_I1–FPL_I6 ve BIRTHWT_OZ_S'deki 148 hücre için base.yaml'a `exempt_columns` ve `exempt_codes` eklendi; `map_special_codes` ve `count_special_codes` bu listeyi okuyor (bkz. bölüm 4.5). Karar gerekçesi, alternatifleri ve sayılarıyla `docs/decisions/ADR-002.md`'ye yazıldı. ADR'de plandaki 172 yerine ölçülen 182 kullanıldı.

Açık konular:

1. **Muafiyetin kod kitabıyla doğrulanması.** 90/95/96/99'un FPL_I1–FPL_I6 ve BIRTHWT_OZ_S'de gerçek değer olduğu NSCH 2023 kod kitabından da doğrulanmalı (veri sözlüğü K3'te: Sude, Halil).
2. **Metin sütunu `nomObesity6to17_23`.** "90" ve " " değerleri `preprocess.py`'de (#15, TU-02) ele alınacak.
3. **`pyproject.toml` pytest ayarı (#9, K2).** `[tool.pytest.ini_options]` altına `pythonpath = ["."]` eklenirse testler doğrudan `pytest` ile de çalışır. Ruff satır sınırı (100) da orada tanımlanmalı.
4. **Sürekli sütunlarda `-1`.** BREASTFEDEND_MO_S'de (gerçek değerler 0–29 ay) 1565 hücre `-1` oluyor; doğrusal ve mesafe tabanlı modeller bunu sayı gibi görür. Ön işlemede (#15) ayrı bir gösterge sütunu gerekip gerekmediğine karar verilmeli (ADR-002, Sonuçlar).
5. **ADR-002'nin dışlama bölümü.** #14'te sızıntı taramasından sonra eklenecek.

Sonraki adımlar:

- `folds.py` ve `folds.csv` (K1): `load_raw` ile yüklenen veriden seed 42 ve `n_folds` 5 ile sabit, katmanlı fold ataması.
- `exclusion.py` (K1): K3'ün sızıntı taramasından sonra.
- K3, `profile_data.py` içinde `load_raw`, `map_special_codes` ve `count_special_codes`'u artık kullanabilir. Profil sayıları muaf sütunlardaki 148 hücreyi kod olarak saymayacak.

## 10. Nasıl tekrar üretilir

Temiz bir klondan, repo kökünde:

```powershell
git clone https://github.com/kaanesahin/data_mining_project.git
cd data_mining_project
py -3.11 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m ruff check src/common/io.py src/common/codes.py tests
.venv\Scripts\python -m pytest tests/unit/test_io.py tests/unit/test_codes.py tests/validation/test_raw.py -v
```

Beklenen: ruff "All checks passed!", pytest "29 passed". Testler `python -m pytest` ile çalıştırılmalıdır (bkz. bölüm 8).

## 11. AI kullanımı

Bu adımdaki kod (`io.py`, `codes.py`), base.yaml'daki muafiyet anahtarları, ADR-002 metni, testler ve bu rapor Claude Code ile taslak olarak hazırlandı; Kaan tarafından incelendi ve çalıştırıldı. Muaf sütun listesi Claude Code'un bulgusu üzerine Kaan'ın onayıyla eklendi. Rapordaki tüm sayılar Claude Code oturumunda çalıştırılan komutların gerçek çıktılarından alındı.

Kaan'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest çıktısı (29 passed)
- [x] SHA256 özetinin `dataset_version.md` ile aynı olması
- [x] Hedef dağılımı (1064 / 914) ve child_id tekliği
- [x] -1 ve NaN hücre sayıları (350288 / 13696) ve en yüksek eksik oranlı 10 sütun
- [x] Muaf sütunlar tablosu (148 hücre korundu; FPL 50–400, BIRTHWT_OZ_S 72–155)
- [x] ADR-002 metni ve içindeki sayılar

## 12. Commit bilgisi

Commit: `4371f0ecaed53914c5d314a4a4b4846118d0f68a` (kısa: `4371f0e`), "feat: data loading, special-code mapping, SHA256 record and tests", 11 Aralık 2026 14:25, `main`'e push edildi. Bu commit, bu rapordaki 10 dosyanın hepsini içerir.
