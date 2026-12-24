# Arşiv v1: 1978 çocuk × 811 sütun

Bu klasör, 17 Aralık 2026'ya kadar eski veriyle yapılan çalışmaların arşividir. **Buradaki sonuçlar raporda ve sunumda kullanılmaz.**

## Neden arşivlendi

1. Dersin öğretim elemanı 16 Aralık 2026'da yeni veri dosyasını paylaştı: `nsch_2023_ml_ready_strict.csv` (32.934 çocuk, 155 sütun). 17 Aralık'ta gereksiz değişkenlerin bu dosyadan çıkarıldığını ve değişken seçiminin bunun üzerinden yapılabileceğini yazdı.
2. Eski dosyadaki hedef sütunu, dayandığı dört soruyla (K6Q71_R, K7Q84_R, K7Q85_R, K7Q82_R) uyuşmuyordu. Örnek ağırlığı, tabaka ve eyalet koduyla iki dosyada birebir eşleşen 1263 çocuğun ortak değişkenleri tamamen aynı, hedefleri ise yalnızca %54,6 oranında aynı (şansla beklenen %53,1). Yeni dosyada hedef, bu çocuklarda dört soruyla tam uyumlu.

## İçerik

| Klasör | İçerik |
|---|---|
| `results/` | EXP-BASE-CLS-01, EXP-BASE-CLU-01, EXP-BASE-CLU-02, EXP-RQ1-SEL-01 ve EXP-RQ1-CLS-01 sonuçları, şekiller, sızıntı taraması |
| `experiments/registry.csv` | Beş deneyin kayıt satırları |
| `validation/` | Bağımsız metrik kontrolü |
| `metadata/` | Eski fold'lar, dışlama tablosu, değişken türleri, sözlük, veri profili, veri sürümü, muaf sütun kontrolü ve eski değişken inceleme dosyaları |
| `scripts/` | Eski veri sürümüne ait metadata hazırlama, inceleme ve doğrulama scriptleri |
| `configs/` | Ayar dosyalarının 15 Aralık 2026'daki hâli |

Eski ham veri `data/raw/nsch_2023_ml_ready_full.csv` yerinde duruyor (SHA256 `2d8de6763029f053e8625bbd7770e3d8a5f389bd0a58de0b87e836b1cb838448`). Kodun o günkü hâli `v1-eski-veri` git etiketindedir.
## 25.12.2026 Arşiv Güncellemesi

Eski veri sürümüne ait 10 ara metadata dosyası ve 3 Python scripti içerikleri değiştirilmeden arşive taşınmıştır. Arşivlenen scriptler tarihsel kayıt amacıyla saklanmaktadır ve güncel deney akışında kullanılmamaktadır. Dosya yolları güncel arşiv konumuna uyarlanmamıştır.
## Deney numaraları

Yeni deneyler aynı numaraları kullanır ve `experiments/registry.csv` boş başlar. Bir satırın hangi veriye ait olduğu `dataset_sha256` sütunundan anlaşılır: eski veri `2d8de676…`, yeni veri `36bf8bfc…`.
