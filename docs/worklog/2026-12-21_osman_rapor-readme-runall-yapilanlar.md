# Çalışma Raporu — Osman (K2) — 21 Aralık 2026 — Rapor bölümleri, ADR-005, README, run_all.py

## 1. Özet

21 Aralık durum raporundaki Osman 1-6 yapıldı: raporun üç bölümü (`method.md`, `results_classification.md`, `appendix.md`), ADR-005 (GPS), README ve `run_all.py`. Kaan'ın isteğiyle `method.md` Figure 1'e (iş akışı şeması) atıfla başlıyor. `run_all.py`, deney kaydının aynı EXP-ID'yi ikinci kez kabul etmemesi sorununu ayrı bir yeniden üretim kaydıyla çözüyor. Bunu gerçek bir deneyle denedik: seçilen değişkenler ve sıraları birebir aynı çıktı.

## 2. Bağlam

- Durum raporu 21 Aralık, Osman 1-7. Zincirin başı Osman 1 ve 2'ydi: Sude'nin birleştirmesi, Kaan'ın method kontrolü ve sunumun sınıflandırma kısmı bunları bekliyordu.
- Kaan, 20:11: "Osman method.md'de figure 1'e atıf yapabilir misin". Kaan geçici etiketleri C (kümeleme) ve S (Extension 1) ile başlatıyor; sınıflandırmada P (prediction), method'da M, ekte A kullanıldı.
- Kurallar: tablo başlığı üstte, şekil başlığı altta, hepsi metinde anılır; tablo CA'ya göre büyükten küçüğe; her sayı bir sonuç dosyasından gelir.

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `reports/draft/method.md` | Dolduruldu | İş akışı (Figure 1), veri hazırlığı, 11 model (Table M1), metrikler ve GPS formülü (De Diego vd., 2022), seçim teknikleri, ADR-003 kriteri, kümeleme, Extension 1, sampling, tekrar üretilebilirlik |
| `reports/draft/results_classification.md` | Dolduruldu | Table P1-P4, Figure P1-P4: tam küme, ROC, confusion matrix, RQ1 hükmü, sampling; sınırlılıklar |
| `reports/draft/appendix.md` | Dolduruldu | Table A1-A4: fold standart sapmaları, bütün modellerin küçük kümelerdeki AUC'si, 10'luk konsensüs kümeleri ve anlamları, deney kaydı |
| `docs/decisions/ADR-005.md` | Dolduruldu | GPS-UPM formülü, kaynak, eşdeğer biçim, sıfıra bölme kuralı, alternatifler |
| `README.md` | Dolduruldu | Amaç, kurulum, klasör yapısı, 14 adımlık çalıştırma sırası, sonuç dosyaları, ekip |
| `scripts/run_all.py` | Yazıldı | 14 adım (sampling dahil), `--list`, `--from`, `--registry`; TS-01 ve repro.yml açıklamadan çıkarıldı (repoda yoklar) |
| `src/evaluation/registry.py` | Değişti | `NSCH_REPRO_REGISTRY`: yeniden üretimde kayıt ayrı dosyaya, dirty ağaca izin, commit ve dirty yine kayıtlı |
| `tests/unit/test_run_all.py` | Yeni | 6 test |
| `tests/unit/test_registry.py` | Değişti | 1 test (yeniden üretim kaydı) |

## 4. Ayrıntılar

- **run_all.py ve kayıt:** Resmi kayıt her EXP-ID'yi bir kez kabul ediyor ve temiz olmayan ağaçta deney başlatmıyor. Yeniden üretimde ilk deneyden sonra results/ değiştiği için ağaç kirli oluyor. `run_all.py`, `NSCH_REPRO_REGISTRY` ortam değişkeniyle kaydı git dışındaki `data/processed/repro_registry.csv`'ye yönlendiriyor. Bu değişkeni yalnızca `registry.py` okuyor; Kaan'ın kümeleme ve Extension 1 kodlarına dokunmak gerekmedi. Resmi `experiments/registry.csv` değişmiyor.
- **Yeniden üretim denemesi:** EXP-RQ1-SEL-01 bu modda bulut kopyasında (Linux) yeniden çalıştırıldı. 2775 satırın hepsinde seçilen değişken ve sırası aynı. L1 katsayılarının son basamakları en fazla 7×10⁻¹¹ göreli farkla değişti (makineler arası kayan nokta farkı). README'de yazılı. Sonuç dosyaları push edilmedi.
- **Yeni bulgu (Appendix C ve sınıflandırma bölümü):** MI'nın 10'luk kümesinde aynı bilgiyi taşıyan çiftler var (`K8Q31`-`DiffCare_23`, `K8Q32`-`bother_23`, `MedRiskct_23`-`MedRisk2more_23`). L1 her çiftten birini seçiyor. MI'nın 25 değişkene ihtiyaç duymasının olası nedeni bu.
- **Appendix B:** Diğer modellerin çoğu da hükümle aynı deseni gösteriyor. Gaussian naive Bayes ve kNN az değişkenle iyileşiyor (GNB 0,756 → 0,832).
- **Halil için not:** `method.md`'deki bağımsız doğrulama cümlesinin yanında bir yorum var. Cümle, `docs/validation`'da veri sürümü 2 raporları olunca kalmalı.

## 5. Testler ve kontroller

- `ruff check .` temiz. Yeni testler geçiyor (run_all 6, registry 6).
- Bulut kopyasında bütün testler çalıştırıldı: 319 geçti, 1 düştü. Düşen `test_workflow_figure.py::test_every_text_stays_inside_its_box` (Kaan'ın testi). Bu düşüş bu değişikliklerden bağımsız: değişiklikler olmadan da düşüyor, sebebi Linux'taki yazı tipi farkı. GitHub Actions'ta aynı test geçiyor (#52 yeşil).
- Rapordaki sayılar sonuç dosyalarından tek tek kontrol edildi (`cls_full`, `cls_rq1`, `rq1_verdict`, `cls_balanced*`, `cls_learning_curve`, `consensus_sets`, fold metrikleri, `experiments/registry.csv`).

## 6. Sonraki adımlar

- Osman 7: Python Files.zip. `.venv`, `archive`, `data/processed` ve `nsch_2023_ml_ready_full.csv` girmeyecek.
- Kaan: `method.md`'nin kümeleme ve Extension 1 kısımlarını kontrol etmesi.
- Sude: P, M ve A etiketlerini son numaralarla değiştirmesi.
