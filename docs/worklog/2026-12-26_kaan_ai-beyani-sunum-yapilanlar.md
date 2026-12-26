# Çalışma Raporu — Kaan (K1, K4) — 26 Aralık 2026 — Word kontrolü, sunum düzeltmeleri, AI beyanı

## 1. Özet

Sude'nin birleştirdiği Word raporu, PDF'i ve Halil'in Data.xlsx'i kontrol edildi. Word'deki 1.762 sayı repodaki taslaklarla birebir aynı; Data.xlsx repodaki veriden üretilenle hücre hücre aynı. Eksikler (kapak, 96 kodu, AI beyanı, dosya adları) görev listesine yazıldı. Sunum metni raporun başlığına ve Osman'ın 26 Aralık değişikliklerine göre düzeltildi. Dersin istediği AI kullanım beyanı yazıldı. 24 Aralık raporuna commit numarası eklendi.

## 2. Bağlam

- 26 Aralık kalan görevler listesi, Kaan'ın maddeleri: Word'deki sayıların kontrolü, sunum, AI beyanı, 24 Aralık raporunun commit satırı.
- Gelen dosyalar (26 Aralık 15:14): `CENG464_Child_Flourishing_Report.docx`, PDF'i ve `Data.xlsx` (Downloads klasöründe; repoda yok).
- Osman'ın `b2a1c03` commit'i (26 Aralık 15:18): iki yuvarlama hatası, `method.md`'deki not ve iki ifade, kümelemede hedefin dolaylı kullanımını söyleyen cümleler.
- Yalnızca Kaan'ın dosyaları değiştirildi. Word, PDF ve Data.xlsx başkalarının dosyaları: yalnızca okundu.
- Bu işe bağlı olan: Sude (beyanı Word'e ekleyecek), herkes (beyandaki kendi cümlelerini okuyacak).

## 3. Değişen ve eklenen dosyalar

| Dosya | Yeni/Değişti | Amaç |
|---|---|---|
| `reports/draft/ai_declaration.md` | Yeni | AI kullanım beyanı (6 madde, İngilizce) |
| `docs/worklog/2026-12-24_kaan_figure1-testi-method-kontrolu-yapilanlar.md` | Değişti | Commit bilgisi: `e766e7b` |
| `docs/worklog/2026-12-26_kaan_ai-beyani-sunum-yapilanlar.md`, `docs/ai_usage_log.md` | Yeni/Değişti | Bu rapor ve AI kaydı |
| `Downloads\gamma_sunum` (repo dışı) | Değişti | Sunum metni: slayt 1, 8, 19, 22; rehber |

## 4. Yapılanlar

### 4.1 Word, PDF ve Data.xlsx kontrolü

Word dosyası paket kurmadan, içindeki XML okunarak düz metne çevrildi; PDF `pdftotext` ile, Data.xlsx `openpyxl` ile okundu.

- **Yapı:** Bölüm sırası şablona uygun (Abstract, Keywords, Introduction, Methodology, Data, Analysis and Results, ayrı Extension 1, Conclusions, References, Appendix). 25 tablo ve 11 şekil sıralı numaralı. Tablo başlıkları üstte, şekil başlıkları altta; hepsi metinde anılıyor. Geçici numara (P, C, S, M, D, A) kalmamış.
- **Figure 1:** Word'deki resim küçültülmüş (1057 piksel genişlik). 24 Aralık'ta değişen kutunun bölgesinde yeni sürümle ortalama fark 1,50, eski sürümle 18,79 (gri ton, 0–255): Word'de yeni sürüm var.
- **Sayılar:** Her bölümün sayıları taslağın sayılarıyla çoklu küme olarak karşılaştırıldı (tablo ve şekil numaraları iki tarafta da çıkarıldı). 1.762 sayı aynı. Tek farklar Osman'ın iki yuvarlama hatasının Word'de düzeltilmiş olması (Table P2: 0.006 → 0.005; Table A2: 0.846 → 0.847). Ekteki birkaç fazladan değer Table 22'nin yeni düzeninden geliyor ("All 132" sütunu her teknik için tekrar ediyor).
- **PDF:** 40 sayfa; üç ondalıklı 553 sayının hepsi Word'le aynı, yani aynı sürümden.
- **Data.xlsx:** `build_sheets` çıktısıyla dört sayfa da hücre hücre aynı: clean_data 32.934 × 134, folds, data_dictionary (132), exclusions (23). Boş hücre 40.905, −1 sayısı 72.002 (data.md ile aynı).
- **Eksikler:** kapakta yazar adı ve e-posta yer tutucuları; 96 kodu Word Table 5'te, `data_dictionary.csv`'de ve Data.xlsx'in sözlük sayfasında "Suppressed for confidentiality"; AI beyanı yok; dosya adları ders biçiminde değil. Sözlükteki 96 hatası bugün bulundu.

### 4.2 Sunum metni

- Slayt 1: başlık raporun başlığı oldu ("Feature Selection for Child Flourishing: Classification, Clustering and Stability"); eski soru alt başlık.
- Slayt 8: "the target is used in clustering only after the clusters are formed" yerine "Clustering never takes the target as input; the reduced sets were chosen with it" (Osman'ın Figure 1 başlığıyla aynı anlam).
- Slayt 19: rastgele küme referansı "exact expected overlap; 1,000 pairs for the 95th percentile" (Osman'ın `method.md` cümlesiyle aynı).
- Slayt 22: sınırlılıklara "küçük kümeler hedefle seçildi" maddesi.
- Parçalar hâlâ 9, 8 ve 8 kart; satır sonları CRLF.

### 4.3 AI kullanım beyanı

- `docs/ai_usage_log.md`'deki 44 satırdan özetlendi. Dersin altı maddesi: araçlar, amaç, örnek istekler, kabul edilen, ekipçe değiştirilen, doğrulama.
- Araç ve kişi sayıları kayıtla karşılaştırıldı: Claude Code 16 (Kaan 15, Osman 1), Claude (claude.ai) 8 (Osman), ChatGPT 20 (Halil 11, Sude 9). Gamma da araç olarak yazıldı.
- Türkçe istekler İngilizceye çevrildi ve bu belirtildi.
- "Hiçbir AI aracı repoya kendi başına push etmedi" cümlesi yazılmadı: Osman'ın 11 Aralık satırı bazı dosyaların uzaktan yazıldığını düşündürüyor.

### 4.4 Doğruluk sorusu için ölçüm

Kaan'ın "%90'a çıkılabilir mi" sorusu için `EXP-BASE-CLS-01_oof.csv`'den gradient boosting'in en iyi eşiği hesaplandı: 0,5'te CA 0,7792, en iyi eşikte (0,485) 0,7797. Eşik test verisinin üstünde seçildiği için bu iyimser bir üst sınır. Olasılığı 0,9'un üstünde ya da 0,1'in altında olan çocuk payı 0,237. Repoda dosya değişmedi; sunumda soru gelirse kanıt olarak kullanılacak.

## 5. Testler

Kod değişmedi; yeni test yok. Yerelde `47b6b1f` üzerinde 326 test geçti (84 + 120 + 122, üç parça hâlinde), ruff temiz. Osman'ın `b2a1c03` commit'i yalnızca rapor taslaklarını değiştirdi; CI orada da yeşil.

## 6. Doğrulama çıktıları

```text
Word bölüm bölüm sayı karşılaştırması: 1.762 sayı aynı; fark yalnızca 0.006→0.005 ve 0.846→0.847
PDF ve Word: üç ondalıklı 553 sayı, fark 0
Data.xlsx: clean_data, folds, data_dictionary, exclusions; hepsi hücre hücre aynı
Figure 1 (Word): yeni sürümle fark 1,50, eski sürümle 18,79
AI kaydı: 44 satır; Kaan 15, Osman 1 + 8, Halil 11, Sude 9
Eşik: CA 0,7792 (0,5) ve 0,7797 (0,485)
```

## 7. Beklenenle karşılaştırma

| Kontrol | Beklenen | Bulunan | Uyuşuyor mu |
|---|---|---|---|
| Word'deki sayılar | Taslaklarla aynı | 1.762 aynı, iki bilinçli düzeltme | Evet |
| Tablo ve şekil numaraları | Sıralı, başlıklar doğru yerde, metinde anılıyor | 25 ve 11, hepsi | Evet |
| Figure 1 | 24 Aralık sürümü | Yeni sürüm | Evet |
| PDF | Word'le aynı sürüm | 553 sayı aynı | Evet |
| Data.xlsx | Koddan üretilenle aynı | Dört sayfa aynı | Evet |
| Beyandaki sayılar | AI kaydıyla aynı | Aynı | Evet |

## 8. Varsayımlar ve sınırlamalar

- Word'ün yalnızca metni ve tabloları karşılaştırıldı; sayfa düzeni, yazı tipleri ve görünüm göz ile kontrol edilmedi.
- Sayı karşılaştırması çoklu küme olarak yapıldı: aynı bölüm içinde iki sayının yer değiştirmesi yakalanmaz. Tablolar satır satır taslakla aynı düzende olduğu için bu risk düşük.
- Beyandaki örnek istekler ve ekibin değiştirdiği kısımlar AI kaydından alındı; herkes kendi cümlesini okumalı.

## 9. Açık konular ve sonraki adımlar

- **Herkes:** Beyandaki kendi cümlelerini okumak; Sude'ye tam ad ve e-posta göndermek.
- **Sude:** Beyanı raporun sonuna eklemek; kapak, 96, Osman'ın `method.md` değişiklikleri; sözlükte 96; PDF ve dosya adları.
- **Halil:** `data.md`'de 96; sözlük düzelince Data.xlsx'i yeniden üretmek.
- **Kaan:** Gamma'da üç parça ve birleştirme; Word'ün son hâline bakış; teslim paketi.
- Ayrıntılar: `Downloads\kalan_gorevler_2026-12-26_guncel.txt`.

## 10. Nasıl tekrar üretilir

```powershell
.venv\Scripts\python -m scripts.build_data_xlsx
```

Word ve sayı karşılaştırması ayrı scriptlerle yapıldı (repoya eklenmedi).

## 11. AI kullanımı

Kontroller, sunum düzeltmeleri, beyan ve bu rapor Claude Code ile hazırlandı. Her sayı bir dosyadan ölçüldü.

Kaan'ın kontrol edeceği çıktılar:

- [ ] `reports/draft/ai_declaration.md`
- [ ] Sunum metnindeki değişen slaytlar (1, 8, 19, 22)

## 12. Commit bilgisi

- `b2c14fb`: AI kullanım beyanı ve 24 Aralık raporunun commit satırı.
- Bu rapor ve AI kaydı satırı: commit sonrası eklenecek.
