# Deney Tasarımı: RQ1 ve Extension 1

Bu belge, veri sürümü 2 için ADR-002, ADR-003 ve ADR-004 kapsamında belirlenen deney tasarımını özetlemektedir.

## RQ1 ve E1 metni

RQ1: Daha küçük ve yorumlanabilir bir değişken kümesi, tüm geçerli değişkenlerin kullanıldığı sınıflandırma ve kümeleme sonuçlarına karşılaştırılabilir sonuçlar sağlayabilir mi?

Extension 1: Farklı değişken seçme teknikleri, çapraz doğrulama fold'ları içerisinde ve teknikler arasında benzer değişkenleri seçmekte midir?

Extension 1 kapsamında Jaccard indeksi hesaplanır ve üç tekniğin ortak çekirdek değişken kümeleri belirlenir.

## H1/H0

Sınıflandırma açısından hipotezler ADR-003'e göre tanımlanmıştır.

- H1: En az bir değişken seçme tekniğiyle oluşturulan 50 veya daha az değişkenli küme, belirlenen AUC ve F1 karşılaştırma kriterlerini sağlar.
- H0: Bu kümelerin hiçbiri karşılaştırma kriterlerini sağlamaz.

Kümeleme sonuçları, ADR-004'te tanımlanan ARI ve flourishing oranı sıralaması kriterlerine göre ayrıca değerlendirilir.

İstatistiksel anlamlılık testi uygulanmaz. Sonuçlar belirlenen karşılaştırma eşikleri üzerinden değerlendirilir.

## Seçim teknikleri

Üç farklı değişken seçme tekniği kullanılmaktadır.

| Teknik                  | Yaklaşım   | Seçim yöntemi                    |
| ----------------------- | ---------- | -------------------------------- |
| Mutual Information (MI) | Filter     | Hedefle karşılıklı bilgi skoru   |
| L1 Logistic Regression  | Embedded   | Mutlak katsayı büyüklüğü         |
| Random Forest           | Tree-based | Safsızlık temelli değişken önemi |

Veri sürümü 2'de MI hesabında bütün değişkenler ayrık olarak değerlendirilir. L1 Logistic Regression için başlangıç C değeri 0,001, büyüme katsayısı 2 ve maksimum adım sayısı 30'dur. Random Forest değişken seçimi için 500 ağaç kullanır.

Ayarlar `configs/rq1/rq1.yaml` dosyasında bulunmaktadır.

## k listesi

Yeni veri setinde 32.934 çocuk ve 155 sütun bulunmaktadır. Dışlama işlemlerinden sonra 132 geçerli değişken kalmaktadır.

| Değişken kümesi | Değişken sayısı |
| --------------- | --------------: |
| Küçük küme      |              10 |
| Küçük küme      |              25 |
| Küçük küme      |              50 |
| Küçük küme      |             100 |
| Tam küme        |             132 |

Üç seçim tekniği ve dört değişken sayısı kullanılarak toplam 12 küçük değişken kümesi oluşturulur. Tam küme referans olarak kullanılır.

Buradaki k, seçilen değişken sayısını ifade eder. Kümeleme algoritmalarındaki küme sayısından farklıdır.

## Fold içi seçim

Sınıflandırma deneylerinde seed 42 ile oluşturulan sabit, katmanlı 5-fold çapraz doğrulama kullanılır.

Fold bilgileri `data/metadata/folds.csv` dosyasından okunur.

Her fold için:

1. Eğitim ve test kayıtları ayrılır.
2. Eksik değer doldurma ve ölçekleme işlemleri eğitim verisine uydurulur.
3. Değişken seçimi yalnızca eğitim verisinde gerçekleştirilir.
4. Model seçilen değişkenler kullanılarak eğitilir.
5. Test verisinde tahmin yapılır ve metrikler hesaplanır.

Tam değişken kümesi ve küçük değişken kümeleri aynı fold'lar kullanılarak değerlendirilir.

Ana sınıflandırma ve dengeli örnekleme deneylerinde 11 sınıflandırma algoritması ve Dummy referans modeli kullanılır. Model parametreleri sabittir ve sınıflandırma eşiği 0,5'tir.

Hedef değişken, test verisi ve hedefe dayalı bilgiler model eğitimine uygunsuz biçimde aktarılmaz.

## Sampling (ek analiz)

Örnekleme işlemleri sadece her fold'un eğitim verisine uygulanır. Test fold'u değiştirilmez. Ön işleme ve model eğitimi örneklenen eğitim verisi üzerinde yapılır.

- EXP-BASE-CLS-02: Çoğunluk sınıfından rastgele örnek çıkarılarak iki sınıf dengelenir. 132 geçerli değişken, 11 sınıflandırma algoritması ve Dummy referans modeli kullanılır.
- EXP-BASE-CLS-03: Logistic Regression, Random Forest ve Gradient Boosting için 1000, 2500, 5000, 10000 ve tam eğitim kümesiyle öğrenme eğrileri oluşturulur. Küçük örnekler büyük örneklerin alt kümesidir ve sınıf oranları korunur.

