# Çalışma Raporu — Kaan (K4) — 14 Aralık 2026 — Ek kümeleme analizi

## 1. Özet

EXP-BASE-CLU-01'in kümeleri çocukların durumunu değil, yaş formunu gösterdi. Yaş dışındaki profilleri görebilmek için ek bir deney hazırlandı (EXP-BASE-CLU-02): en az bir yaş formuna hiç sorulmayan 234 değişken çıkarılıyor, kalan 544 değişkenle aynı kümeleme bir kez tekrarlanıyor. 2 yeni test yazıldı, tüm repoda 198 test geçti, ruff temiz. Deney gerçek veride bir kez çalıştırıldı (bölüm 6.2): kümeler artık yaşı göstermiyor (yaş formu ARI'si 0,505'ten 0,01'in altına indi), sağlık ve aile koşullarına göre ayrışıyor. Ayrışma zayıf; K-Means kümeleri farklı başlangıçlarda büyük ölçüde korunuyor, Gaussian Mixture kümeleri korunmuyor.

## 2. Bağlam

- Proje tanımı "benzer profilli çocuk grupları" ve ana küme profillerinin yorumunu istiyor. Yalnızca yaşa göre ayrışan kümeler bunun için yetersiz.
- Önceki adım: `docs/worklog/2026-12-14_kaan_kumeleme-deneyi-konsensus-yapilanlar.md`, bölüm 6.2.
- Ek analizin yapılmasına Kaan karar verdi. Kuralı, deney çalıştırılmadan ADR-004'ün "Ek analiz" bölümüne yazıldı.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/clustering/experiments.py` | Değişti | EXP-BASE-CLU-02 ve değişkenleri ayıklayan `form_specific_features` |
| `scripts/run_baseline.py` | Değişti | Yeni deney numarası |
| `tests/unit/test_clustering_experiments.py` | Değişti | 2 yeni test |
| `docs/decisions/ADR-004.md` | Değişti | "Ek analiz" bölümü; kriter aynı |
| `docs/methodology/clustering_design.md` | Değişti | İlk sonuç ve ek analiz notu |
| `docs/worklog/2026-12-14_kaan_ek-kumeleme-analizi-yapilanlar.md` | Yeni | Bu rapor |
| `docs/ai_usage_log.md` | Değişti | Bu adımın AI kaydı |
| `results/tables/clu_shared*.csv` (5 dosya) | Yeni | EXP-BASE-CLU-02 sonuç tabloları ve çıkarılan 234 değişken |
| `results/raw/EXP-BASE-CLU-02_*.csv` (2 dosya) | Yeni | Bütün çözümlerin metrikleri ve küme etiketleri |
| `experiments/registry.csv` | Değişti | EXP-BASE-CLU-02 kayıt satırı |

## 4. Kodlar

```powershell
.venv\Scripts\python -m scripts.run_baseline --exp EXP-BASE-CLU-02
```

- **Değişken kuralı:** Bir değişken, en az bir yaş formunda (0–5, 6–11, 12–17) çocukların hepsi için `-1` ise çıkarılır. Çıkanlar ve her formdaki `-1` payları `results/tables/clu_shared_excluded_features.csv` dosyasına yazılır.
- **Eşik hassas değil:** Sınır %100 yerine %90 alınsa da aynı 234 değişken çıkıyor.
- **Geri kalan her şey aynı:** ön işleme, PCA, algoritmalar, k seçimi, %5 şartı ve çıktı tabloları (`clu_shared*.csv`).
- **Tek sefer çalıştırılır.** Sonuç yine yaşı gösterirse öyle raporlanır; değişken listesi sonuca göre değiştirilmez.

## 5. Testler

| # | Test | Neyi kontrol ediyor | Sonuç |
|---|---|---|---|
| 1 | test_form_specific_features_by_hand | Hiç sorulmayan değişken bulunuyor; kısmen sorulan ve yalnızca eksik olan çıkarılmıyor | passed |
| 2 | test_shared_questions_run_leaves_out_form_specific_features | Çıkarılan değişken kümelemeye girmiyor, listesi dosyaya yazılıyor | passed |

