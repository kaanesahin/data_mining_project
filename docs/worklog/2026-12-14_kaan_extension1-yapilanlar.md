# Çalışma Raporu — Kaan (K4) — 14 Aralık 2026 — Extension 1 kodu (hazırlık)

## 1. Özet

Extension 1'in kodu yazıldı: fold'lar ve teknikler arası Jaccard, çekirdek küme ve iki kıyas (rastgele seçim, karışık etiket). Gerçek değerler RQ1'in seçim kaydından okunuyor. 24 yeni test yazıldı, tüm repoda 222 test geçti, ruff temiz. Deney (EXP-E1-01) gerçek veride çalıştırılmadı, çünkü Osman'ın seçim kaydını (EXP-RQ1-SEL-01) bekliyor. Denemede, Random Forest'ın etiketler karışıkken bile her fold'da benzer değişkenleri seçtiği görüldü (bölüm 6.2). Karışık etiket kıyası bu yüzden, gerçek sonuç görülmeden eklendi.

## 2. Bağlam

- Görev listesi (14 Aralık): Kaan 3.
- Proje tanımı: "Do the feature selection techniques choose the same variables across CV folds and across techniques? Report the overlap (Jaccard index) and identify a core set chosen by all techniques."
- Dayandığı işler: `src/rq1/consensus.py` (`9825bdd`), Osman'ın `selection.py` modülü (`7fdbffc`), Sude'nin veri sözlüğü (`a1388f8`).

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `src/extension1/stability.py` | Değişti | Jaccard, çekirdek küme, iki kıyas, resmi deney |
| `scripts/run_e1.py` | Değişti | Deneyi komut satırından başlatır |
| `configs/extension1/e1.yaml` | Değişti | `random_repeats: 1000`, `shuffled_repeats: 5` |
| `configs/shared/base.yaml` | Değişti | `paths.extension1_config` satırı |
| `src/rq1/consensus.py` | Değişti | `read_selection_log`: seçim kaydını okur ve doğrular |
| `tests/unit/test_stability.py` | Yeni | 24 test |
| `docs/worklog/2026-12-14_kaan_extension1-yapilanlar.md` | Yeni | Bu rapor |
| `docs/ai_usage_log.md` | Değişti | Bu adımın AI kaydı |

## 4. Kodlar

```powershell
.venv\Scripts\python -m scripts.run_e1 --exp EXP-E1-01
```

### 4.1 Ne hesaplanıyor

| Ölçü | Nasıl |
|---|---|
| Fold içi Jaccard | Aynı teknik ve k için 5 fold'un 10 çifti, ortalaması |
| Teknikler arası Jaccard | Aynı fold ve k'da 3 teknik çifti, 5 fold'un ortalaması |
| Çekirdek küme | Üç tekniğin konsensüs kümelerinin kesişimi, her k için |
| Rastgele kıyas | Rastgele iki k'lık kümenin beklenen Jaccard'ı (kesin formül) ve 1000 denemenin %95'lik sınırı |
| Karışık etiket kıyası | Aynı seçim, etiketler her fold'un içinde karıştırılarak 5 kez tekrarlanır; ortalaması ve en yükseği |

Jaccard = ortak değişken sayısı / toplam farklı değişken sayısı. 1 aynı küme, 0 hiç ortak yok demektir.

**İki kıyas nasıl okunur:** Rastgele kıyas "şans eseri ne kadar örtüşürdü" sorusunu, karışık etiket kıyası "hedefle hiç ilgisi olmasa teknik yine ne kadar örtüşürdü" sorusunu yanıtlar. Gerçek değer karışık etiketin belirgin üstündeyse seçim hedefle ilgilidir.

### 4.2 Çıktılar

| Dosya | İçerik |
|---|---|
| `results/tables/e1_jaccard.csv` | 24 satır: 12 fold içi, 12 teknikler arası; iki kıyas aynı satırda |
| `results/tables/core_set.csv` | Çekirdek değişkenler, sözlük açıklaması, her teknikte kaç fold'da seçildiği |
| `results/tables/core_set_sizes.csv` | Her k için çekirdek küme boyutu ve iki kıyastaki boyut |
| `results/tables/consensus_sets.csv` | 12 konsensüs kümesi |
| `results/raw/EXP-E1-01_pairs.csv` | 180 çiftin tek tek Jaccard'ı |
| `results/raw/EXP-E1-01_shuffled_selection.csv` | Karışık etiketli 5 seçimin kaydı (13875 satır) |

