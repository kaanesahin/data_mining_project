# Kümeleme Tasarımı

Sahip: K4 (Kaan) | Tarih: 13 Aralık 2026, veri sürümü 2 için 17 Aralık 2026 | İlgili kararlar: ADR-002, ADR-004

Amaç, benzer çocuk gruplarını bulmak ve az değişkenle aynı grupların bulunup bulunmadığını görmektir (RQ1). Ayarlar `configs/clustering/clustering.yaml` dosyasındadır.

## Ön işleme ve PCA

1. **Girdi:** 132 geçerli değişken ya da ADR-004'teki konsensüs kümelerinden biri. Hedef ve `child_id` girdide yoktur; varsa kod hata verir.
2. **Ön işleme:** Sınıflandırmayla aynı hat (`src/common/preprocess.py`): sürekli değişkenlerde medyan, kategoriklerde en sık değer, ardından ölçekleme. Kümelemede eğitim/test ayrımı olmadığı için hat 32.934 çocuğun tamamına uygulanır.
3. **PCA:** Toplam varyansın %80'ini koruyan bileşenler alınır. Gerekçe: Değişkenlerin çoğu birbirinden türetilmiş; PCA tekrar eden bilgiyi ve gürültüyü azaltır.

## Algoritmalar

| Algoritma | Ayar | Neden |
|---|---|---|
| K-Means | 10 farklı başlangıç | Yaygın, hızlı, merkez tabanlı |
| Agglomerative (Ward) | Ward bağlantısı | Hiyerarşik; rastgelelik içermez |
| Gaussian Mixture | Tam kovaryans | Olasılıksal; küre biçiminde olmayan kümelere izin verir |

Proje tanımı en az üç algoritma istiyor. Üçü farklı varsayımlara dayandığı için sonuçların algoritmaya bağlı olup olmadığı da görülür. Seed, `base.yaml`'daki 42'dir.

## k seçimi

Her algoritma k = 2, 3, …, 8 için çalıştırılır. En küçük kümesi çocukların en az %5'ini (1647 çocuk) içeren çözümler arasında en yüksek Silhouette'i veren k seçilir; eşitlikte küçük k alınır. %5 şartı, birkaç aykırı çocuğu ayırıp gerisini tek kümeye koyan çözümlerin seçilmesini önler (`min_cluster_share`). Küçük kümelerde k hem tam kümede seçilen değere sabitlenir hem de yeniden seçilir (ADR-004).

## Metrikler

| Metrik | Ne söyler | İyi yön |
|---|---|---|
| Silhouette | Çocuk kendi kümesine, diğer kümelere göre ne kadar yakın | 1'e yakın |
| Davies–Bouldin | Kümeler birbirine ne kadar karışıyor | Küçük |
| Calinski–Harabasz | Kümeler arası / küme içi yayılım oranı | Büyük |
| Küme sayısı ve boyutları | Çok küçük ya da tek büyük küme var mı | – |
| ARI | Küçük kümenin etiketleri tam kümeyle ne kadar uyuşuyor | 1'e yakın, rastgelede 0 |

İç metrikler PCA uzayında hesaplanır. Farklı değişken kümelerinin iç metrikleri doğrudan kıyaslanmaz; karşılaştırma ARI ile yapılır.

## Profil yöntemi

1. Her değişkenin küme ortalaması, genel ortalamadan kaç standart sapma uzakta olduğuna çevrilir (standart ortalama).
2. Her kümede mutlak değeri en büyük 20 değişken o kümenin ayırt edici değişkenleridir (`profile_top_n`).
3. Bu değişkenler veri sözlüğündeki açıklamalarıyla yorumlanır ve ısı haritasıyla gösterilir.

**Yaş etkisi:** Veri sürümü 1'de kümeler çocukların durumunu değil yaş formunu göstermişti, çünkü her soru her yaşa sorulmuyordu. Sürüm 2 yalnızca 6–17 yaş çocukları kapsıyor ve yaş grubuna özgü soru kalmadığı için bu sorun beklenmiyor. Dosyada yaş sütunu olmadığından kümelerin yaş dağılımı raporlanamıyor; bu bir sınırlılıktır.

**Beklenen risk:** `-1` (uygulanamaz) artık 9 sütunda var: bilgi veren yetişkinler arasında anne, baba ya da ikinci bir yetişkin olmaması, hekimle birlikte karar sorularının sorulmaması ve çocuğun otizmi olmaması. Bir kümenin en ayırt edici değişkenleri bunlardan oluşuyorsa küme çocuğun durumunu değil sorunun sorulup sorulmadığını gösterir; profiller yorumlanırken buna bakılacak.

## Flourishing oranı

Her kümede `flourishing_all4` = 1 olan çocukların oranı, kümeler oluştuktan sonra hesaplanır. Genel oran 18.990 / 32.934 = %57,7'dir. Oran yalnızca yorum içindir; küme sayısı ya da algoritma seçiminde kullanılmaz.