## 6. Doğrulama çıktıları

### 6.1 Testler ve deneme

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!

$ .venv\Scripts\python -m pytest -q
198 passed in 25.71s
```

- Düzenlenen kod, EXP-BASE-CLU-01'in 6 sonuç dosyasını birebir aynı üretti. Resmi sonuç geçerliliğini koruyor.
- Deney akışı reponun geçici bir kopyasında, her yaş formunun içinde karıştırılmış veriyle uçtan uca denendi (10 saniye): 7 dosya ve kayıt satırı oluştu, 234 değişken çıkarıldı.

### 6.2 Gerçek veri sonucu (EXP-BASE-CLU-02)

Kaan tarafından 14 Aralık 2026'da, `74ac830` commit'iyle bir kez çalıştırıldı. Kayıtta `dirty = False`, durum `done`. PCA 91 bileşenle varyansın %80,04'ünü koruyor.

| Algoritma | Seçilen k | Küme boyutları | Silhouette | %5 şartı | Yaş formu ARI | Öne çıkan |
|---|---|---|---|---|---|---|
| K-Means | 2 | 934 / 1044 | 0,052 | Sağlıyor | 0,005 | Hayır |
| Ward | 2 | 1895 / 83 | 0,223 | Sağlamıyor | 0,024 | Hayır |
| Gaussian Mixture | 3 | 1062 / 600 / 316 | 0,056 | Sağlıyor | 0,010 | Evet |

Ward'ın 83 çocukluk kümesinin hepsi 0–2 yaşında. Bu yaşa sorulmayan bazı sorular 3–5 yaşa sorulduğu için aynı formda kalıyor ve listede duruyor.

**K-Means kümeleri:**

| Özellik | Küme 0 (934 çocuk) | Küme 1 (1044 çocuk) |
|---|---|---|
| Flourishing oranı | %52,9 | %40,2 |
| Ortalama yaş | 9,1 | 9,7 |
| Güncel sağlık sorunu sayısı (24 sorundan) | 3,3 | 6,0 |
| İşlev güçlüğü sayısı (12 güçlükten) | 0,8 | 2,0 |
| En az 2 olumsuz çocukluk deneyimi (ACE) | %15,4 | %50,0 |
| Aile geliri / yoksulluk sınırı, ortanca | %309 | %212 |

Küme 1'de sağlık sorunları, işlev güçlükleri ve olumsuz deneyimler daha fazla, gelir daha düşük; flourishing oranı da 12,7 puan daha düşük. Bu bir ilişkidir, neden-sonuç değildir.

**Gaussian Mixture kümeleri:**

| Özellik | Küme 0 (1062) | Küme 1 (600) | Küme 2 (316) |
|---|---|---|---|
| Flourishing oranı | %45,9 | %41,8 | %55,7 |
| Güncel sağlık sorunu sayısı | 4,4 | 6,1 | 3,4 |
| En az 2 olumsuz çocukluk deneyimi | %20,3 | %61,2 | %26,1 |
| Aile geliri / yoksulluk sınırı, ortanca | %337 | %170 | %229 |
| Son 12 ayda doktora gitmemiş | %0,0 | %1,8 | %53,2 |

**Kümeler farklı başlangıçlarda korunuyor mu?** Her algoritma 20 farklı seed ile yeniden çalıştırıldı ve resmi etiketlerle ARI hesaplandı:

| Deney | Algoritma | Ortanca ARI | En düşük | ARI ≥ 0,9 olan |
|---|---|---|---|---|
| EXP-BASE-CLU-01 | K-Means, k = 2 | 1,00 | 1,00 | 20 / 20 |
| EXP-BASE-CLU-01 | Gaussian Mixture, k = 2 | 1,00 | 1,00 | 20 / 20 |
| EXP-BASE-CLU-02 | K-Means, k = 2 | 0,95 | 0,70 | 11 / 20 |
| EXP-BASE-CLU-02 | Gaussian Mixture, k = 3 | 0,25 | 0,22 | 1 / 20 |

- Ana deneyin (EXP-BASE-CLU-01) etiketleri seed'den bağımsız. RQ1 karşılaştırmasının referansı sağlam.
- Ek analizde kural Gaussian Mixture'ı öne çıkarıyor, ama üç kümesi seed değişince dağılıyor. Bu yüzden profil yorumu K-Means'e dayandırılmalı, Gaussian Mixture bu notla verilmeli.

**Bağımsız kontrol.** Çıkarılan 234 değişken ve üç çözüm `src/clustering` kullanılmadan yeniden hesaplandı: etiketler aynı (ARI 1,0), metriklerde fark 0.

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Çıkan / kalan değişken | 232 / 546 (ilk sayım) | 234 / 544 | Hayır (ilk sayım, her yaşta neredeyse hiç cevabı olmayan K6Q13A ve K6Q13B'yi atlamıştı) |
| EXP-BASE-CLU-01 dosyaları | Aynı | Aynı | Evet |
| Yaş etkisi azalır | 0,505'ten küçük | 0,005–0,024 | Evet |
| Öne çıkan çözüm kararlı | Evet | Gaussian Mixture seed'e bağlı | Hayır |

## 8. Varsayımlar ve sınırlamalar

- **Keşif amaçlı.** İlk sonuç görüldükten sonra eklendi; raporda böyle adlandırılacak. RQ1 karşılaştırmasının referansı EXP-BASE-CLU-01 olarak kalır.
- **Yaş etkisi azalır, tamamen kalkmaz.** Yaşın kendisi ve yaşla değişen sorular (örneğin okul, gelişim) 544 değişkenin içinde. Denemede, yaş dışında hiçbir yapısı olmayan veride kümeler yine yaşa göre ayrıştı (Silhouette 0,040). Gerçek sonuç bu değerle ve `age_form_ari` ile birlikte okunmalı.
- **Ayrışma zayıf.** Silhouette 0,05 civarında; denemedeki yapısız veride 0,04'tü. Kümeler keskin sınırlı gruplar değil, birbirine karışan eğilimlerdir.
- **Seçici veri.** Çocukların 1835'i (%92,8) özel sağlık ihtiyacı olarak işaretli (`SC_CSHCN` = 1). Profiller ABD'deki bütün çocuklara genellenemez.
- **20 seed kontrolünün kodu repoda değil.** Rapora girecekse script olarak eklenmeli.

## 9. Açık konular ve sonraki adımlar

- **Kaan:** küme şekilleri ve `reports/draft/results_clustering.md`; 20 seed kontrolünün script'i.
- **Sude ve Halil:** %92,8'lik özel sağlık ihtiyacı oranı Data bölümüne sınırlılık olarak yazılmalı.
- **Kaan:** `stability.py` ve `e1.yaml` (Extension 1).

## 10. Nasıl tekrar üretilir

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m pytest -q
```

Beklenen: ruff "All checks passed!", "198 passed".

## 11. AI kullanımı

Kod, testler, ADR-004'teki "Ek analiz" bölümü ve bu rapor Claude Code ile taslak olarak hazırlandı. Sayılar bu oturumda çalıştırılan komutların çıktılarından alındı.

Kaan'ın kontrol ettiği çıktılar:

- [x] pytest çıktısı (198 passed)
- [x] ADR-004 "Ek analiz" bölümü

## 12. Commit bilgisi

- Kod, testler ve ADR-004 "Ek analiz": `74ac830a455a1ce73a0cbe5355d7b0db0fc41482` (kısa: `74ac830`), "feat: exploratory clustering with questions asked in every age form", 14 Aralık 2026 13:37.
- Deney sonuçları ve bu raporun güncellemesi: sonraki commit.
