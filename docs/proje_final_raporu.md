# Volkswagen Passat ilan fiyatı tahmini • Final raporu

**Karar** — Uygulama, kapsamı ve sınırlılıkları belirtilerek akademik proje olarak sunulabilir. Aralık 2026'da 505 ilanın 382'sinde tahmin satıcının istediği fiyattan düşüktür. Bu nedenle sistemi güncel piyasa ekspertizi veya kesin satış fiyatı olarak sunmak doğru olmaz.

## 1. Amaç ve iş problemi

Alıcı ve satıcılar benzer araçları karşılaştırırken fiyat, kilometre, donanım ve hasar beyanlarını birlikte yorumlamak ister. Sistem üç yapılandırılmış girdiden ilan fiyatı tahmin eder. Yakın emsal sayısı ve medyanı, geçmiş paket hataları ve tahmin aralığı kullanıcının bu tahmini değerlendirmesine yardım eder. Açıklama ve kaporta incelemesi ayrı bir bilgi kaynağıdır. Hedef satıcının talep ettiği TL tutarıdır. Pazarlık sonucu, ticari değer kaybı ve mekanik güvenlik ölçülmez.

## 2. Veri kaynakları ve hazırlık

| Kaynak | Kapsam ve kullanım |
|---|---|
| [Turkey Used Cars Marketplace Dataset](https://github.com/crumses/turkey-used-cars-marketplace-december-2025) | Aralık 2025. Marka ve model temizlendikten sonra Volkswagen Passat, 1988–2025, km ≥ 0 ve fiyat > 0 koşulları ile 10.639 ilan. |
| [Temmuz 2026 çalışması](https://github.com/kutluberke/turkiye-arac-deger-kaybi/tree/4922fe3bf016c63ec8733d7e9b162e41c7be3340) | Arabam.com araştırma/eğitim verisi. 399 Passat, ayrı Variant kasa hariç. 08'de paketi eksik veya eşleşmeyen iki kayıt çıkarılmış, 397 ilan kalmıştır. Yıl başına ilk sayfadan en çok 50 ilan, 2015 alt sınırı ve uç fiyat filtresi vardır. Ham dosya depo dışındadır. |
| [Aralık ilanları](../data/guncel_ilanlar.csv) | 18 Aralık 2026, Sahibinden bağlantılı 506 ilan. Tümü benzinli, 2019–2022 model ve 1.5 TSI. Yalnız demo çıkarıldı. |
| [Örnek ilanlar](../data/ornek_ilanlar.csv) | Uygulamadaki ilan sorgusu ve gösterim. Canlı site sorgusu yapılmaz. |

2025 kayıtlarının %80'i tohum 42 ile ayrıldı. 8.511 kaydın 852'si yalnız kalibrasyona ayrıldı. Kalan 7.659 kayıt eğitim ve emsal havuzudur. 2.128 test kaydı bu iki havuzun dışındadır. Unicode NFC, harf ve boşluk normalizasyonu aynı isim için farklı kodlamaları giderir. Teknik adlar korunur. 09'da tüm veride 64 kategori 62'ye inerken, aktif eğitimde 61 seçenek vardır.

## 3. Yöntem ve seçim

01'de eğitim medyanı, doğrusal Ridge ve logaritmik fiyat denendi. 02 yıl segmentlerini, 05 emsal kapsamını inceledi. 07'de Ridge, Random Forest, Extra Trees, Gradient Boosting ve HistGradientBoosting beş katlı grup doğrulamasında karşılaştırıldı. 09'da normalize edilmiş aynı yıl, km ve paket tek kat içinde tutuldu. Genel Gradient Boosting'in doğrulama MAE'si 97.226 TL ile en düşüktü. 10'da CatBoost ve XGBoost da 2015–2022 araçlarında denendi. Donanım eklenen CatBoost'un aynı alt kümedeki 2025 MAE'si 99.799 TL, önceki genel modelinki 99.035 TL idi. İki dönemde de farkın bootstrap aralığı sıfırı içerdi. Özel model genel sürümün yerini almadı.

Aktif Gradient Boosting 180 ağaç, 5 derinlik, 0,08 öğrenme oranı ve 42 tohumu kullanır. Sayısal standartlaştırma, paket kodlama ve log fiyat dönüşümü pipeline içindedir. Tahmin doğrudan TL döner. Emsal fiyatı ve hedef fiyat girdi değildir.

| 2025 sabit testinde aşama | MAE |
|---|---:|
| Eğitim medyanı | 354.396 TL |
| Yıl ve km ile Ridge | 139.342 TL |
| Log hedefli Ridge | 139.805 TL |
| Paket eklenen Ridge | 104.696 TL |
| 07 Gradient Boosting | 97.416 TL |
| 09 normalize Gradient Boosting | 99.427 TL |
| Aktif, kalibrasyon için yeniden bölünmüş model | 99.787 TL |

Başlangıç medyanına göre MAE yaklaşık %71,84 azaldı. En düşük tarihsel test hatasına göre 2.371 TL artış var. Paket standardizasyonu tek ve çift boşluğun aynı araca farklı fiyat üretmesi sorununu çözdü. Kalibrasyon için eğitim verisini azaltmak 09'a göre 360 TL ek hataya karşılık geldi. 07'deki test başarısı güncel sürümün başarısı olarak kullanılmadı.

## 4. Aralık dosyasının denetimi

`python veri_dogrulama.py data/guncel_ilanlar.csv --mevcut data/ornek_ilanlar.csv` sonucunda 0 şema hatası, 508 uyarı ve 1 bilgi bulundu.

- 506 vites alanı boş. Tramer tutarı, muayene bitiş tarihi, muayene, bakım ve mekanik sorun beyanları ile tramer bilgi kaynağı da tamamen boş. Tüm 11 kaporta alanı ve ağır hasar durumu bilinmiyor. Bunlar sıfır hasara çevrilmedi. Fiyat, yıl ve km eksik değil.
- Tek ortak örnek kimliği 1236325566. Farklı gözlem tarihli demo önceden bilindiği için ölçümden önce çıkarıldı. Başka kayıt elenmedi. 1357137922 için yıllık 64.425 km uyarısı, 1355901729 için eğitim üst sınırı olan 300.000 km'yi aşan 310.000 km bilgisi var.
- Tam satır, ilan kimliği ve URL tekrarı yok. 502 farklı açıklama var. 1329357820 / 1356840719 ve 1351624549 / 1357313835 çiftlerinde paket, yıl, km ve fiyat aynı. Farklı kimlikler aynı aracı kanıtlamadığından dört kayıt da tutuldu.
- Açıklamanın ilk bölümündeki paket 506 ilanın tamamında model sözlüğüyle eşleşti. Kalan serbest metin yalnız denetimde kullanıldı. 14 farklı yıl, 8 başka paket adı, 7 farklı açık km tutarı ve 1 yakıt işareti bulundu. Sayılar çakışabilir. Örneğin 1337810243 başlığında 57.000 km, sütunda 62.000 km bulunuyor. 1356665419 başlığındaki TDİ ile benzin ve 1.5 TSI öneki uyuşmuyor. Çıkış yılı veya görünüm dönüşümü her zaman veri hatası değildir. Kaynak doğrulanmadan düzeltme yapılmadı.

## 5. Sabit modelle dönem karşılaştırması

| Aktif model | Aralık 2025 testi | Temmuz 2026 dış doğrulama | Aralık 2026 dış doğrulama |
|---|---:|---:|---:|
| İlan | 2.128 | 397 | 505 |
| MAE | 99.787 TL | 191.148 TL | 195.186 TL |
| RMSE | 135.483 TL | 268.692 TL | 266.525 TL |
| MAPE | %7,78 | %9,99 | %9,22 |
| R² | 0,914 | 0,666 | 0,457 |
| Medyan sapma (tahmin − ilan) | −16.701 TL | −115.674 TL | −106.813 TL |
| ±%5 içinde | %43,98 | %30,98 | %36,04 |
| ±%10 içinde | %72,84 | %59,45 | %61,58 |
| ±%15 içinde | %88,06 | %77,83 | %80,99 |
| ±%20 içinde | %93,89 | %89,67 | %90,30 |
| Aralık kapsaması | %91,59 | %80,35 | %83,56 |

[11 numaralı notebook](../11_aralik_2026_dogrulama.ipynb) 505 ilanın tamamını kayıtlı model ve değişmeyen eşikle ölçer. MAE mutlak sapma ortalaması, RMSE büyük hatalara daha duyarlı karekök ortalama kare hata, MAPE gerçek fiyata göre mutlak yüzde hata ortalamasıdır. ± sütunları sınır dahil payları gösterir. R², o grubun fiyat değişkenliğine bağlıdır. Tek motor ailesindeki dar dağılım, farklı dönemler arasındaki doğrudan R² yorumunu sınırlar.

| Aralık paketi | n | MAE | MAPE | Medyan sapma | Kapsama |
|---|---:|---:|---:|---:|---:|
| Business | 261 | 169.031 TL | %8,49 | −100.418 TL | %86,21 |
| Impression | 118 | 113.143 TL | %6,60 | −27.532 TL | %92,37 |
| Elegance | 111 | 311.993 TL | %12,76 | −272.289 TL | %72,97 |
| R Line | 15 | 431.305 TL | %16,47 | −418.643 TL | %46,67 |

R Line grubu küçük. En belirgin güvenilir uyarı, 111 Elegance ilanındaki yüksek hatadır. 2020 model 190 araçta MAPE %11,61, 2021 model 136 araçta %6,75 ölçüldü. Aralık'ta düşük tahmin oranı %75,64, ortalama sapma −135.625 TL. Önceki iki dönemde düşük tahmin oranları sırasıyla %56,48 ve %78,59. Üç dönemde de medyan sapma negatif.

Aralık 2025 ve Aralık 2026 için aynı yıl, paket ve 50 bin km dilimindeki 45 ortak grupta 339 eski ve 445 yeni ilan bulundu. Aralık 2026 adetleriyle ağırlıklandırılmış MAE 129.963 TL'den 184.855 TL'ye yükseliyor. Bu ek kontrolün dışında ana sonuç daima 505 ilandır. Farkı tek başına enflasyonla açıklamak mümkün değildir. Kaynak, satıcı, zaman, kondisyon, paket ve ilan seçimi farklıdır.

Kalibrasyonda mutlak log fiyat oranının 768. sıralı değeri kullanılır. %90 hedefi dağılım benzerliği varsayımına bağlıdır. Aralık'ta 422 ilan aralıkta, 83 ilan dışında kaldı. Temmuz ve Aralık'ta %90 sağlanmadı. Sonuç tek araç veya paket için güvence vermez.

## 6. Tramer ve kondisyon

03, 04 ve 06 metin kurallarını ve Ollama deneylerini kapsar. Hibrit analiz önerisi kullanıcı aktarımıyla forma geçer. Hasar kaydı yok beyanı ile ağır hasar yok beyanı ayrı değerlendirilir. 11 parça için orijinal, boyalı, lokal boyalı, değişen ve bilinmiyor seçenekleri sayılır. Açık çelişkiler uyarı üretir. Boş tramer alanı sıfır sayılmaz. Tramerin tahmine oranı değer kaybı değildir. Ekspertiz sonucu veya fiyat katsayısı üretilmez.

### 6.1. Hibrit çıkarım ve canlı ölçüm

[12 numaralı deney](../12_hibrit_tramer_analizi.ipynb) sunum provasında gözlenen iki sorunu ele alır. Düşünme açıkken yanıt gecikebiliyor. Düşünme kapalıyken iki ayrı kayıttan yalnız ilkini seçme davranışı bildirilmişti. Bu ikinci gözlem terminal provasına aittir. Eski uygulamanın aynı örnekteki canlı tekrarında sonuç doğru çıktı ancak 10,3853 saniye sürdü.

Yeni akışta Python tutarları kaynak konumlarıyla ayrıştırıp ondalık sayı aritmetiğiyle toplar. Örnek metindeki 12.500 ve 18.750 TL kayıtları 31.250 TL eder. 45.000 TL bakım ve 1.950.000 TL satış fiyatı bu toplama girmez. İlanda ayrıca toplam varsa kalemlerle karşılaştırılır. Çelişki varsa kullanıcıdan kontrol istenir. Sıfır, bilinmeyen tutar ve ağır hasar bulunmaması ayrı yorumlanır.

Belirsiz bağlamlarda yerel qwen3:1.7b yalnız aday indekslerini JSON olarak döndürür. Düşünme kapalı, sıcaklık 0, çıktı en fazla 96 tokendir. Modelin hesapladığı veya kaynakta olmayan bir sayı kabul edilmez. Seçim eksik, geçersiz veya kuşkuluysa tutar otomatik aktarılmaz. Son 32 hatasız analiz oturum içinde saklanır. Öneriyi uygulamak için kullanıcı onayı gerekir.

| Ölçüm | Önceki akış | Hibrit |
|---|---:|---:|
| Aynı 10 metinde beklenen öneriyle eşleşme | 6/10 | 10/10 |
| Medyan analiz süresi | 6.957,2 ms | 0,1004 ms |
| Ortalama analiz süresi | 24.680,23 ms | 46,91 ms |
| En uzun analiz | 182.070,3 ms | 462,69 ms |
| İki kazalı sunum örneği | 10.385,3 ms | 5,63 ms |

Önceki sistemde bir zaman aşımı ortalamayı yükseltti. Süre, API ve Python işlemlerini kapsar. Ekran çizimi dahil değildir. İki yöntemde de teknik hatalar başarısız sayıldı. Bilgi yetersizse boş bırakmak doğru sonuç olarak etiketlendi.

57 geliştirme örneğinde 54 yerel ve üç canlı API yolunun tamamı beklenen öneriyi verdi. GPU üzerinde üç canlı hibrit çağrının medyanı 173 ms idi. Ayrı bir yük denemesinde üç çağrı yaklaşık 7,81 saniyede elle girişe döndü. Kapalı yerel bağlantı noktası ile servis yokluğu da sınandı. Bekleme sınırı istemci içindir. Sunucuda işlem daha uzun sürebilir. Bu küçük, elle seçilmiş senaryo grubu genelleme başarısını veya Ollama'nın tek başına doğruluğunu ölçmez. Tekrar anlatılan kazalar, yazıyla belirtilmiş TL tutarları ve örtük ifadeler inceleme gerektirebilir.

## 7. Teknik denetim ve darboğazlar

- **Sızıntı ve bağımsızlık.** Kayıtlı eğitim satırları kaynak ayrımıyla eşleşti. Aralık değerlendirmesi yalnız yıl, km ve paket kullanır. Eğitim, kalibrasyon veya eşik güncellemesi yoktur. Eğitime göre aynı üç girdi / ayrıca aynı fiyat sayıları kalibrasyonda 378 / 10, 2025 testinde 946 / 27, Temmuz'da 138 / 0, Aralık'ta 182 / 2. Girdi çakışması tek başına veri sızıntısı kanıtı değildir. İlk veri setinde araç kimliği bulunmadığından araç düzeyinde bağımsızlık doğrulanamaz. Önceki testlerin tekrar incelenmesi de seçim yanlılığı riski yaratır.
- **Hesaplar.** Kayıtlı modelden tekrar hesaplanan 2025 ve Temmuz sonuçları toplu dosyayla eşleşti. 05'in kayıtlı çıktısı 104.706 TL gösteriyor. Güncel hücrenin hesap bölümü çalıştırıldığında 104.696 TL bulundu ve kodun kontrolü geçti. Bu raporda yeniden hesaplanan sayı kullanıldı. 01'de 12 kod hücresinin yürütme sayacı boş. Geçmiş defterlerin tamamı yeniden çalıştırılmadı.
- **Bakım.** 09 ve 10'da kullanılmayan GridSearchCV, zaman ölçümü ve bazı metrik içe aktarımları var. 03, 04 ve 06'daki dinamik kod nedeniyle salt statik taramayla `re` gereksiz sayılamaz. 09 ve 10 normalizasyon kodunun kopyalarını taşıyor. Geçmiş deneyleri korumak için silinmedi. Git'te takip edilen `__pycache__/passat_model.cpython-312.pyc` gereksiz bir derleme çıktısıdır. 02, 05 ve 07'nin CSV yazan hücreleri tarihsel çıktıları yenileyebilir. Aktif model değişirse Aralık özetinin de yenilenmesi gerekir.
- **Bağımlılıklar.** Uygulama ve testler için Python 3.12.7 ile dokuz sürüm sabitlendi. Çevrimdışı kurulum denetimi ve pip check başarılı. Notebook ek paketleri README'de ayrıdır. Harici Temmuz verisinin yerel yolu ve Ollama canlı deneyleri ayrı gereksinimlerdir.
- **Testler.** 163 mevcut test ve hibrit analiz için eklenen 70 test geçti. Streamlit AppTest ile iki sekme, demo fiyatı, emsaller, form, kaporta, filtreler ve dönem tablosu denetlendi. Ollama bağlantı hatası kontrollü olarak simüle edildi. Uygulama hata mesajı gösterdi, 6.670 TL tramer ve 2.285.664 TL tahmin korundu. Canlı API ölçümleri otomatik testlerden ayrı yapıldı. Streamlit'in Altair tema çağrısı bir kullanımdan kaldırma uyarısı verdi.

## 8. Sonuç ve sonraki çalışmalar

Proje tekrarlanabilir bir akademik karşılaştırma ve çalışan demo sunuyor. Güncel piyasa için özellikle Elegance ve 2020 gruplarında düşük tahmin riski açıklanmalıdır. Gelecek çalışmada farklı kaynak ve aylardan dengeli örnekler, araç bazında tekrarı kontrol edebilen anonim kimlikler ve mümkünse doğrulanmış satış bedelleri toplanmalıdır. Eğitim ve kalibrasyon güncellemelerinden önce yeni bir dönem ayrılmalı, sonrasında kapsama yeniden ölçülmelidir. Bu aşamada fiyat çarpanı uygulanmadı.