Tam eğitim kümesine göre ortalama AUC farkı en fazla 0,01 olan en küçük örnek büyüklüğü yeterli kabul edilir.

Örnekleme ayarları `configs/shared/sampling.yaml` dosyasında tanımlanmıştır. Bu ek deneyler RQ1 kararını veya en iyi referans modeli değiştirmez.

## Karşılaştırma kriteri

Tam değişken kümesinde en yüksek ortalama ROC AUC değerini elde eden algoritma referans model olarak seçilir.

AUC değerleri eşitse ortalama F1 değerine bakılır. Eşitlik devam ederse `models.yaml` dosyasındaki model sırası kullanılır.

Küçük değişken kümelerinin karşılaştırılabilir sayılması için referans modelde aşağıdaki iki koşulun birlikte sağlanması gerekir:

- Ortalama AUC(tam) - Ortalama AUC(küçük) <= 0,02
- Ortalama F1(tam) - Ortalama F1(küçük) <= 0,02

Küçük kümenin daha yüksek performans göstermesi durumunda ilgili koşul sağlanmış kabul edilir.

Her teknik için kriterleri sağlayan en küçük değişken sayısı raporlanır.

AUC değerinin 0,90'ı aşması sızıntı incelemesi için uyarı olarak değerlendirilir. Bu uyarı eşiği RQ1 karşılaştırma kriterinden bağımsızdır.

## Kümeleme kriteri

Kümeleme deneylerinde K-Means, Ward hiyerarşik kümeleme ve Gaussian Mixture Model algoritmaları kullanılır.

Ön işleme sonrasında PCA ile toplam varyansın %80'i korunur. Küme sayısı 2 ile 8 arasında değerlendirilir.

En küçük kümesi örneklemin en az %5'ini içeren çözümler arasından Silhouette değeri en yüksek olan çözüm seçilir. Eşitlik durumunda daha küçük küme sayısı tercih edilir.

Hiçbir çözüm %5 koşulunu sağlamıyorsa en yüksek Silhouette değerine sahip çözüm ilgili uyarıyla raporlanır ve karşılaştırılabilirlik hükmü verilmez.

Küçük değişken kümeleri için konsensüs listeleri oluşturulur. En az üç fold'da seçilen değişkenler öncelikli olarak alınır. Liste, gerektiğinde ortalama seçim sıralamasına göre tamamlanır veya kısaltılır.

Küçük kümeler iki farklı şekilde değerlendirilir:

- Tam kümede belirlenen küme sayısının sabit tutulması.
- Küme sayısının küçük değişken kümesi için yeniden belirlenmesi.

Ana karşılaştırma, küme sayısının sabit tutulduğu deney üzerinden yapılır.

Karşılaştırılabilirlik için:

- Adjusted Rand Index (ARI) >= 0,5 olmalıdır.
- Hungarian yöntemiyle eşleştirilen kümelerin flourishing oranı sıralaması korunmalıdır.

Hedef değişken kümeleme algoritmasına girdi olarak verilmez. Flourishing oranları kümeler oluşturulduktan sonra hesaplanır.

Küçük değişken kümelerinin hedefe dayalı seçim teknikleriyle oluşturulması, kümeleme analizinin bir sınırlılığıdır.

## Metrikler

### Sınıflandırma

- Classification Accuracy (CA)
- Precision
- Recall
- F1
- GPS-UPM
- ROC AUC
- Specificity
- Negative Predictive Value (NPV)

Metrikler beş fold'un ortalaması ve standart sapmasıyla raporlanır. En iyi model için confusion matrix ve ilk beş model için ROC eğrileri sunulur.

### Kümeleme

- Silhouette Score
- Davies-Bouldin Index
- Calinski-Harabasz Index
- Adjusted Rand Index (ARI)
- Küme sayısı ve boyutları
- Küme bazında flourishing oranları

### Extension 1

Jaccard indeksi iki değişken kümesinin kesişim büyüklüğünün birleşim büyüklüğüne oranıdır.

Aynı teknik için farklı fold'ların ve aynı fold için farklı tekniklerin seçtiği değişkenler karşılaştırılır.

Her değişken sayısı için üç tekniğin konsensüs kümelerinin kesişimi çekirdek kümeyi oluşturur.

Sonuçlar 1000 rastgele küme çiftiyle oluşturulan referans dağılımı ve fold içerisinde etiketlerin karıştırıldığı 5 tekrar ile karşılaştırılır.

Extension 1 ayarları `configs/extension1/e1.yaml` dosyasında bulunmaktadır.

Belirlenen karşılaştırma kriterleri ve deney ayarları, sonuçlar görüldükten sonra değiştirilmez. Veri sürümü 1'e ait arşivlenmiş deney sonuçları mevcut analizlerin değerlendirilmesinde kullanılmaz.
