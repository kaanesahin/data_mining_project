# Katkı Rehberi

## Çalışma düzeni

- Esnek çalışma: herkes kendi saatinde çalışır; sabit toplantı veya inceleme saati yoktur.
- `main` korumasızdır: doğrudan push, kendi PR'ını onaylama ve merge etme serbesttir.
- Push etmeden önce `git pull --rebase origin main` ile güncel hali alın; çakışmayı push eden çözer.
- Kişi başı aynı anda en fazla 2 In Progress iş önerilir.

## Issue ve dal

- Her iş bir Issue ile izlenir ve tercihen kendi dalında yapılır; küçük düzeltmeler doğrudan `main`'e gidebilir.
- Dal adları:

| Dal | Ne için |
|---|---|
| `feat/common-<no>-<ad>` | Ortak kod: `src/common`, `src/evaluation`, `src/clustering` |
| `feat/rq1-<no>-<ad>` | RQ1 kodu: seçim, konsensüs |
| `feat/e1-<no>-<ad>` | Extension 1 kodu |
| `exp/<no>-<EXP-ID>` | Resmi deney koşusu: sonuç dosyaları + registry satırı |
| `test/<no>-<ad>` | Entegrasyon, sistem ve regresyon testleri |
| `fix/<bug-no>-<ad>` | Hata düzeltmesi (bug Issue'ları #50'den başlar) |
| `docs/<no>-<ad>` | ADR, README, rapor taslakları |

## Pull Request ve inceleme

- Kod ve deney değişikliklerinde PR açılması önerilir; PR şablonu doldurulur ve açıklamaya `Closes #<no>` yazılır.
- İnceleme isteğe bağlıdır: mümkünse yazar dışında biri bakar, ama onay zorunlu değildir.
- CI (ruff + pytest) her PR'da çalışır; kırmızıysa merge'ten önce düzeltilmesi önerilir.
- Merge yöntemi squash merge'dür; merge sonrası dal silinir.

## Kod standardı

- ruff (lint + format) temiz geçmeli.
- Public fonksiyonlarda type hint ve NumPy tarzı docstring.
- Kodda sabit yol ve sayı yok: yollar, parametreler ve eşikler `configs/` altından okunur.
- Seed her zaman config'ten gelir (`configs/shared/base.yaml`); her rastgele işlem seed alır.
- `scripts/` yalnızca `src/` fonksiyonlarını çağırır; iş mantığı `src/` içinde durur.

## Testler

- Bir modülün unit testleri modülle aynı PR'da yazılır.
- Klasörler: `tests/unit` (TU), `tests/integration` (TI), `tests/system` (TS), `tests/regression` (TR), `tests/validation` (TV).

## Resmi deneyler

- EXP-ID'li her resmi deney yalnızca `src/evaluation/registry.py` üzerinden ve temiz (commit edilmemiş değişikliği olmayan) bir commit'te koşar.
- Her koşu `experiments/registry.csv`'ye bir satır yazar; deney PR'ına bu satır ve bağımsız doğrulayanın notu eklenir.
- `data/processed/` git dışındadır ve script ile üretilir.
