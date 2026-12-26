# Çalışma Raporu — Kaan (K1, K4) — 24 Aralık 2026 — Figure 1 testi, commit numaraları, method.md kontrolü

## 1. Özet

Figure 1 testinin Osman'ın Linux kopyasında düşmesinin sebebi bulundu ve giderildi. Şeklin yazı tipi sabitlendi ve satırlar artık ölçülerek bölünüyor. 21 Aralık raporuna commit numaraları yazıldı. `method.md`'nin veri hazırlama, kümeleme ve Extension 1 kısımları ayarlar, kod ve veriyle karşılaştırıldı: hata yok, iki küçük ifade notu var. Ayrıca sunumun Gamma metni repo dışında hazırlandı. Tüm repoda 324 test geçti.

## 2. Bağlam

- Kalan görevler listesi (24 Aralık), Kaan'ın 2, 3 ve 4. maddeleri. Kaan'ın onayı: "2. Figure 1 testi, 3. 21 Aralık çalışma raporu ve 4. method.md kontrolünü yapmaya başlayabilirsin".
- Osman'ın 21 Aralık raporu: `test_every_text_stays_inside_its_box` bulut kopyasında (Linux) düşüyor; GitHub Actions'ta ve yerelde geçiyor.
- Yalnızca Kaan'ın dosyaları değiştirildi. `method.md` Osman'ın dosyası: bulgular bu rapora yazıldı, dosyaya dokunulmadı.
- Bu işe bağlı olan: Osman 7 (Python Files.zip). Testlerin her bilgisayarda geçmesi gerekiyor.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `scripts/make_workflow_figure.py` | Değişti | Yazı tipi sabit (DejaVu Sans); satırlar ölçülerek bölünüyor; sığmayan yazı ve başlık hata veriyor |
| `tests/unit/test_workflow_figure.py` | Değişti | 4 yeni test |
| `results/figures/workflow.svg`, `results/figures/workflow.png` | Değişti | Yeniden çizildi; yalnızca bir kutunun satır kırılımı değişti |
| `docs/worklog/2026-12-21_kaan_baslik-figure1-yapilanlar.md` | Değişti | Commit bilgisi |
| `docs/worklog/2026-12-24_kaan_figure1-testi-method-kontrolu-yapilanlar.md`, `docs/ai_usage_log.md` | Yeni/Değişti | Bu rapor ve AI kaydı |

## 4. Yapılanlar

### 4.1 Figure 1 testi

- **Sebep:** Satır uzunluğu, yazı tipinin ortalama harf genişliğiyle (0,52 × punto) tahmin ediliyordu. En dar kutuda ("3 algorithms, k = 2–8") yazıyla kutu kenarı arasında yalnızca 3 piksel kalıyordu (100 dpi). Biraz daha geniş bir yazı tipinde bu pay 0,9 piksele iniyor (Verdana ile denendi). Linux'taki küçük bir ölçü farkı yazıyı kutudan taşırıyordu.
- **Düzeltme 1:** Şeklin bütün yazıları `FONT = "DejaVu Sans"` ile yazılıyor, yani matplotlib'in kendi yazı tipiyle. Matplotlib ayarlarındaki varsayılan yazı tipi ne olursa olsun şekil aynı çıkıyor.
- **Düzeltme 2:** `_wrap` her satırı bu yazı tipiyle ölçüyor (`TextToPath.get_text_width_height_descent`) ve kutunun iç genişliğine sığdırıyor (kutu genişliği − 2 × 0,9 birim). Satır yalnızca normal boşlukta bölünüyor; bölünmez boşluk sayıyı adıyla bir arada tutuyor.
- Tek kelimesi bile kutuya sığmayan bir yazı ve tek satıra sığmayan bir kutu başlığı artık `ValueError` veriyor (`_check_title`).
- `CHAR_WIDTH` tahmini ve `textwrap` kaldırıldı.
- **Sonuç:** En dar yazı payı 3,0 pikselden 9,5 piksele çıktı. Varsayılan yazı tipi Verdana ya da serif yapıldığında da şekil DejaVu Sans ile çiziliyor ve pay 9,5 piksel kalıyor.
- **Şekil:** 1840 × 1377 piksel, boyutu değişmedi. Değişen tek yer kümeleme sütunundaki "3 algorithms, k = 2–8" kutusunun satır kırılımı (11.899 piksel; x 670–1171, y 926–1002). Bütün yazılar kutularının içinde, tek kelimelik satır yok.

### 4.2 21 Aralık raporu

- 12. bölüme `4aed8e5` (başlıklar ve küçük düzeltmeler) ve `db972b3` (Figure 1, testleri ve rapor) yazıldı. İkisinin içeriği `git show --stat` ile doğrulandı.

### 4.3 method.md kontrolü (Osman'ın dosyası, değiştirilmedi)

