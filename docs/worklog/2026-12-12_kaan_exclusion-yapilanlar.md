# Çalışma Raporu — Kaan (K1) — 12 Aralık 2026 — Sütun dışlama

## 1. Özet

Bu adımda modelden çıkarılacak sütunlar belirlendi ve koda bağlandı. Proje tanımındaki liste, K3'ün sızıntı taraması ve verideki türetme ilişkileri birlikte uygulandı. Sonuç: 811 sütundan **33'ü dışlandı**, geriye **778 geçerli değişken** kaldı. İstemdeki 32/779 beklentisi tutmadı; fark raporlandı ve ekip (Kaan) 33/778'i seçti. `src/common/exclusion.py` yazıldı ve 23 yeni test eklendi. Ruff temiz, tüm repoda 76 testin 76'sı geçti.

## 2. Bağlam

- Proje kapsamı RQ1 + Extension 1. RQ1 "tam geçerli değişken kümesi" ile küçük kümeleri karşılaştırıyor; bu adım o tam kümeyi tanımlıyor.
- K1 (Kaan) dışlamadan sorumlu. Girdi olarak K3'ün (Halil) `results/tables/leakage_scan.csv` dosyası kullanıldı (commit `52e455a`).
- Önceki adımlar: veri yükleme ve özel kodlar (`4371f0e`), sabit fold'lar (`f2f1838`). Dışlama satır çıkarmadığı için fold'lar değişmedi.
- Bu işe bağlı olanlar:
  - **Sude (K3):** Veri sözlüğü 778 geçerli değişkeni kapsamalı (plandaki 779 değil).
  - **Osman (K2):** CV ve modeller `split_features_target` ile 778 sütunluk X kullanmalı.
  - **Kaan (K1/K4):** Ön işleme ve kümeleme aynı 778 sütunu kullanacak.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `data/metadata/exclusion_table.csv` | Değişti | 33 dışlanan sütun; `column, category, reason, source`; kategori ve sütun adına göre sıralı |
| `src/common/exclusion.py` | Değişti | `load_exclusion_table`, `excluded_columns`, `valid_feature_columns`, `split_features_target`, `exclusion_summary` |
| `tests/unit/test_exclusion.py` | Yeni | Sentetik tabloyla 14 birim testi |
| `tests/validation/test_exclusion_table.py` | Yeni | Gerçek tablo ve ham veriyle 9 doğrulama testi |
| `docs/decisions/ADR-002.md` | Değişti | "Dışlama (Column exclusion)" bölümü yer tutucunun yerine yazıldı; Tarih satırı güncellendi |
| `configs/shared/base.yaml` | Değişti | Yalnızca yorum: "32 columns -> 779" → "33 columns -> 778" |
| `docs/worklog/2026-12-12_kaan_exclusion-yapilanlar.md` | Yeni | Bu çalışma raporu |
| `docs/ai_usage_log.md` | Değişti | Bu adımın AI kullanım kaydı |

## 4. Kodlar

### 4.1 Dışlama kararı nasıl verildi

1. **Proje tanımı (Project-description.pdf, s. 1):** `K6Q71_R`, `K7Q84_R`, `K7Q85_R`, `K7Q82_R`, `K7Q83_R`, `FWC`, `STRATUM`, `FIPSST` adıyla dışlanıyor. Ayrıca "açıkça hedefe yakın, flourishing'den türetilmiş tüm değişkenler" dışlanıyor.
2. **Sızıntı taraması (K3):** `ASDDrType_23`'ün 3, 4, 5 ve 99 değerleri 886 çocukta hedefi hep 0 yapıyor.
3. **Veriyle türetme kontrolü:** 8 flourishing maddesinin tam fonksiyonu olan sütunlar arandı. `cares_23` ← `K7Q82_R`, `homework_23` ← `K7Q83_R`, `finishes_23` ← `K7Q84_R`, `resil6to17_23` ← `K7Q85_R` birebir yeniden kodlama çıktı. `SchlEngage_23` (`K7Q82_R`, `K7Q83_R`) ve `flrsh6to17ct` (`K6Q71_R`, `K7Q84_R`, `K7Q85_R`) de bu maddelerin fonksiyonu. Diğer flourishing göstergeleri adlarından ve yerlerinden (ham veride 516–527 ve 804–806. sütunlar) belirlendi.
4. **Sabit sütun:** `YEAR` tüm çocuklarda 2023 (K3'ün `data_profile.csv`'sinde `is_constant_raw=True`).