### 4.3 Tasarım kararları

- **Ayarlar tek yerde.** Teknikler, k değerleri ve 3 fold kuralı `rq1.yaml`'dan okunur; `e1.yaml`'da tekrar yazılmaz. Böylece iki çalışma farklı değer kullanamaz.
- **`agreed_in_all` sütunu.** Konsensüs kümeleri k'ya tamamlandığı için bir değişken çekirdeğe yalnızca boşluk doldurarak da girebilir. Bu sütun, değişkenin üç teknikte de en az 3 fold'da seçildiğini gösterir.
- **Etiketler fold'un içinde karıştırılır.** Böylece her fold'un sınıf dağılımı aynı kalır, yalnızca hedefle bağ kopar.
- **5 karıştırma.** Tek karıştırma yetersiz: Random Forest'ta k = 10 değeri 5 karıştırmada 0,615 ile 0,776 arasında değişti. Osman'ın `run_selection` fonksiyonu değiştirilmeden kullanılır.
- **Kayıt doğrulanır.** Seçim kaydı yoksa, eksikse, iki deneyden geliyorsa ya da dışlanan bir değişken içeriyorsa kod hata verir.

## 5. Testler

| # | Test | Neyi kontrol ediyor | Sonuç |
|---|---|---|---|
| 1–2 | test_jaccard_by_hand, test_jaccard_of_two_empty_sets_rejected | {a,b} ve {b,c} = 1/3, aynı = 1, ayrık = 0; iki boş küme hata veriyor (TU-09) | passed |
| 3 | test_within_and_across_means_by_hand | Elle kurulan 5 fold × 3 teknik kaydında altı ortalama (TU-10) | passed |
| 4 | test_techniques_are_compared_in_the_same_fold | Teknikler yalnızca aynı fold'da karşılaştırılıyor | passed |
| 5 | test_core_set_by_hand | Çekirdek küme ve fold sayıları (TU-10) | passed |
| 6 | test_feature_added_only_by_fill_is_marked | Boşluk dolduran değişken işaretleniyor | passed |
| 7 | test_empty_core_set_is_reported_as_zero | Ortak değişken yoksa boyut 0 yazılıyor | passed |
| 8 | test_shuffled_reference_by_hand | İki karıştırmanın ortalaması, en yükseği ve çekirdek boyutu | passed |
| 9 | test_labels_are_shuffled_inside_folds | Fold'ların sınıf sayıları aynı kalıyor, aynı seed aynı sonuç | passed |
| 10 | test_shuffling_removes_the_link_to_the_target | Hedefe eşit sütun gerçek seçimde hep bulunuyor, karıştırınca bulunmuyor | passed |
| 11 | test_exact_random_reference_by_hand | 4 değişkenden 2 seçiminde 7/18 | passed |
| 12–13 | test_simulation_agrees_with_exact_reference (k = 10, 100) | Simülasyon kesin değere 3 standart hata içinde (TU-13) | passed |
| 14 | test_simulation_is_deterministic | Aynı seed aynı sonuç (TU-13) | passed |
| 15 | test_incomplete_log_rejected | Eksik fold hata veriyor | passed |
| 16–19 | test_settings_file, test_bad_repeats_rejected (3 durum) | Ayar dosyası ve geçersiz değerler | passed |
| 20–21 | test_official_run_writes_every_file, test_failed_run_is_recorded | Dosyalar ve kayıt durumu (`done`, `failed`) | passed |
| 22 | test_excluded_feature_in_the_log_rejected | Dışlanan değişken kabul edilmiyor | passed |
| 23–24 | test_missing_log_rejected, test_log_of_two_experiments_rejected | Kayıt yoksa ya da karışıksa hata | passed |

## 6. Doğrulama çıktıları

### 6.1 Testler ve deneme

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!

