# Çalışma Raporu — Kaan (K1, K4) — 21 Aralık 2026 — Tablo ve şekil başlıkları, Figure 1

## 1. Özet

Kümeleme ve Extension 1 bölümlerinde tablo ve şekil başlıkları ders kuralına göre düzenlendi: tablo başlığı üstte, şekil başlığı altta, hepsi numaralı ve metinde anılıyor. Raporun Figure 1'i olacak iş akışı şeması çizildi; içindeki sayılar ayar dosyalarından okunuyor. Üç küçük düzeltme yapıldı. Tüm repoda 313 test geçti.

## 2. Bağlam

- Durum raporu (21 Aralık), Kaan'ın 1, 2 ve 4. maddeleri.
- Ders kuralı: tablo başlığı tablonun üstünde, şekil başlığı şeklin altında; hepsi numaralı ve metinde anılır.
- Yalnızca Kaan'ın dosyaları değiştirildi. Takım arkadaşlarının dosyalarına dokunulmadı.
- Figure 1 sunumda da kullanılacak (slayt 5, İş akışı).
- Bu işe bağlı olanlar: Sude (birleştirmede geçici numaraları değiştirecek), Osman (`method.md`'de Figure 1'i anacak).

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `reports/draft/results_clustering.md` | Değişti | Table C1–C4, Figure C1–C4: başlık yeri, eksik başlıklar, metinde atıf |
| `reports/draft/extension1.md` | Değişti | Table S1–S4, Figure S1–S2: aynı düzenleme |
| `scripts/make_workflow_figure.py` | Yeni | Figure 1 (iş akışı şeması) |
| `tests/unit/test_workflow_figure.py` | Yeni | Şemanın 9 testi |
| `results/figures/workflow.svg`, `results/figures/workflow.png` | Yeni | Figure 1 |
| `configs/shared/base.yaml` | Değişti | Yorumda model sayısı 12 → 11 |
| `docs/worklog/2026-12-14_kaan_extension1-yapilanlar.md`, `docs/worklog/2026-12-19_kaan_kumeleme-extension1-yapilanlar.md` | Değişti | Eksik commit numaraları |
| `docs/worklog/2026-12-21_kaan_baslik-figure1-yapilanlar.md`, `docs/ai_usage_log.md` | Yeni/Değişti | Bu rapor ve AI kaydı |

## 4. Yapılanlar

### 4.1 Tablo ve şekil başlıkları

- Biçim: `**Table C1.** …` tablonun üstünde, `**Figure C1.** …` görselin altında.
- Kümeleme bölümünde 4 tablo ve 4 şekil, Extension 1 bölümünde 4 tablo ve 2 şekil var. Başlığı olmayan 3 tabloya başlık yazıldı (Table C1, C3, S3).
- Her tablo ve şekil metinde anılıyor ("Table C1 shows …"). Tablolar, başlıklarından önce anılıyor.
- Numaralar geçici: C kümeleme, S Extension 1 için. İki dosyanın başındaki görünmez not, Word'de birleştirirken bunların son numaralarla değiştirileceğini söylüyor.
- Tablolardaki hiçbir değer değişmedi.

### 4.2 Figure 1: iş akışı şeması

- Üç katman var: veri hazırlığı (4 adım), RQ1 değişken seçimi ve buradan beslenen üç analiz (sınıflandırma, kümeleme, Extension 1).
- Sayılar elle yazılmadı. `base.yaml`, `rq1.yaml`, `clustering.yaml`, `e1.yaml`, `models.yaml`, `exclusion_table.csv` ve `feature_types.csv`'den okunuyor. Çıkarılan sütunlar ile değişkenler ham sütun sayısını tutmazsa script hata veriyor.
- Kutu yüksekliği yazının uzunluğuna göre hesaplanıyor. Yazı kutudan taşarsa test kırılıyor.
- Renkler öteki şekillerin paletinden: sınıflandırma mavi, kümeleme turuncu, Extension 1 yeşil, ortak adımlar gri. İki hüküm kutusu (ADR-003, ADR-004) açık renkle dolu. Ek analiz (sampling) kesikli çizgili, çünkü hükme girmiyor.
- Kümelemede fold yok: doldurma ve ölçekleme bütün çocuklar üzerinde fit ediliyor (`src/clustering/experiments.py`). Şema bunu kümeleme kutusunda ayrıca yazıyor. Fold kutusu yalnızca seçim ile sınıflandırmayı kapsıyor.
- Osman'ın `scripts/make_figures.py` dosyasına dokunulmadı; şekil ayrı bir komutla üretiliyor.

Rapor için önerilen başlık (şeklin altına):

> **Figure 1.** Workflow of the study: data preparation, RQ1 feature selection in the training rows of every fold, and the three analyses that use the selected features.

