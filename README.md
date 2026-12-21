# İkinci El Araç İlanlarında Açıklama Destekli Fiyat Tahmini

Volkswagen Passat için model yılı, kilometre ve motor/paketten ilan fiyatı
ve tahmin aralığı üretir. İlan açıklaması, tramer ve kaporta beyanları ayrı
değerlendirilir. Uygulama satış bedeli veya değer kaybı hesaplamaz.

[Final raporu](docs/proje_final_raporu.md) · [Aralık 2026 doğrulaması](11_aralik_2026_dogrulama.ipynb)

## Eğitim veri seti

Passat fiyat modeli, Turkey Used Cars Marketplace Dataset (December 2025)
veri setinden filtrelenen Volkswagen Passat ilanlarıyla eğitilmiştir.

Kaynak: https://github.com/crumses/turkey-used-cars-marketplace-december-2025

## Aktif fiyat modeli

[09'daki genel Gradient Boosting](09_veri_temizleme_ve_model_iyilestirme.ipynb)
1988–2025 aralığını destekler. 180 ağaç, 0,08 öğrenme oranı, en fazla 5 seviye
derinlik ve random_state=42 kullanılır. Eğitim, tahmin, ilan eşleştirme ve emsal
sayımı aynı paket yazımını kullanır. Harf ve boşluk farkları giderilir.
TSI ve e-TSI gibi teknik ayrımlar korunur. Açılır listede 61 seçenek vardır.
Tramer ve kaporta bilgileri fiyatı değiştirmez.

2025'teki 10.639 kayıt önce 07'deki gibi 8.511 eğitim ve 2.128 test ilanına
ayrıldı. Eğitim grubundan rastgele 852 ilan kalibrasyona ayrıldı
(test_size=0.1, random_state=42). Kalan 7.659 ilan modeli ve emsal havuzunu oluşturur.
Kalibrasyon ve test fiyatları model eğitimine veya emsal medyanına girmez.

### Tahmin aralığı ve değerlendirme

Split conformal yönteminde kalibrasyon skorları `|log(ilan fiyatı / tahmin)|`
olarak hesaplanır. Küçükten büyüğe 768. skor
`ceil((852 + 1) × 0,90)` sırasına karşılık gelir. Eşik q ≈ 0,172833'tür.
Alt ve üst sınırlar `tahmin × exp(−q)` ve `tahmin × exp(q)` ile bulunur.
%90 hedefi benzer dağılımdan gelen ilanların geneli içindir. Tek bir araç,
paket veya güncel piyasa için kapsama garantisi vermez.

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

18 Aralık 2026 tarihli `data/guncel_ilanlar.csv` yalnızca doğrulama içindir.
506 ilandan 1236325566 numaralı demo çıkarıldı. Kalan 505 ilan 2019–2022
model 1.5 TSI araçlara aittir. Model 382 ilanda düşük tahmin verdi.
422 ilan tahmin aralığında kaldı. Bu sonuç tüm pazara genellenemez.

[07'deki önceki modelin](07_model_karsilastirma.ipynb) 2025 MAE değeri
97.416 TL, kalibrasyon öncesi normalize modelinki 99.427 TL idi.
Aktif sürümde hata sırasıyla 2.371 TL ve 360 TL daha yüksek.
[08'deki dış örneklem](08_guncel_piyasa_degerlendirme.ipynb) daha önce incelendi.
Yıl başına ilk sayfadan en çok 50 ilan seçilmiş ve uç fiyatlar filtrelenmiştir.
Sonuçlar keşifseldir. Araç bileşimi ve kaynak farkları genellemeyi sınırlar.
2026 ilanları eğitim ve kalibrasyonda kullanılmaz.

Uygulama hazır dosyalarla çalışır. Yalnız modeli ve toplu raporları yeniden
üretmek isterseniz [araştırma ve eğitim amaçlı Temmuz CSV'sini](https://github.com/kutluberke/turkiye-arac-deger-kaybi/blob/4922fe3bf016c63ec8733d7e9b162e41c7be3340/data/veri_tum_ilanlar.csv)
depo dışında saklayın. İlanlar arabam.com'a aittir. Aşağıdaki komut aktif
modeli ve `data/aktif_*.csv` dosyalarını yeniden yazar. Böyle bir değişiklikten sonra
11 numaralı notebook da yeniden çalıştırılmalıdır. Normal kullanımda buna gerek yoktur.

```powershell
python model_hazirla.py "C:\veri\veri_tum_ilanlar.csv"
```

`data/ornek_ilanlar.csv`, uygulamada ilan numarasıyla araç getirme ve
kaporta şemasını deneme için kullanılan örnek kayıtları içerir.

## Kurulum ve çalıştırma

Komutları `app.py` dosyasının bulunduğu proje kökünde çalıştırın. Aşağıdaki
kurulum adımları Windows PowerShell içindir. Python 3.12.7 ile yerelde
doğrulanan paket sürümleri kurulum komutunda belirtilmiştir.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Uygulamayı başlatın ve tarayıcıda [http://127.0.0.1:8502](http://127.0.0.1:8502)
adresini açın.

```powershell
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true
```

Uygulama depodaki hazır modeli
[`models/passat_normalize_gb.joblib`](models/passat_normalize_gb.joblib)
dosyasından yükler. Model, TransformedTargetRegressor ile doğrudan TL
döndürür. Önceki Gradient Boosting modeli `models/passat_gradient_boosting.joblib`, Ridge modeli `models/passat_fiyat_modeli.joblib` dosyasındadır.

## Doğrulama notebook'unu çalıştırma

`requirements.txt` uygulama ve pytest içindir. Notebook için ayrıca aşağıdaki
paketleri kurup proje kökünde aynı Python ortamını seçin.

```powershell
python -m pip install jupyterlab matplotlib==3.9.2
python -m jupyter lab 11_aralik_2026_dogrulama.ipynb
```

Tüm hücreleri sırayla çalıştırın. Notebook kayıtlı modeli okur ve yalnız
`data/aralik_2026_ozet.csv` dosyasını yeniler. Temmuz için toplu sonuçları
kullanır. 08–10 için harici Temmuz CSV'sinin yolu `PASSAT_2026_CSV` ile
belirtilir. 10 için ek olarak `catboost==1.2.8` ve `xgboost==2.1.4`
gerekir. 03, 04 ve 06'daki canlı deneyler için Ollama gerekir.

## Otomatik testler (CI)

GitHub Actions, `main` dalına gönderim yapıldığında veya `main` dalını hedefleyen
bir pull request açıldığında ya da güncellendiğinde tüm testleri Ubuntu ve
Python 3.12.7 ile çalıştırır. Bir test başarısız olursa iş akışı başarısız olarak
işaretlenir. Uygulama testleri depodaki hazır fiyat modelini kullanır ve Ollama
kurulumu gerektirmez.

Yerelde, yukarıdaki uygulama paketlerini kurduktan sonra proje kökünde çalıştırın.

```powershell
python -m pytest -v
```

## Uygulama nasıl çalışır?

- **İlanı getir** düğmesi girilen numarayı
  [`data/ornek_ilanlar.csv`](data/ornek_ilanlar.csv) dosyasında arar ve eşleşen
  kaydın bilgilerini forma aktarır.
- Mevcut fiyat modeli tahmin girdisi olarak yalnızca **model yılı**, **kilometre**
  ve **motor/paket** seçimini kullanır. Açıklamadan çıkarılan tramer bilgisi
  formda kullanıcıya gösterilir.
- **Tahmin değerlendirmesi** aynı yıl, paket ve ±20.000 km içindeki eğitim
  ilanlarının medyanını gösterir. Paket performansı tüm yıllardaki test
  ilanlarından hesaplanır. 30'dan az test ilanında oranlar gösterilmez.
- **Model analizi** üç dönemi karşılaştırır. Aktif sonuçlar
  `data/aktif_piyasa.csv`, `data/aralik_2026_ozet.csv`, `data/aktif_yil.csv`, `data/aktif_km.csv` ve
  `data/aktif_paket.csv` içindedir. Geçmiş beş modelin karşılaştırması
  `data/model_karsilastirma.csv` dosyasından gelir.

### Araç kondisyon değerlendirmesi

Kaporta şemasının altındaki kart 11 parçayı orijinal, boyalı, lokal boyalı,
değişen ve bilinmiyor olarak sayar. Bilinmeyen parçalar orijinal sayılmaz.
İşlem bildirilen parçalar ve kontrol önerileri seçimlerle birlikte güncellenir.
Kaput veya tavan değişimi ayrıca belirtilir. Bu özet ekspertiz yerine geçmez.

İlan açıklamasındaki açık boyasız, değişensiz, tamamen orijinal ve hasar kaydı
yok beyanları seçimlerle karşılaştırılır. Uyarılar kontrol amaçlıdır.
Kurallar her ifade biçimini tanımayabilir. Kayıt bulunmaması boyasızlık kanıtı değildir.

Kart yalnız tramer kutusundaki tutarı kullanır. Kayıtlı ilanın tutarını
düzenleyebilir veya Ollama önerisini **Öneriyi kutuya aktar** ile onaylayabilirsiniz.
Boş alan bilinmeyen tutarı, 0 TL ise sıfır beyanını ifade eder. Fiyat tahmininden
sonra gösterilen yüzde, girilen tutarın tahmini ilan fiyatına oranıdır.
Bu oran değer kaybını ölçmez. Geçmiş onarım tutarları güncel maliyetleri
yansıtmayabilir. Kondisyon bilgileri fiyatı veya emsal sayısını değiştirmez.

### Hibrit tramer analizi

**Açıklamadan tramer oku** önce yerel Python kurallarını çalıştırır. Açık kayıtlar
için Ollama gerekmez. Örnek sunum metni:

> İki ayrı kazadan 12.500 TL ve 18.750 TL tramer kaydı bulunmaktadır. Bakıma 45.000 TL harcadım. Fiyatım 1.950.000 TL.

İki kalem **12.500 TL + 18.750 TL = 31.250 TL** olarak gösterilir. Bakım ve
satış fiyatı dışarıda kalır. Ayrıca bildirilen toplam tekrar eklenmez.
Çelişkili toplamda elle kontrol istenir. “Ağır hasar yok” tek başına sıfır
tramer önermez. Kaydın olduğu ancak tutarın belirtilmediği durumda alan boş
bırakılabilir. Kaynak ifadeyi, yöntemi ve süreyi kontrol edip **Öneriyi kutuya
aktar** düğmesine basın. Kutuyu elle düzenleyebilirsiniz. Analiz tek başına
kutunun değerini değiştirmez.

Bağlamı belirsiz parasal adaylarda yerel Ollama kullanılır. İsteğe bağlı
kurulum için Ollama hizmetini başlatın ve modeli indirin.

```powershell
ollama pull qwen3:1.7b
ollama ps
```

Hizmet çalışmıyorsa ayrı terminalde `ollama serve` kullanılabilir.
Uygulama `http://127.0.0.1:11434/api/chat` üzerinden düşünme kapalı,
sıcaklık 0 ve en fazla 96 çıktı tokenı ile JSON ister. Model yalnız
metindeki adayları işaretler. Tutar hesabını Python yapar. Servis hatasında
veya bekleme bütçesi dolduğunda manuel giriş kullanılabilir. Oturumdaki
son 32 hatasız analiz saklanır. Önbellekte gösterilen süre ilk analize aittir.

[12 numaralı deney](12_hibrit_tramer_analizi.ipynb) ölçümleri ve sınırları
açıklar. Kayıtlı sonuçları incelemek için Ollama gerekmez. Canlı tekrarda
yerel servis ve eski sürümü içeren Git geçmişi gerekir. Otomatik testler
servisi taklit eder.

Önbelleksiz canlı denemede 57 metnin 54’ü Python ile çözüldü. Kalan üç
metin için yerel Ollama çağrıldı. Sunum örneği 5,63 ms sürdü. Bu sonuçlar
geliştirme senaryolarına aittir. Daha önce anlatılmış bir kazanın tekrarı
ve dolaylı ifadeler için kaynakları ayrıca kontrol edin.

## Demo senaryosu

1. **Kayıtlı ilan numarası** alanına `1236325566` yazın ve **İlanı getir**
   düğmesine basın. Formda 2021 model yılı, 107.000 km ve 1.5 TSI Elegance
   bilgilerini kontrol edin.
2. **Fiyat tahmin et** düğmesine basın. Depodaki model bu ilan için
   **2.285.664 TL** tahmin üretir. CSV’deki satıcı fiyatı **2.325.000 TL** olarak
   ayrıca gösterilir. Aralık 1.922.879–2.716.895 TL, 24 yakın emsalin
   medyanı 2.390.000 TL'dir. 69 Elegance test ilanında MAE 196.988 TL,
   MAPE %8,96 ve ±%10 başarı %66,67'dir.
   Kaporta şemasının altında sağ arka kapı ve sağ arka çamurluk boyalı,
   9 parça bilinmiyor olarak görünür. 6.670 TL tramerin tahmine oranı %0,29'dur.
3. **Yeni araç / Formu temizle** düğmesine basın. İlan numarası, tahmin, satıcı
   fiyatı, motor/paket, açıklama ve tramer bilgileri temizlenir. Model yılı
   2017’ye, kilometre 150.000’e, kaporta parçaları **Bilinmiyor** durumuna döner.
4. **Model analizi** sekmesinde **Model yılına göre hata analizi** panelini açın.
   **Model yılı grubu** listesinden **2020-2025**’i seçin. Panel **429** test
   ilanı, **121.135 TL** ortalama mutlak hata ve **-20.543 TL** medyan sapma gösterir.
5. **Kilometreye göre hata analizi** panelinde **100.000-199.999** grubunu
   seçin. 924 ilan için ortalama mutlak hata 99.133 TL’dir.
6. **Fiyat tahmini** sekmesinde 2019, 95.000 km ve 1.5 TSI Elegance girip
   tahmin alın. Beklenen sonuç **2.201.086 TL**’dir.