$ .venv\Scripts\python -m pytest -q
222 passed in 27.02s
```

Deney akışı reponun geçici bir kopyasında uçtan uca denendi. Seçim kaydı gerçek boyutta (2775 satır), ama hedefi karıştırılmış veriden üretildi; gerçek sonuç görülmedi.

- Seçim kaydı yokken deney başlamadı.
- 6 sonuç dosyası ve kayıt satırı oluştu (2 dakika 49 saniye).
- 180 çiftin Jaccard'ı, dört çekirdek küme ve karışık etiket sütunları ayrı bir kodla yeniden hesaplandı, fark yok.

### 6.2 Denemede görülen: rastgele kıyas tek başına yetmiyor

Etiketler karıştırıldığında öğrenilecek bir şey kalmaz. Yine de fold içi Jaccard şöyle çıktı (5 karıştırmanın ortalaması):

| Teknik | k = 10 | k = 25 | k = 50 | k = 100 |
|---|---|---|---|---|
| MI | 0,007 | 0,017 | 0,032 | 0,069 |
| L1 | 0,150 | 0,197 | 0,268 | 0,301 |
| Random Forest | 0,690 | 0,812 | 0,755 | 0,775 |
| Rastgele küme (beklenen) | 0,007 | 0,017 | 0,034 | 0,069 |

- **Random Forest neden yüksek:** Safsızlık önemi çok sayıda farklı değeri olan değişkenleri kayırır. Bir denemede seçtiği ilk 10'un %82'si sürekli değişkendi (tüm değişkenlerde bu oran %6,2): yaş, kilo, boy, gelir gibi.
- **L1 neden sıfırdan yüksek:** İki fold'un eğitim kümeleri çocukların %75'ini paylaşıyor.
- **Anlamı:** Gerçek sonuçta Random Forest'ın Jaccard'ı yüksek çıkarsa bu tek başına "doğru değişkenleri kararlı seçiyor" demek değildir. Rastgele kümeyle kıyaslamak bu etkiyi göstermez; karışık etiket kıyası gösterir.

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Karışık etikette "gerçek" değer kıyasa yakın | Evet | RF k = 10: 0,727 ve 0,690; L1 k = 10: 0,168 ve 0,150 | Evet |
| Çift sayısı | 180 (3 × 4 × 10 + 3 × 4 × 5) | 180 | Evet |
| Özet satırı | 24 | 24 | Evet |
| Jaccard aralığı | 0–1 | 0–0,923 | Evet |
| Karışık etiketlerde kararlılık | Rastgeleye yakın | RF'de 0,69–0,81 | Hayır (bölüm 6.2, kıyas eklendi) |

## 8. Varsayımlar ve sınırlamalar

- **Fold çiftleri bağımsız değil.** Eğitim kümeleri %75 ortak olduğu için Jaccard, bağımsız örneklemlere göre yüksek çıkar. Standart sapma da bu yüzden yalnızca tanımlayıcıdır.
- **Küçük farklar yorumlanmaz.** Hedefle bağı olmayan denemede bile bazı değerler 5 karıştırmanın en yükseğini biraz geçti (L1, k = 25: 0,214 ve 0,209). Yalnızca belirgin farklar anlamlı sayılmalı.
- **Karışık etiket kıyası planda yoktu.** Gerçek seçim sonucu görülmeden eklendi; raporda kendi eklememiz olarak yazılacak.
- **Eşik yok.** Extension 1 tanımlayıcıdır; "kararlı" demek için önceden belirlenmiş bir sınır kullanılmıyor.
- **Benzer değişkenler ayrı sayılıyor.** FPL_I1–FPL_I6 gibi neredeyse aynı bilgiyi taşıyan değişkenlerden farklı fold'larda farklısı seçilirse Jaccard düşer.

## 9. Açık konular ve sonraki adımlar

- **Osman:** EXP-RQ1-SEL-01 (`results/raw/selection_log.csv`). Gelince EXP-E1-01 tek komutla çalışır (yaklaşık 3 dakika).
- **Kaan:** küçük kümelerde kümelemenin kodu (EXP-RQ1-CLU-01), Jaccard şekilleri.

## 10. Nasıl tekrar üretilir

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m pytest -q
```

Beklenen: ruff "All checks passed!", "222 passed".

## 11. AI kullanımı

Kod, testler ve bu rapor Claude Code ile taslak olarak hazırlandı. Sayılar bu oturumda çalıştırılan komutların çıktılarından alındı. Karışık etiket kıyasının eklenmesine Kaan karar verdi.

Kaan'ın kontrol ettiği çıktılar:

- [x] ruff çıktısı ("All checks passed!")
- [x] pytest çıktısı (222 passed)

## 12. Commit bilgisi

Commit: `bbcec20` (Extension 1 kodu, testler ve bu rapor)
