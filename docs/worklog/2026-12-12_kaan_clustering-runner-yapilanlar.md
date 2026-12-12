# Çalışma Raporu — Kaan (K4) — 12 Aralık 2026 — Kümeleme motoru

## 1. Özet

Bu adımda kümeleme motoru (`src/clustering/runner.py`) yazıldı ve sentetik veriyle test edildi. Motor veriyi PCA ile varyansın %80'ini koruyacak şekilde indiriyor; K-Means, Ward ve Gaussian Mixture'ı k = 2–8 için çalıştırıyor; Silhouette, Davies–Bouldin ve Calinski–Harabasz ölçüyor; k'yı en yüksek Silhouette ile seçiyor. Ayarlar yeni `configs/clustering/clustering.yaml` dosyasında. 14 yeni test yazıldı; TU-11 dahil hepsi geçti. Tüm repoda 90 testin 90'ı geçiyor, ruff temiz. Gerçek veride çalıştırma ön işleme (`preprocess.py`) bitince yapılacak.

## 2. Bağlam

- Proje kapsamı RQ1 + Extension 1. RQ1, küçük değişken kümeleriyle kümeleme sonuçlarının tam kümeye yakın olup olmadığını da soruyor; bu motor her iki durumda da kullanılacak.
- K4 (Kaan) kümelemeden sorumlu. Bugünün görev listesinde "vakit kalırsa: `runner.py` (sahte veriyle test)" olarak yer alıyordu.
- Önceki adımlar: veri yükleme ve özel kodlar (`4371f0e`), fold'lar (`f2f1838`), sütun dışlama (`143d989`, 778 geçerli değişken).
- Gerçek veride çalışması için gerekenler: Halil'in `feature_types.csv`'si → Kaan'ın `preprocess.py`'si (eksik doldurma ve ölçekleme) → bu motor.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/clustering/runner.py` | Değişti | `load_clustering_settings`, `check_settings`, `reduce_dimensions`, `cluster_labels`, `run_clustering`, `select_k` |
| `configs/clustering/clustering.yaml` | Yeni | Kümeleme ayarları: PCA varyansı, algoritmalar, k aralığı, K-Means tekrar sayısı, GMM kovaryans tipi |
| `configs/shared/base.yaml` | Değişti | `paths.clustering_config` eklendi (yollar yalnızca base.yaml'dan okunur) |
| `tests/unit/test_clustering.py` | Yeni | Sentetik veriyle 14 birim testi (TU-11) |
| `docs/worklog/2026-12-12_kaan_clustering-runner-yapilanlar.md` | Yeni | Bu çalışma raporu |
| `docs/ai_usage_log.md` | Değişti | Bu adımın AI kullanım kaydı |

## 4. Kodlar

### 4.1 Ayarlar: `configs/clustering/clustering.yaml`

| Ayar | Değer | Kaynak |
|---|---|---|
| `pca_variance` | 0.80 | Uygulama planı (kümeleme tasarımı, #12) |
| `algorithms` | kmeans, ward, gmm | Uygulama planı |
| `k_min`, `k_max` | 2, 8 | Uygulama planı (EXP-BASE-CLU-01) |
| `kmeans_n_init` | 10 | Uygulama planı |
| `gmm_covariance_type` | full | scikit-learn varsayılanı; açıkça yazıldı |

Seed `base.yaml`'dan (42) gelir. Kodda sabit sayı yoktur. Tek istisna kümeleme için matematiksel alt sınır olan "k en az 2" kontrolü.

### 4.2 `load_clustering_settings(cfg)` ve `check_settings(settings)`

- **Amaç:** Ayar dosyasını `cfg["paths"]["clustering_config"]`'ten okumak ve doğrulamak.
- **Hata durumları:** `ValueError`: anahtar eksikse, `pca_variance` (0, 1] dışındaysa, algoritma listesi boşsa ya da bilinmeyen bir ad içeriyorsa, `2 <= k_min <= k_max` sağlanmıyorsa, `kmeans_n_init < 1` ise.

### 4.3 `reduce_dimensions(X, settings, seed) -> (Z, pca)`

- **Amaç:** Veriyi, varyansın `pca_variance` kadarını koruyan bileşenlere indirmek.
- **Tasarım kararları:** `svd_solver="full"` kullanılıyor; bileşen sayısı varyans oranından otomatik belirleniyor. PCA tüm satırlara uygulanıyor; kümelemede fold yok ve hedef kullanılmıyor.

### 4.4 `cluster_labels(Z, algorithm, k, settings, seed) -> labels`

- **Amaç:** Tek bir algoritmayı tek bir k ile çalıştırıp etiketleri döndürmek.
- **Algoritmalar:**
  - `KMeans(n_init=10, random_state=seed)`,
  - `AgglomerativeClustering(linkage="ward")` (deterministik, seed kullanmaz),
  - `GaussianMixture(covariance_type="full", random_state=seed)`.
- **Hata durumları:** Bilinmeyen algoritma adında `ValueError`.

### 4.5 `run_clustering(X, cfg, settings=None) -> ClusteringResult`

- **Amaç:** Her algoritma ve her k için kümeleri bulup ölçmek.
- **Girdi:** Ön işlemeden geçmiş (eksikleri doldurulmuş, ölçeklenmiş) sayısal değişkenler. Girdi değiştirilmez.
- **Çıktı:** `ClusteringResult` adlı bir veri yapısı. Alanları:
  - `metrics`: her (algoritma, k) için bir satır; `n_clusters_found`, en küçük ve en büyük küme boyutu, `silhouette`, `davies_bouldin`, `calinski_harabasz`,
  - `labels`: (algoritma, k) → etiketler,
  - `n_components`,
  - `explained_variance`.
- **Hata durumları:** `ValueError`:
  - hedef ya da kimlik sütunu girdide varsa,
  - sayısal olmayan sütun varsa,
  - eksik ya da sonsuz değer varsa,
  - satır sayısı `k_max`'tan fazla değilse.
- **Tasarım kararları:**
  - Hedef kümelemeye asla girmez (proje tanımı s. 2: etiket kümeleri kurmak için kullanılamaz). Hedef ancak sonradan, kümelerin yorumlanmasında kullanılır.
  - Bir algoritma k'dan az küme bulursa (örneğin GMM'de boş kalan bir bileşen), bu `n_clusters_found`'da görünür. Tek küme kalırsa metrikler NaN olur.
  - Metrikler, kümelemenin yapıldığı PCA uzayında hesaplanır.

### 4.6 `select_k(metrics) -> DataFrame`

- **Amaç:** Her algoritma için k'yı seçmek: en yüksek Silhouette; eşitlikte küçük k (uygulama planındaki kural).
- **Çıktı:** Algoritma başına bir satır, algoritmaların ilk geçtiği sırada.

## 5. Testler

| # | Test dosyası | Test adı | Neyi kontrol ediyor | Neden önemli | Beklenen sonuç | Gerçek sonuç |
|---|---|---|---|---|---|---|
| 1 | tests/unit/test_clustering.py | test_real_settings_file | Gerçek ayar dosyası okunuyor; değerler planla aynı | Ayarlar tek kaynaktan gelmeli | kmeans/ward/gmm, k 2–8, PCA 0.80, n_init 10 | passed |
| 2 | tests/unit/test_clustering.py | test_every_algorithm_and_k_measured | Her (algoritma, k) için bir metrik satırı ve etiket var mı | Eksik koşu fark edilmeli | 3 × 7 = 21 satır | passed |
| 3 | tests/unit/test_clustering.py | test_metric_ranges | Silhouette ∈ [-1, 1], DB ≥ 0, CH > 0 | TU-11 metrik aralıkları | Hepsi aralıkta | passed |
| 4 | tests/unit/test_clustering.py | test_three_blobs_give_k3_and_high_ari | 3 kümeli sentetik veride seçilen k ve ARI | TU-11: motor bilinen yapıyı bulmalı | Her algoritmada k = 3, ARI > 0,9 | passed |
| 5 | tests/unit/test_clustering.py | test_pca_keeps_required_variance | Korunan varyans ≥ 0,80; bileşen sayısı mantıklı | PCA ayarı doğru uygulanmalı | ≥ 0,80 | passed |
| 6 | tests/unit/test_clustering.py | test_same_seed_same_labels | Aynı seed ile etiketler aynı mı | Tekrar üretilebilirlik | Aynı | passed |
| 7 | tests/unit/test_clustering.py | test_target_column_rejected | Hedef girdideyse hata | TU-11 negatif testi; hedef kümelemeye girmemeli | ValueError | passed |
| 8 | tests/unit/test_clustering.py | test_id_column_rejected | Kimlik girdideyse hata | Kimlik bir değişken değil | ValueError | passed |
| 9 | tests/unit/test_clustering.py | test_missing_values_rejected | Eksik değerde hata | Kümeleme ön işlenmiş veri ister | ValueError | passed |
| 10 | tests/unit/test_clustering.py | test_non_numeric_column_rejected | Metin sütununda hata | Metin sütunu (`nomObesity6to17_23`) önce sayıya çevrilmeli | ValueError | passed |
| 11 | tests/unit/test_clustering.py | test_unknown_algorithm_rejected | Bilinmeyen algoritma adında hata | Yazım hatası fark edilmeli | ValueError | passed |
| 12 | tests/unit/test_clustering.py | test_bad_k_range_rejected | k_min = 1 olunca hata | Geçersiz ayar fark edilmeli | ValueError | passed |
| 13 | tests/unit/test_clustering.py | test_input_not_modified | Girdi tablo değişiyor mu | Yan etki yok | Aynı kalır | passed |
| 14 | tests/unit/test_clustering.py | test_select_k_prefers_smaller_k_on_tie | Eşit Silhouette'te küçük k seçiliyor mu | Plandaki seçim kuralı | kmeans → 3, ward → 2 | passed |

## 6. Doğrulama çıktıları

Ortam: Python 3.11.9 (.venv), pandas 3.1.2, numpy 2.4.6, scikit-learn 1.9.1, pytest 9.2.0, ruff 0.17.7.

**ruff**

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!
```