| method.md'deki ifade | Neyle karşılaştırıldı | Sonuç |
|---|---|---|
| 32.934 çocuk, 155 sütun; hedef 18.990 (%57,7) ve 13.944 | Ham CSV | Doğru |
| 23 sütun: hedef, kimlik, FWC, STRATUM, FIPSST ve 18 kopya | `exclusion_table.csv`; her kopya önceki bir sütunla birebir aynı mı | Doğru, 18'i de birebir aynı |
| 132 değişken: 11 sürekli, 121 kategorik | `feature_types.csv` | Doğru |
| 95 ve 96 "soru uygulanmadı"; `ASDDrType_23` otizmi olmayan her çocukta 96 | Veri: 96 yalnızca `ASDDrType_23`'te, 31.242 hücre; hepsinde `autism_23` = 1 | Doğru |
| −1 ayrı kategori; 99 boş bırakılıp doldurulur | `base.yaml` `special_codes` | Doğru |
| Medyan ve en sık gerçek cevap; −1 hesaba katılmaz | `ApplicableValueImputer` (`src/common/preprocess.py`) | Doğru |
| Bütün değişkenler ölçeklenir; kategorik değişken tek sütun kalır | `build_preprocessor`: `StandardScaler`, one-hot yok | Doğru |
| 5 fold, seed 42; dördü 6.587, biri 6.586 çocuk; aynı oran | `folds.csv` | Doğru (oran 0,5766–0,5767) |
| Doldurma, ölçekleme, seçim ve model yalnızca eğitim fold'larında | `run_selection` (`src/rq1/selection.py`), `cv_runner` | Doğru |
| Konsensüs: 5 fold'un en az 3'ünde seçilenler, ortalama sırayla tam k'ya tamamlanır ya da kesilir | `src/rq1/consensus.py`, `rq1.yaml` (`min_folds: 3`) | Doğru |
| Kümelemede hedef kullanılmaz | `_check_input` hedef sütununu reddediyor | Doğru |
| Doldurma ve ölçekleme bütün çocuklarda; PCA %80 | `src/clustering/experiments.py`, `clustering.yaml` | Doğru |
| K-Means 10 başlangıç, Ward, GMM tam kovaryans; k = 2–8 | `src/clustering/runner.py`, `clustering.yaml` | Doğru (not 2) |
| En yüksek ortalama Silhouette; en küçük küme en az %5 | `select_k`; Silhouette bütün çocuklarda hesaplanıyor | Doğru |
| ARI en az 0,5 ve flourishing sırası korunur | `clustering.yaml` (`comparable_min_ari: 0.5`) | Doğru |
| Jaccard: bir tekniğin fold'ları arasında ve aynı fold'da iki teknik arasında | `jaccard_pairs` (`src/extension1/stability.py`) | Doğru |
| Çekirdek küme: üç tekniğin konsensüs setlerinin hepsinde olanlar | `core_set` | Doğru |
| Birinci referans: aynı boyutta 1.000 rastgele küme çifti | `e1.yaml` (`random_repeats: 1000`), `summarize_pairs` | Eksik ifade (not 1) |
| İkinci referans: hedef her fold içinde karıştırılarak seçim 5 kez tekrarlanır | `shuffled_labels`, `e1.yaml` (`shuffled_repeats: 5`) | Doğru |

Osman'a iletilecek notlar:

1. "The first is 1,000 pairs of random sets of the same size." Tablolardaki "random sets" değerleri formülle hesaplanan beklenen değerler (`expected_random_jaccard`). 1.000 rastgele çift yalnızca %95'lik sınırı (`random_p95`) veriyor. Öneri: "the overlap expected between random sets of the same size (computed exactly; 1,000 random pairs give its 95th percentile)".
2. "10 random starts": scikit-learn'ün K-Means'i k-means++ ile 10 kez başlıyor. "10 initialisations (k-means++)" daha doğru.

Halil'e iletilecek not: `data.md`'deki özel kod tablosu 96'yı "Suppressed for confidentiality" diye yazıyor. Bu dosyada 96 yalnızca `ASDDrType_23`'te var ve "soru uygulanmadı" anlamına geliyor. `method.md` doğru; `data.md` düzeltilmeli.

### 4.4 Sunum metni (repo dışında)

- Gamma için 25 slaytlık metin, ücretsiz plan yüzünden üç parça (9 + 8 + 8). Dosyalar `Downloads\gamma_sunum` klasöründe; repoya dosya eklenmedi.
- Kaan'ın isteğiyle ekip ve görev dağılımı, gün gün takvim (commit geçmişinden), kaynakça ve sonuç slaytları eklendi. Sabit sütun, sızıntı taraması ve veri sürümü slaytlara yazıldı.
- Slaytlardaki her sayı `results/tables` içindeki sonuç dosyalarıyla karşılaştırıldı. Upload klasöründeki eski CSV kullanılmadı.