### 4.3 Küçük düzeltmeler

- `base.yaml` yorumu: "12 classifiers" yerine "11 classifiers" (`models.yaml`'da 11 model var).
- 14 Aralık raporunun commit satırına `bbcec20`, 19 Aralık raporununkine `dad5447` yazıldı. İkisi de `git log` ile doğrulandı: rapor dosyasını ekleyen commit'ler bunlar.
- 19 Aralık raporundaki üç kutu işaretlenmedi; Kaan'ın onayını bekliyor.

## 5. Testler

| # | Test | Neyi kontrol ediyor | Sonuç |
|---|---|---|---|
| 1 | test_facts_come_from_the_configuration | Şemadaki sayılar ayar dosyalarıyla aynı; 23 + 132 = 155 | passed |
| 2 | test_unknown_exclusion_category_is_refused | Şemada adı olmayan dışlama türü hata veriyor | passed |
| 3 | test_counts_that_do_not_add_up_are_refused | Sütun sayıları tutmazsa hata veriyor | passed |
| 4 | test_figure_shows_the_configured_numbers | 10 sayı ve eşik şemada görünüyor | passed |
| 5 | test_every_text_stays_inside_its_box | 17 kutudaki 34 yazının hiçbiri taşmıyor | passed |
| 6 | test_box_height_follows_the_text | Uzun yazı kutuyu büyütüyor | passed |
| 7 | test_analysis_rows_are_aligned | Üç sütunun kutuları satır satır hizalı | passed |
| 8 | test_only_the_additional_analysis_is_outside_the_flow | 1 kesikli kutu, 2 hüküm kutusu | passed |
| 9 | test_workflow_figure_writes_svg_and_png | SVG ve PNG yazılıyor | passed |

## 6. Doğrulama çıktıları

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!

$ .venv\Scripts\python -m pytest -q   (üç parça hâlinde, aynı anda)
130 passed, 146 passed, 37 passed
```

Başlık kontrolü (ayrı script, repoya eklenmedi): iki dosyada numaralar sıralı, hepsi metinde anılıyor, eski biçimde başlık kalmadı.

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Tablo değerleri (`git diff`) | Değişmemiş | Değişen tablo satırı yok | Evet |
| Kalın değerler, Table S1 ve S2 | Gerçek etiketli satırlar | Aynı | Evet |
| Kalın değerler, Table S3 | Karışık etiketle çıkanın en büyüğünü geçen çekirdek kümeler | 3 > 2 ve 8 > 4 kalın; 15 < 17 ve 58 < 64 normal | Evet |
| Şemadaki sayılar | Ayar dosyalarıyla aynı | Aynı (test 1 ve 4) | Evet |
| Şemadaki adımlar | Kodla aynı | Kodla tek tek karşılaştırıldı | Evet |
| Commit numaraları | Rapor dosyasını ekleyen commit | `bbcec20`, `dad5447` | Evet |

## 8. Varsayımlar ve sınırlamalar

- C ve S numaraları geçici. Birleştirmede değiştirilmezse raporda iki ayrı numaralandırma kalır.
- Figure 1 yalnızca adımları gösteriyor, sonuç içermiyor; sonuçlar kendi bölümlerinde.
- Tam küme (132 değişken) seçim adımından geçmiyor; şemada bu, analiz kutularının içinde "all 132 features and …" diye yazılı.
- Satır genişliği, yazı tipinin ortalama harf genişliğiyle tahmin ediliyor. Başka bir yazı tipinde taşma olursa test 5 kırılır.

## 9. Açık konular ve sonraki adımlar

- **Sude:** Birleştirirken C1–C4 ve S1–S4'ü son numaralarla değiştirecek.
- **Osman:** `method.md`'de Figure 1'i anacak; önerilen başlık 4.2'de.
- **Kaan:** 19 Aralık raporundaki üç kutu; Gamma sunumu (Figure 1, slayt 5).

## 10. Nasıl tekrar üretilir

```powershell
.venv\Scripts\python -m scripts.make_workflow_figure
```

## 11. AI kullanımı

Başlık düzenlemesi, şema kodu, testler ve bu rapor Claude Code ile hazırlandı. Şemanın her adımı kodla karşılaştırıldı; tablo değerlerine dokunulmadı.

Kaan'ın kontrol ettiği çıktılar:

- [x] `results/figures/workflow.png` (Figure 1)
- [x] `results_clustering.md` ve `extension1.md` içindeki başlıklar ve atıflar

## 12. Commit bilgisi

- `4aed8e5`: kümeleme ve Extension 1 bölümlerindeki tablo ve şekil başlıkları, küçük düzeltmeler.
- `db972b3`: Figure 1 şeması, testleri ve bu rapor.