`SC_AGE_LT4` de maddelerin fonksiyonu çıktı, ama bir yaş göstergesi. Bu ilişki yalnızca yaşa göre atlanan sorulardan kaynaklanıyor, bu yüzden dışlanmadı.

### 4.2 `load_exclusion_table(cfg: dict) -> pd.DataFrame`

- **Amaç:** Dışlama tablosunu okuyup doğrulamak. Dışlanan sütunların tek kaynağı bu tablo.
- **Girdi:** `cfg` (`paths.exclusion_table`, `target`, `id_column`).
- **Çıktı:** `column, category, reason, source` sütunlu tablo, boşlukları temizlenmiş, dosya sırasında.
- **Hata durumları:** `ValueError`: zorunlu sütun eksikse, boş hücre varsa, bir sütun iki kez geçiyorsa, kategori izinli değilse (`target`, `identifier`, `target_derived`, `leakage`, `administrative`), hedef ya da kimlik tabloda yoksa. Dosya yoksa `FileNotFoundError`.
- **Kim kullanacak:** Diğer dört fonksiyon; dolaylı olarak herkes.
- **Tasarım kararları:**
  - Dosya `utf-8-sig` ile okunur, böylece Excel'in eklediği BOM sorun çıkarmaz. K3'ün `leakage_scan.csv` ve `data_profile.csv` dosyalarında BOM var.
  - Hedef ve kimlik tabloda yoksa hata verilir; böylece "hedef ve kimlik asla X'te olmaz" kuralı kodda da garanti altında. Bu kontrol istemde yoktu, bir güvenlik önlemi olarak eklendi.

### 4.3 `excluded_columns(cfg: dict) -> list[str]`

- **Amaç:** Dışlanan sütun adlarını tablo sırasında döndürmek.
- **Girdi/Çıktı:** `cfg` → sütun adları listesi.
- **Hata durumları:** `load_exclusion_table` ile aynı.

### 4.4 `valid_feature_columns(df: pd.DataFrame, cfg: dict) -> list[str]`

- **Amaç:** Bir tablodaki dışlanmamış sütunları, orijinal sırasıyla döndürmek.
- **Girdi:** `df` (ham ya da kodları eşlenmiş, tüm sütunlarıyla); `cfg`.
- **Çıktı:** Geçerli değişken adları (gerçek veride 778).
- **Hata durumları:** Dışlanan bir sütun `df`'te yoksa `ValueError`. Bu, yanlış ya da zaten küçültülmüş bir tablo geçirildiğini gösterir.
- **Tasarım kararları:** Sütun sırası korunur, böylece sonuçlar sıraya bağlı yöntemlerde tekrar üretilebilir. Seçim yalnızca ada göre yapılır.

### 4.5 `split_features_target(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.Series]`

- **Amaç:** Veriyi geçerli değişkenler (X) ve hedef (y) olarak ayırmak.
- **Girdi:** `df` (ham ya da kodları eşlenmiş); `cfg`.
- **Çıktı:** `X` (yalnızca geçerli değişkenler, yeni tablo), `y` (`cfg["target"]`).
- **Hata durumları:** `valid_feature_columns` ile aynı.
- **Kim kullanacak:** Osman (CV ve modeller), Kaan (ön işleme, kümeleme).
- **Tasarım kararları:** X ve y kopya olarak döner; X'te yapılan değişiklik girdi tabloyu etkilemez (test edildi).

### 4.6 `exclusion_summary(cfg: dict) -> pd.DataFrame`

- **Amaç:** Kategori başına dışlanan sütun sayısını vermek; rapordaki Data bölümü ve Table 2 için.
- **Çıktı:** `category`, `n_columns`; kategoriye göre sıralı.

