# Çalışma Raporu — Kaan (K4) — 14 Aralık 2026 — Ek kümeleme analizi (hazırlık)

## 1. Özet

EXP-BASE-CLU-01'in kümeleri çocukların durumunu değil, yaş formunu gösterdi. Yaş dışındaki profilleri görebilmek için ek bir deney hazırlandı (EXP-BASE-CLU-02): en az bir yaş formuna hiç sorulmayan 234 değişken çıkarılıyor, kalan 544 değişkenle aynı kümeleme bir kez tekrarlanıyor. 2 yeni test yazıldı, tüm repoda 198 test geçti, ruff temiz. Deney gerçek veride henüz çalıştırılmadı.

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

```text
$ .venv\Scripts\python -m ruff check .
All checks passed!

$ .venv\Scripts\python -m pytest -q
198 passed in 25.71s
```

- Düzenlenen kod, EXP-BASE-CLU-01'in 6 sonuç dosyasını birebir aynı üretti. Resmi sonuç geçerliliğini koruyor.
- Deney akışı reponun geçici bir kopyasında, her yaş formunun içinde karıştırılmış veriyle uçtan uca denendi (10 saniye): 7 dosya ve kayıt satırı oluştu, 234 değişken çıkarıldı.

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Çıkan / kalan değişken | 232 / 546 (ilk sayım) | 234 / 544 | Hayır (ilk sayım, her yaşta neredeyse hiç cevabı olmayan K6Q13A ve K6Q13B'yi atlamıştı) |
| EXP-BASE-CLU-01 dosyaları | Aynı | Aynı | Evet |

## 8. Varsayımlar ve sınırlamalar

- **Keşif amaçlı.** İlk sonuç görüldükten sonra eklendi; raporda böyle adlandırılacak. RQ1 karşılaştırmasının referansı EXP-BASE-CLU-01 olarak kalır.
- **Yaş etkisi azalır, tamamen kalkmaz.** Yaşın kendisi ve yaşla değişen sorular (örneğin okul, gelişim) 544 değişkenin içinde. Denemede, yaş dışında hiçbir yapısı olmayan veride kümeler yine yaşa göre ayrıştı (Silhouette 0,040). Gerçek sonuç bu değerle ve `age_form_ari` ile birlikte okunmalı.

## 9. Açık konular ve sonraki adımlar

- **Kaan:** bu commit'ten sonra EXP-BASE-CLU-02'nin çalıştırılması ve yorumlanması.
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

- [ ] pytest çıktısı (198 passed)
- [ ] ADR-004 "Ek analiz" bölümü

## 12. Commit bilgisi

Commit: (commit sonrası eklenecek)