## 5. Testler

| # | Test | Neyi kontrol ediyor | Sonuç |
|---|---|---|---|
| 1–9 | 21 Aralık'taki 9 test | Sayılar, kutular, hizalama, dosya yazma; test 5 her yazının kutusunda kaldığını kontrol ediyor | passed |
| 10 | test_figure_font_does_not_depend_on_the_settings | Varsayılan yazı tipi "serif" yapıldığında da bütün yazılar DejaVu Sans | passed |
| 11 | test_every_detail_line_is_measured_to_fit_its_box | Her satır ölçüldüğünde kutunun iç genişliğine sığıyor | passed |
| 12 | test_no_break_space_keeps_a_count_with_its_name | Bölünmez boşluk sayıyı adıyla aynı satırda tutuyor | passed |
| 13 | test_text_wider_than_its_box_is_refused | Sığmayan kelime ve başlık hata veriyor | passed |

## 6. Doğrulama çıktıları

```text
$ .venv\Scripts\ruff check .
All checks passed!

$ .venv\Scripts\ruff format --check scripts/make_workflow_figure.py tests/unit/test_workflow_figure.py
2 files already formatted

$ .venv\Scripts\python -m pytest -q   (üç parça hâlinde, aynı anda)
84 passed, 120 passed, 120 passed   (toplam 324)
```

Yazı payı ölçümü (ayrı script, repoya eklenmedi):

```text
önce:  en az yan pay 3,0 px (DejaVu Sans), 0,9 px (Verdana)
sonra: en az yan pay 9,5 px; varsayılan yazı tipi Verdana ya da serif olsa da yazılar DejaVu Sans
```

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| En dar yazı payı | En az iç boşluk kadar (0,9 birim ≈ 9 px) | 9,5 px | Evet |
| Başka varsayılan yazı tipiyle | Şekil yine DejaVu Sans | DejaVu Sans, pay 9,5 px | Evet |
| Şekil boyutu | Değişmemiş | 1840 × 1377 | Evet |
| Değişen kutu | Yalnızca eski en dar kutu | Yalnızca "3 algorithms, k = 2–8" | Evet |
| Test sayısı | 320 + 4 | 324 | Evet |
| Commit numaraları | 21 Aralık'taki iki commit | `4aed8e5`, `db972b3` | Evet |

## 8. Varsayımlar ve sınırlamalar

- Linux'taki hata burada yeniden üretilemedi; bu bilgisayarda Linux yok. Düzeltme sebebi ortadan kaldırıyor: pay 3'ten 9,5 piksele çıktı ve yazı tipi ayarlardan bağımsız. Kesin doğrulama, testin Osman'ın bulut kopyasında ve GitHub Actions'ta geçmesi.
- Ölçüm ipucusuz (hinting olmadan) yapılıyor, çizim ise Agg ile ipuçlu. Aradaki fark bir iki piksel; 9 piksellik iç boşluk bunu karşılıyor.
- Linux'ta sisteme ayrıca DejaVu Sans kurulmuşsa matplotlib onu seçebilir. Ölçüm ve çizim aynı dosyayı kullandığı için şekil yine tutarlı olur.
- `method.md` kontrolü yalnızca veri hazırlama, kümeleme ve Extension 1 kısımlarını kapsıyor. Sınıflandırma ve sampling kısımlarına bakılmadı.

## 9. Açık konular ve sonraki adımlar

- **Kaan:** Push; sonra GitHub Actions'ta testin geçtiğine bakmak. Gamma sunumu.
- **Osman:** `method.md`'deki iki ifade notu (4.3). Push'tan sonra Figure 1 testinin bulut kopyasında geçtiğini doğrulaması. Python Files.zip (Osman 7).
- **Halil:** `data.md`'de 96 kodunun anlamı (4.3).

## 10. Nasıl tekrar üretilir

```powershell
.venv\Scripts\python -m scripts.make_workflow_figure
.venv\Scripts\python -m pytest -q tests/unit/test_workflow_figure.py
```

## 11. AI kullanımı

Şekil kodundaki değişiklik, testler, `method.md` kontrolü, sunum metni ve bu rapor Claude Code ile hazırlandı. Yazı payı ölçüldü; `method.md`'deki her ifade kodla, ayarlarla ve veriyle, sunumdaki her sayı sonuç dosyalarıyla karşılaştırıldı.

Kaan'ın kontrol edeceği çıktılar:

- [ ] `results/figures/workflow.png` (yeniden çizilen Figure 1)
- [ ] `method.md` bulguları (4.3)

## 12. Commit bilgisi

- `e766e7b`: Figure 1 yazı tipi ve ölçerek satır bölme, testler, bu rapor. CI yeşil.