## 5. Testler

| # | Test dosyası | Test adı | Neyi kontrol ediyor | Neden önemli | Beklenen sonuç | Gerçek sonuç |
|---|---|---|---|---|---|---|
| 1 | tests/unit/test_exclusion.py | test_valid_table_loads | Geçerli tablo okunuyor, sütunlar ve sıra doğru mu | Temel işlev | 4 sütun; dışlananlar tablo sırasında | passed |
| 2 | tests/unit/test_exclusion.py | test_table_with_bom_loads | Başında BOM olan tablo okunuyor mu | Excel'de kaydedilen dosyalar BOM içeriyor | Sorunsuz okunur | passed |
| 3 | tests/unit/test_exclusion.py | test_duplicate_column_rejected | Aynı sütun iki kez → hata | Tablo tutarlılığı | ValueError | passed |
| 4 | tests/unit/test_exclusion.py | test_empty_reason_rejected | Boş gerekçe → hata | Her dışlamanın gerekçesi olmalı | ValueError | passed |
| 5 | tests/unit/test_exclusion.py | test_empty_category_rejected | Boş kategori → hata | Kategori raporda kullanılıyor | ValueError | passed |
| 6 | tests/unit/test_exclusion.py | test_unknown_category_rejected | İzinli olmayan kategori → hata | Kategoriler sabit bir kümeden | ValueError | passed |
| 7 | tests/unit/test_exclusion.py | test_missing_required_column_rejected | `source` sütunu yoksa hata | Tablo biçimi | ValueError | passed |
| 8 | tests/unit/test_exclusion.py | test_table_must_exclude_target_and_id | Hedef tabloda yoksa hata | Hedef asla X'e girmemeli | ValueError | passed |
| 9 | tests/unit/test_exclusion.py | test_valid_feature_columns_keep_original_order | Geçerli sütunlar orijinal sırada mı | Tekrar üretilebilirlik | ["B", "A", "C"] | passed |
| 10 | tests/unit/test_exclusion.py | test_missing_excluded_column_in_data_rejected | Dışlanan sütun veride yoksa hata | Yanlış tablo fark edilmeli | ValueError | passed |
| 11 | tests/unit/test_exclusion.py | test_split_never_puts_target_or_id_in_x | X'te hedef, kimlik ve sızıntılı sütun yok mu; y doğru mu | Sızıntı önlemi | Yok; y = hedef | passed |
| 12 | tests/unit/test_exclusion.py | test_split_does_not_mutate_input | X değiştirilince girdi tablo değişiyor mu | Yan etki yok | Girdi aynı kalır | passed |
| 13 | tests/unit/test_exclusion.py | test_split_works_on_code_mapped_frame | Kodları eşlenmiş tabloda aynı sütunlar | Ham/eşlenmiş fark etmemeli | Aynı sütunlar ve boyut | passed |
| 14 | tests/unit/test_exclusion.py | test_exclusion_summary_counts_per_category | Kategori sayıları | Rapor tablosu | identifier 1, leakage 1, target 1 | passed |
| 15 | tests/validation/test_exclusion_table.py | test_table_has_33_rows_and_778_valid_features | Gerçek tabloda 33 satır, 778 geçerli değişken | Ana karar | 33 ve 778 | passed |
| 16 | tests/validation/test_exclusion_table.py | test_category_counts | Kategori sayıları | ADR-002 ile tutarlılık | administrative 4, identifier 1, leakage 1, target 1, target_derived 26 | passed |
| 17 | tests/validation/test_exclusion_table.py | test_target_id_and_leaky_column_excluded | Hedef, kimlik ve `ASDDrType_23` dışlanmış mı | Temel kural | Hepsi dışlanmış | passed |
| 18 | tests/validation/test_exclusion_table.py | test_columns_named_in_project_description_excluded | PDF'te adı geçen 8 sütun dışlanmış mı | Proje tanımına uyum | Hepsi dışlanmış | passed |
| 19 | tests/validation/test_exclusion_table.py | test_every_leakage_scan_column_excluded | Sızıntı taramasındaki her sütun dışlanmış mı | K3'ün bulgusu atlanmamalı | Hepsi dışlanmış | passed |
| 20 | tests/validation/test_exclusion_table.py | test_every_excluded_column_exists_in_raw | Her dışlanan sütun ham veride birebir aynı adla var mı | Yazım hatası fark edilmeli | Hepsi var | passed |
| 21 | tests/validation/test_exclusion_table.py | test_table_sorted_by_category_then_column | Tablo kategori, sonra sütun adına göre sıralı mı | İstenen biçim | Sıralı | passed |
| 22 | tests/validation/test_exclusion_table.py | test_split_shapes_and_target_counts | X (1978, 778); y'de 0: 1064, 1: 914 | Modellerin göreceği veri | Aynı | passed |
| 23 | tests/validation/test_exclusion_table.py | test_split_works_on_code_mapped_data | Gerçek veride eşleme sonrası aynı sütunlar | Ön işleme hattıyla uyum | Aynı sütunlar | passed |

