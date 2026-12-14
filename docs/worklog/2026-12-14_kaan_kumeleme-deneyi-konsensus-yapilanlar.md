# Çalışma Raporu — Kaan (K4) — 14 Aralık 2026 — Tam küme kümeleme deneyi ve konsensüs kümeleri

## 1. Özet

Tam kümede kümeleme deneyini (EXP-BASE-CLU-01) tek komutla çalıştıran kod ve fold'ların seçimlerini tek listeye indiren konsensüs kodu yazıldı. Deneme sırasında yalnızca en yüksek Silhouette'e bakan kuralın birkaç çocukluk kümeler seçebildiği görüldü; ADR-004'e "en küçük küme en az %5" şartı eklendi. 26 yeni test yazıldı, tüm repoda 196 test geçti, ruff temiz. Kod commit edildikten sonra deney gerçek veride çalıştırıldı (bölüm 6.2): üç algoritma da 2 küme seçti ve kümeler çocukların durumunu değil, doldurulan yaş formunu (0–5 ve 6–17 yaş) gösteriyor.

## 2. Bağlam

- Görev listesi (14 Aralık): Kaan 1 (tam kümede kümeleme) ve Kaan 2 (`consensus.py`).
- Dayandığı işler: ön işleme (`d57cc23`), kümeleme motoru (`07554f2`), Osman'ın deney kaydı ve seçim kodu (`7fdbffc`), Sude'nin `feature_types.csv` dosyası (PR #1, `29c9e65`).
- Bu işe bağlı olanlar: küçük kümelerde kümeleme (EXP-RQ1-CLU-01) ve Extension 1 (EXP-E1-01).

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/clustering/experiments.py` | Yeni | EXP-BASE-CLU-01: tablolar, dosyalar, deney kaydı |
| `scripts/run_baseline.py` | Değişti | Deneyi komut satırından başlatır; Osman kendi deneyini ekleyecek |
| `src/rq1/consensus.py` | Değişti | 12 konsensüs kümesi |
| `src/clustering/runner.py` | Değişti | `select_k` küme boyutu şartına bakıyor |
| `configs/clustering/clustering.yaml` | Değişti | `min_cluster_share: 0.05`, `age_form_column: FORMTYPE` |
| `docs/decisions/ADR-004.md` | Değişti | %5 şartı, k'dan uzun konsensüs listesi kuralı |
| `docs/methodology/clustering_design.md` | Değişti | k seçimi ve yaş formu ölçüsü |
| `tests/unit/test_clustering_experiments.py` | Yeni | 9 test |
| `tests/unit/test_consensus.py` | Yeni | 12 test |
| `tests/unit/test_clustering.py` | Değişti | 5 yeni test |
| `docs/worklog/2026-12-14_kaan_kumeleme-deneyi-konsensus-yapilanlar.md` | Yeni | Bu rapor |
| `docs/ai_usage_log.md` | Değişti | Bu adımın AI kaydı |
| `results/tables/clu_full*.csv` (4 dosya) | Yeni | EXP-BASE-CLU-01 sonuç tabloları |
| `results/raw/EXP-BASE-CLU-01_*.csv` (2 dosya) | Yeni | Bütün çözümlerin metrikleri ve küme etiketleri |
| `experiments/registry.csv` | Değişti | EXP-BASE-CLU-01 kayıt satırı |

## 4. Kodlar

### 4.1 Tam küme kümeleme deneyi

```powershell
.venv\Scripts\python -m scripts.run_baseline --exp EXP-BASE-CLU-01
```

Adımlar: ham veri → ön işleme (1978 çocuğun tamamı) → PCA %80 → 3 algoritma × k = 2–8 → her algoritma için k seçimi → profiller ve oranlar → dosyalar → `experiments/registry.csv` satırı. Deney hata verirse kayıtta `failed` yazar.

| Çıktı | İçerik |
|---|---|
| `results/tables/clu_full.csv` | Algoritma başına seçilen k, küme boyutları, üç iç metrik, %5 şartı, öne çıkan algoritma |
| `results/tables/clu_full_profiles.csv` | Her kümenin en ayırt edici 20 değişkeni |
| `results/tables/clu_full_flourishing.csv` | Kümelere göre flourishing oranı |
| `results/tables/clu_full_age_forms.csv` | Kümelere göre yaş formu dağılımı |
| `results/raw/EXP-BASE-CLU-01_metrics.csv` | 21 çözümün hepsi (3 algoritma × 7 k) |
| `results/raw/EXP-BASE-CLU-01_labels.csv` | Her çocuğun küme etiketi; küçük kümelerin ARI'si bununla hesaplanacak |

`clu_full.csv`'deki `age_form_ari` sütunu, kümelerin yaş formuyla ne kadar örtüştüğünü tek sayıyla gösterir (1 = birebir aynı, 0 = ilişkisiz).

### 4.2 Küme boyutu şartı (ADR-004, madde 3)

Deney, her sütunu ayrı ayrı karıştırılmış veriyle denendi. Bu veride gerçek bir grup yapısı yoktur. Eski kural Ward'da şu çözümü seçti:

| Küme | Çocuk | Flourishing oranı |
|---|---|---|
| 0 | 1968 | 0,461 |
| 1 | 8 | 0,625 |
| 2 | 2 | 1,000 |

Yeni kural: en küçük kümesi en az 99 çocuk (%5) içeren çözümler arasında en yüksek Silhouette seçilir. Hiçbiri sağlamıyorsa çözüm "şartı sağlamıyor" (`meets_min_size = False`) diye raporlanır ve öne çıkarılmaz. Aynı denemede Ward artık bu şekilde işaretleniyor.

### 4.3 Konsensüs kümeleri (ADR-004, madde 1)

| Fonksiyon | Ne yapar |
|---|---|
| `build_consensus(log, technique, k, min_folds, n_folds)` | Bir teknik ve k için tam k değişkenlik liste |
| `consensus_sets(log, settings, n_folds)` | 12 kümenin hepsi |
| `consensus_features(sets, technique, k)` | Bir kümenin değişken adları |
| `write_consensus_sets(sets, cfg)` | `results/tables/consensus_sets.csv` |

Kural: önce en az 3 fold'da seçilenler, sonra diğerleri; iki grup da ortalama sıraya göre dizilir ve ilk k alınır. Bir fold'da seçilmeyen değişken o fold'da k + 1. sırada sayılır. `source` sütunu değişkenin hangi yolla girdiğini yazar. ADR-004 listenin k'dan uzun olduğu durumu yazmıyordu; bu da aynı kuralla çözüldü ve ADR'ye eklendi.

## 5. Testler

| # | Test | Neyi kontrol ediyor | Sonuç |
|---|---|---|---|
| 1 | test_missing_places_filled_by_mean_rank | Eksik yer ortalama sıraya göre doluyor (elle hesap: 1,8 ve 2,2) | passed |
| 2 | test_too_many_agreed_features_cut_to_k | Fazla değişken varsa en iyi k tanesi kalıyor | passed |
| 3 | test_agreement_comes_before_mean_rank | 3 fold şartı ortalama sıradan önce geliyor | passed |
| 4 | test_row_order_of_the_log_does_not_matter | Kayıttaki satır sırası sonucu değiştirmiyor | passed |
| 5–6 | test_missing_fold_rejected, test_incomplete_list_rejected | Eksik fold veya eksik liste hata veriyor | passed |
| 7–8 | test_bad_min_folds_rejected (0 ve 6) | Geçersiz fold sayısı reddediliyor | passed |
| 9 | test_unknown_fill_rule_rejected | Bilinmeyen tamamlama kuralı reddediliyor | passed |
| 10 | test_works_with_the_real_selection_module | Osman'ın `selection.py` çıktısıyla uçtan uca çalışıyor | passed |
| 11 | test_absent_set_rejected | Olmayan küme istenirse hata | passed |
| 12 | test_settings_match_the_decision | rq1.yaml ADR-004 ile aynı, toplam 12 küme | passed |
| 13 | test_summary_has_one_row_per_algorithm | Algoritma başına bir satır, tek öne çıkan algoritma | passed |
| 14 | test_no_headline_without_an_allowed_solution | Şartı sağlayan yoksa öne çıkan da yok | passed |
| 15 | test_metrics_cover_every_algorithm_and_k | 21 çözümün hepsi tabloda | passed |
| 16 | test_every_child_has_one_label_per_algorithm | Her çocuğun her algoritmada tek etiketi var | passed |
| 17 | test_flourishing_and_age_form_per_cluster | Bilinen grupta oran 1, tek yaş formu | passed |
| 18 | test_target_does_not_change_the_clusters | Hedef ters çevrilince kümeler değişmiyor | passed |
| 19 | test_age_form_shares_by_hand | Yaş formu payları elle hesapla aynı | passed |
| 20 | test_official_run_writes_every_file | 6 dosyanın hepsi yazılıyor, kayıt `done` | passed |
| 21 | test_failed_run_is_recorded | Hata olursa kayıt `failed` | passed |
| 22 | test_select_k_skips_solutions_with_tiny_clusters | 2 çocukluk kümeli en yüksek puan seçilmiyor | passed |
| 23–25 | test_smallest_allowed_cluster (1978, 140, 100) | Alt sınır 99, 7 ve 5 | passed |
| 26 | test_bad_min_cluster_share_rejected | Geçersiz pay reddediliyor | passed |

## 6. Doğrulama çıktıları

### 6.1 Testler ve deneme

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!

$ .venv\Scripts\python -m pytest -q
196 passed in 27.69s
```

Resmi deney akışı, reponun geçici bir kopyasında ve sütunları karıştırılmış veriyle denendi (14 saniye):

- Commit edilmemiş değişiklik varken deney başlamadı (`DirtyWorkingTreeError`).
- Commit sonrası 6 dosya ve kayıt satırı oluştu.
- Aynı deney numarası ikinci kez kabul edilmedi.

Konsensüs kodu, hedefi karıştırılmış bir seçimle gerçek boyutlarda denendi: 12 kümenin hepsinde tam k farklı değişken var (10, 25, 50, 100).

### 6.2 Gerçek veri sonucu (EXP-BASE-CLU-01)

Kaan tarafından 14 Aralık 2026 13:27'de, `9825bdd` commit'iyle çalıştırıldı. Kayıtta `dirty = False`, durum `done`. PCA 81 bileşenle varyansın %80,06'sını koruyor.

| Algoritma | Seçilen k | Küme boyutları | Silhouette | Davies–Bouldin | Calinski–Harabasz | Yaş formu ARI | Öne çıkan |
|---|---|---|---|---|---|---|---|
| K-Means | 2 | 542 / 1436 | 0,3005 | 1,4315 | 726,6 | 0,505 | Evet |
| Ward | 2 | 541 / 1437 | 0,2993 | 1,4282 | 725,4 | 0,504 | Hayır |
| Gaussian Mixture | 2 | 542 / 1436 | 0,3005 | 1,4315 | 726,6 | 0,505 | Hayır |

K-Means ve Gaussian Mixture etiketleri birebir aynı. Puanlar eşit olduğu için ayar dosyasında önce gelen K-Means öne çıktı.

| Küme (K-Means) | Çocuk | Yaş formu | Flourishing oranı |
|---|---|---|---|
| 0 | 542 | Hepsi 0–5 yaş | 268 / 542 = %49,4 |
| 1 | 1436 | 710 çocuk 6–11, 726 çocuk 12–17 yaş | 646 / 1436 = %45,0 |

**Kümeler yaş formunu gösteriyor.** `clustering_design.md`'de önceden yazılan risk gerçekleşti:

- Küme 0, 0–5 yaş formunu dolduran 542 çocukla birebir aynı. ARI'nin 1 yerine 0,505 olmasının nedeni, yaş formunun 3, kümelerin 2 grup olması.
- En ayırt edici 20 değişkenin 20'si de en az bir yaş formuna hiç sorulmayan sorular. 778 değişkenin 234'ü böyle.
- K-Means k = 3'te üç kümeyi üç yaş formuyla birebir eşleştiriyor (Silhouette 0,149).

**%5 şartının etkisi.** Ward'da en yüksek Silhouette k = 3'teydi (0,3067), ama en küçük kümesi 83 çocuk olduğu için seçilmedi. Şart olmasaydı öne çıkan çözüm bu olurdu. Bu 83 çocuğun hepsi 0–2 yaşında (veride bu yaşta 84 çocuk var), yani bu çözüm de yaşa göre ayrışıyor ve yukarıdaki sonuç değişmiyor. Şart, deney çalıştırılmadan önce commit edilmişti.

**Bağımsız kontrol.** Üç çözüm `src/clustering` kullanılmadan, doğrudan scikit-learn ile yeniden hesaplandı. Etiketler aynı (ARI 1,0), üç metrikte fark 0. Yaş formu ve flourishing sayıları ham veriden ayrıca sayıldı.

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Çözüm sayısı | 21 (3 × 7) | 21 | Evet |
| Etiket satırı | 5934 (3 × 1978) | 5934 | Evet |
| Profil satırı | Küme başına 20 | Küme başına 20 | Evet |
| Konsensüs kümesi | 12, her biri tam k | 12, her biri tam k | Evet |
| Denemede seçilen çözümler yorumlanabilir | Evet | Eski kural 2 çocukluk küme seçti | Hayır (kural düzeltildi) |
| Gerçek kümeler çocukların durumunu gösteriyor | Evet | Yaş formunu gösteriyor | Hayır (önceden yazılmış risk) |

## 8. Varsayımlar ve sınırlamalar

- **%5 bir uzlaşma değeri.** Gerçekten küçük ama anlamlı bir grup ayrı küme olarak seçilemez. Elenen çözümler metrik tablosunda görünür.
- **Kural sonuçlardan önce eklendi.** %5 şartı `9825bdd` ile commit edildi, deney ondan sonra çalıştırıldı; gerekçe karıştırılmış veriden geldi.
- **Kümeler yaşa göre ayrışıyor.** "Uygulanamaz" cevabı `-1` olarak kaldığı için bir yaş grubuna sorulmayan sorular kümeleri belirliyor. Flourishing oranları arasındaki 4,5 puanlık fark da bu yüzden çocukların durumuna göre değil, yaş grubuna göre yorumlanmalı.
- **Ön işleme tüm çocuklara uyduruluyor.** Kümelemede eğitim/test ayrımı yok, bu sızıntı değildir.
- **Küme numaraları anlam taşımaz.** Kümelere adlar, profiller yorumlanırken verilecek.

## 9. Açık konular ve sonraki adımlar

- **Kaan:** yaş etkisi dışındaki çocuk profillerini görmek için ek bir analiz yapılıp yapılmayacağına karar verilecek. Ana sonuç ve ADR-004 kriteri değişmeyecek.
- **Kaan:** `stability.py` ve `e1.yaml` (Extension 1).
- **Osman:** `scripts/run_baseline.py` artık main'de; EXP-BASE-CLS-01 fonksiyonu `EXPERIMENTS` sözlüğüne eklenecek.
- **Osman:** seçim kaydı (`selection_log.csv`) gelince `consensus_sets` gerçek veride çalışır.

## 10. Nasıl tekrar üretilir

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m pytest -q
```

Beklenen: ruff "All checks passed!", "196 passed". Deney kaydı aynı numarayı ikinci kez kabul etmez; sonuç, `9825bdd` commit'inde aynı komutla yeniden üretilebilir.

## 11. AI kullanımı

Kod, testler, ADR-004 ekleri ve bu rapor Claude Code ile taslak olarak hazırlandı. Rapordaki sayılar bu oturumda çalıştırılan komutların çıktılarından alındı. %5 şartını ekleme kararını Kaan verdi.

Kaan'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest çıktısı (196 passed)
- [x] ADR-004'teki iki ek (madde 1 ve madde 3)

## 12. Commit bilgisi

- Kod, testler ve ADR-004 ekleri: `9825bdde22f0208075144b61a5112eeac46d2ec3` (kısa: `9825bdd`), "feat: full-set clustering experiment, consensus sets and 5 percent cluster size rule", 14 Aralık 2026 13:24, `main`'e push edildi. CI yeşil (196 test).
- Deney sonuçları ve bu raporun güncellemesi: `852ea8e2ba80cc1884665bb38d1bdecdb19463fc` (kısa: `852ea8e`), "exp: EXP-BASE-CLU-01 full-set clustering results", 14 Aralık 2026 13:36.