İlk çalıştırmada ruff bir bulgu (RUF046: gereksiz `int(...)`) ve bir biçim farkı verdi; ikisi de düzeltildi. Yukarıdaki çıktı son çalıştırmadır. `ruff format --check` iki dosya için temiz.

**pytest**

```text
$ .venv\Scripts\python -m pytest tests/unit/test_clustering.py -v
...
============================= 14 passed in 5.37s ==============================

$ .venv\Scripts\python -m pytest tests -q
90 passed in 10.33s
```

90 testin 76'sı önceki adımlardan, 14'ü bu adımdan.

**Sentetik veride sonuç** (300 satır, 10 değişken, 3 küme; `make_blobs(random_state=0)`)

```text
PCA bileşen: 2, korunan varyans: 0.9385
algorithm  k  n_clusters_found  min_cluster_size  max_cluster_size  silhouette  davies_bouldin  calinski_harabasz  ARI
   kmeans  3                 3               100               100      0.8907          0.1538          8317.9195  1.0
     ward  3                 3               100               100      0.8907          0.1538          8317.9195  1.0
      gmm  3                 3               100               100      0.8907          0.1538          8317.9195  1.0
metrik satırı: 21
```

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Seçilen k (3 kümeli sentetik veri) | 3 | 3 (üç algoritmada da) | Evet |
| ARI | > 0,9 | 1,0 | Evet |
| Silhouette aralığı | [-1, 1] | Hepsi aralıkta | Evet |
| Davies–Bouldin | ≥ 0 | Hepsi ≥ 0 | Evet |
| Korunan varyans | ≥ 0,80 | 0,9385 | Evet |
| Hedef girdide | ValueError | ValueError | Evet |
| Aynı seed | Aynı etiketler | Aynı | Evet |
| Gerçek veride çalıştırma | — | Yapılmadı (ön işleme bekleniyor) | — |