## 6. Doğrulama çıktıları

Ortam: Python 3.11.9 (.venv), pandas 3.1.2, numpy 2.4.6, scikit-learn 1.9.1, pytest 9.2.0, ruff 0.17.7. `pyproject.toml` (Osman, `d852155`) artık `pythonpath`, `testpaths` ve `line-length = 100` içeriyor.

**ruff**

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!
```

İlk çalıştırmada ruff iki test dosyasında import sıralama hatası (I001) verdi; `excluded_columns` ile `exclusion_summary`'nin sırası düzeltildi. Yukarıdaki çıktı düzeltmeden sonraki son çalıştırmadır.

**pytest**

```text
$ .venv\Scripts\python -m pytest tests/unit/test_exclusion.py tests/validation/test_exclusion_table.py -v
...
============================= 23 passed in 2.75s ==============================

$ .venv\Scripts\python -m pytest tests -q
76 passed in 7.99s
```

76 testin 53'ü önceki adımlardan (Kaan 46, Osman 7), 23'ü bu adımdan.

**Gerçek veride dışlama özeti**

```text
      category  n_columns
administrative          4
    identifier          1
       leakage          1
        target          1
target_derived         26
dışlanan: 33 | geçerli değişken: 778
X: (1978, 778) | y: {0: 1064, 1: 914}
eşlenmiş veride X: (1978, 778) | sütunlar aynı: True
leakage_scan sütunları: ['ASDDrType_23'] | satır toplamı n: 886
X'te kalan metin sütunu: ['nomObesity6to17_23']
muaf sütunlar X'te: True
ilk/son geçerli sütun: HEIGHT / smForgoneHC_23
```

**PDF okuma:** Proje tanımı şifreli. Venv'de `pypdf` ve `pdfplumber` olmadığı için ortama bir şey kurulmadı. Metin Git Bash'teki `pdftotext` (sürüm 4.00) ile çıkarıldı; şifre "sahip" şifresi olarak çalıştı. Şifre repo içinde hiçbir dosyaya yazılmadı.

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Ham veri | 1978 × 811 | 1978 × 811 | Evet |
| Dışlanan sütun sayısı | 32 (istem ve plan) | 33 | Hayır (ekip 33'ü seçti, bkz. bölüm 9) |
| Geçerli değişken sayısı | 779 (istem ve plan) | 778 | Hayır (ekip 778'i seçti) |
| Hedef, kimlik, `ASDDrType_23` dışlanmış | Evet | Evet | Evet |
| PDF'te adı geçen 8 sütun dışlanmış | Evet | Evet | Evet |
| Sızıntı taramasındaki sütunlar dışlanmış | Evet | Evet (`ASDDrType_23`, 886 satır) | Evet |
| Her dışlanan sütun ham veride var | Evet | Evet | Evet |
| X boyutu | (1978, 778) | (1978, 778) | Evet |
| y dağılımı | 0: 1064, 1: 914 | 0: 1064, 1: 914 | Evet |
| Ham ve eşlenmiş veride aynı sütunlar | Evet | Evet | Evet |

## 8. Varsayımlar ve sınırlamalar

- **"Flourishing'den türetilmiş" yorumu:** PDF bu sütunları adıyla saymıyor. Liste ad, sütun konumu ve verideki fonksiyon ilişkisiyle belirlendi. Kod kitabıyla doğrulanması (K3, veri sözlüğü) yararlı olur.
- **PDF'teki belirsizlik:** PDF, `FWC`, `STRATUM` ve `FIPSST`'yi "flourishing'den türetilmiş" diye anıyor. Bunlar anket ağırlığı, örneklem katmanı ve eyalet kodu; `administrative` kategorisine kondu.
- **Hedefle zayıf ilişki:** `cares_23`, `homework_23` ve `SchlEngage_23`'ün hedefle ilişkisi zayıf (değer başına hedef ortalaması yaklaşık 0,28–0,52). Hedef bu maddelerden doğrudan hesaplanmamış görünüyor. Yine de PDF ilgili maddeleri adıyla dışladığı için yeniden kodlanmış halleri de dışlandı.
- **`FORMTYPE` ve `SC_AGE_LT4` dışlanmadı:** İkisi de yaş grubu bilgisi taşıyor ve PDF'te geçmiyor.
- **Metin sütunu:** `nomObesity6to17_23` geçerli değişkenler arasında kalıyor; ön işlemede sayıya çevrilecek.
- **`YEAR`'ın kaynağı:** İstemde kaynak olarak yalnızca PDF ya da sızıntı taraması öngörülmüştü. `YEAR` ikisinde de olmadığı için kaynağı `data/metadata/data_profile.csv` olarak yazıldı.

## 9. Açık konular ve sonraki adımlar

- **Karar (12 Aralık 2026):** İstem ve plan 32 sütun / 779 değişken bekliyordu; tutarlı kural 33 / 778 verdi. Kaan 33 / 778'i seçti (seçenek A). Karar ADR-002'ye yazıldı; `base.yaml` yorumu güncellendi.
- **Sude (K3):** Veri sözlüğü 778 geçerli değişkeni kapsamalı; muaf sütunlar ve flourishing türevleri kod kitabıyla doğrulanabilir.
- **Osman (K2):** CV ve modellerde X, `split_features_target(df, cfg)` ile alınmalı (778 sütun). Plandaki "779" geçen yerler 778 olmalı.
- **Kaan (K1):** `preprocess.py`, K3'ün `feature_types.csv`'si gelince; 778 sütun üzerinde çalışacak.
- **Kaan (K4):** Kümeleme aynı 778 sütunu kullanacak (hedef kümelemeye girmez).
- Dışlama listesini değiştirmek: Yalnızca `exclusion_table.csv` ve ADR-002 birlikte güncellenerek; sonra testler ve deneyler yeniden çalıştırılır.

## 10. Nasıl tekrar üretilir

Temiz bir klondan, repo kökünde:

```powershell
git clone https://github.com/kaanesahin/data_mining_project.git
cd data_mining_project
py -3.11 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m pytest tests -q
```

Beklenen: ruff "All checks passed!", pytest "76 passed".

## 11. AI kullanımı

Bu adımdaki dışlama tablosu, `exclusion.py`, testler, ADR-002 dışlama bölümü, `base.yaml` yorumu ve bu rapor Claude Code ile taslak olarak hazırlandı; Kaan tarafından incelendi ve çalıştırıldı. 33/778 kararı Kaan'ındır. Rapordaki tüm sayılar Claude Code oturumunda çalıştırılan komutların gerçek çıktılarından alındı.

Kaan'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest çıktısı (76 passed)
- [x] 33 dışlanan sütun ve kategori sayıları
- [x] X (1978, 778) ve y dağılımı (1064 / 914)
- [x] ADR-002 dışlama bölümü

## 12. Commit bilgisi

Commit: `143d989271e7d0f01c3ea109c3ed0a22fcdc92fb` (kısa: `143d989`), "feat: column exclusion table (33 columns, 778 valid features) and tests", 12 Aralık 2026 16:24, `main`'e push edildi. Bu commit, bu rapordaki 8 dosyanın hepsini içerir.