## 8. Varsayımlar ve sınırlamalar

- **Gerçek veride henüz denenmedi.** Motor eksiksiz ve ölçeklenmiş sayısal veri istiyor; bunu `preprocess.py` üretecek. Ham ya da yalnızca kodları eşlenmiş veri verilirse motor bilerek hata veriyor.
- **GMM'in gerçek verideki süresi bilinmiyor.** 778 değişkende %80 varyans için kaç PCA bileşeni gerekeceği ve tam kovaryanslı GMM'in süresi gerçek veride ölçülmeli. Gerekirse `gmm_covariance_type` ayardan değiştirilebilir.
- **Metrikler PCA uzayında:** Kümeleme ve ölçüm aynı uzayda yapılıyor; plan bunu öngörüyor.
- **Ward büyük veride bellek kullanır:** 1978 satır için sorun beklenmiyor.
- **Ayar değerleri plandan:** PCA %80, k = 2–8 ve `n_init` = 10 uygulama planından alındı. `docs/methodology/clustering_design.md` henüz yalnızca başlıklardan oluşuyor.

## 9. Açık konular ve sonraki adımlar

- **Kaan (K1):** `preprocess.py` (Halil'in `feature_types.csv`'si gelince). Kümeleme için aynı hat kullanılacak: eksik doldurma, ölçekleme, metin sütununun sayıya çevrilmesi.
- **Kaan (K4):**
  - Gerçek veride ilk koşu (EXP-BASE-CLU-01, `scripts/run_baseline.py`'nin kümeleme kısmı).
  - `src/clustering/profiles.py`: küme profilleri ve kümelere göre flourishing oranı.
  - `docs/methodology/clustering_design.md` dosyasının doldurulması.
- **Herkes:** `base.yaml`'a `paths.clustering_config` eklendi; mevcut anahtarlar değişmedi.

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

Beklenen: ruff "All checks passed!", pytest "90 passed".

## 11. AI kullanımı

Bu adımdaki `runner.py`, `clustering.yaml`, `base.yaml`'daki yol satırı, testler ve bu rapor Claude Code ile taslak olarak hazırlandı; Kaan tarafından incelendi ve çalıştırıldı. Rapordaki tüm sayılar Claude Code oturumunda çalıştırılan komutların gerçek çıktılarından alındı.

Kaan'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest çıktısı (90 passed; 14'ü bu adımın)
- [x] Sentetik veride seçilen k = 3 ve ARI = 1,0
- [x] Ayar dosyasındaki değerler (PCA 0.80, k 2–8, n_init 10)

## 12. Commit bilgisi

Commit: `07554f2f49f78ad6aab23f5c712942a26927d501` (kısa: `07554f2`), "feat: clustering runner with config and tests; fill AI log, e1 owner, exclusion worklog", 12 Aralık 2026 16:54, `main`'e push edildi. Bu commit, bu rapordaki dosyaların hepsini içerir.
