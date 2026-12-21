# İkinci El Araç İlanlarında Açıklama Destekli Fiyat Tahmini
İkinci el araç ilanlarındaki serbest metin açıklamalarını (boya, tramer, ekstra donanım, gizli hasar, bakım geçmişi) LLM ile çekip "gizli değer / yıpranma katsayısı" çıkarmak.

## Eğitim veri seti

Passat fiyat modeli, Turkey Used Cars Marketplace Dataset (December 2025)
veri setinden filtrelenen Volkswagen Passat ilanlarıyla eğitilmiştir.

Kaynak: https://github.com/crumses/turkey-used-cars-marketplace-december-2025

[Model karşılaştırması](07_model_karsilastirma.ipynb) aynı 8.511 eğitim ve
2.128 test ilanını kullanır. Beş katlı çapraz doğrulamada seçilen Gradient
Boosting modelinde 180 ağaç, 0,08 öğrenme oranı, en fazla 5 seviye derinlik
ve random_state=42 kullanılır. Test MAE değeri Ridge ile 104.696 TL,
Gradient Boosting ile 97.416 TL’dir. Hata %6,95 azalmıştır.

`data/ornek_ilanlar.csv`, uygulamada ilan numarasıyla araç getirme ve
kaporta şemasını deneme için kullanılan örnek kayıtları içerir.

## Kurulum ve çalıştırma

Komutları `app.py` dosyasının bulunduğu proje kökünde çalıştırın. Aşağıdaki
kurulum adımları Windows PowerShell içindir. Python 3.12.7 ile yerelde
doğrulanan paket sürümleri kurulum komutunda belirtilmiştir.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install streamlit==1.37.1 pandas==2.2.2 numpy==1.26.4 joblib==1.4.2 scikit-learn==1.5.1 scipy==1.13.1 requests==2.32.3 pyarrow==17.0.0
```

Uygulamayı başlatın ve tarayıcıda [http://127.0.0.1:8502](http://127.0.0.1:8502)
adresini açın.

```powershell
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502 --server.headless true
```

Uygulama depodaki hazır modeli
[`models/passat_gradient_boosting.joblib`](models/passat_gradient_boosting.joblib)
dosyasından yükler. Model, TransformedTargetRegressor ile doğrudan TL
döndürür. Önceki Ridge modeli `models/passat_fiyat_modeli.joblib` dosyasındadır.

## Otomatik testler (CI)

GitHub Actions, `main` dalına gönderim yapıldığında veya `main` dalını hedefleyen
bir pull request açıldığında ya da güncellendiğinde tüm testleri Ubuntu ve
Python 3.12.7 ile çalıştırır. Bir test başarısız olursa iş akışı başarısız olarak
işaretlenir. Uygulama testleri depodaki hazır fiyat modelini kullanır ve Ollama
kurulumu gerektirmez.

Yerelde, yukarıdaki uygulama paketlerini kurduktan sonra proje kökünde çalıştırın.

```powershell
python -m pip install pytest==7.4.4
python -m pytest -v
```

## Uygulama nasıl çalışır?

- **İlanı getir** düğmesi girilen numarayı
  [`data/ornek_ilanlar.csv`](data/ornek_ilanlar.csv) dosyasında arar ve eşleşen
  kaydın bilgilerini forma aktarır.
- Mevcut fiyat modeli tahmin girdisi olarak yalnızca **model yılı**, **kilometre**
  ve **motor/paket** seçimini kullanır. Açıklamadan çıkarılan tramer bilgisi
  formda kullanıcıya gösterilir.
- **Model analizi** sekmesi beş modelin MAE, R², MAPE ve hata aralığı
  sonuçlarını `data/model_karsilastirma.csv` dosyasından okur. Aktif modelin
  yıl ve kilometre sonuçları `data/gradient_boosting_yil.csv` ve
  `data/gradient_boosting_km.csv` dosyalarındadır.

### İsteğe bağlı tramer okuma

Ollama ve `qwen3:1.7b` modeli yalnızca **Açıklamadan tramer oku** özelliğini
denemek için gereklidir. Ollama’yı kurun. Hizmet çalışmıyorsa ayrı bir terminalde
`ollama serve` komutuyla başlatın. Ardından modeli indirin.

```powershell
ollama pull qwen3:1.7b
```

Uygulama yerel Ollama hizmetini `http://localhost:11434` adresinden kullanır.
**İlan açıklaması** alanına metin girin veya kayıtlı bir ilan getirin. Ardından
**Açıklamadan tramer oku** düğmesine basın. Bir tutar önerilirse inceleyip
**Öneriyi kutuya aktar** düğmesiyle tramer alanına aktarabilirsiniz.

## Demo senaryosu

1. **Kayıtlı ilan numarası** alanına `1236325566` yazın ve **İlanı getir**
   düğmesine basın. Formda 2021 model yılı, 107.000 km ve 1.5 TSI Elegance
   bilgilerini kontrol edin.
2. **Fiyat tahmin et** düğmesine basın. Depodaki model bu ilan için
   **1.853.262 TL** tahmin üretir. CSV’deki satıcı fiyatı **2.325.000 TL** olarak
   ayrıca gösterilir.
3. **Yeni araç / Formu temizle** düğmesine basın. İlan numarası, tahmin, satıcı
   fiyatı, motor/paket, açıklama ve tramer bilgileri temizlenir. Model yılı
   2017’ye, kilometre 150.000’e, kaporta parçaları **Bilinmiyor** durumuna döner.
4. **Model analizi** sekmesinde **Model yılına göre hata analizi** panelini açın.
   **Model yılı grubu** listesinden **2020-2025**’i seçin. Panel **429** test
   ilanı, **111.793 TL** ortalama mutlak hata ve **-15.184 TL** medyan sapma gösterir.
5. **Kilometreye göre hata analizi** panelinde **100.000-199.999** grubunu
   seçin. 924 ilan için ortalama mutlak hata 97.255 TL’dir.
6. **Fiyat tahmini** sekmesinde 2019, 95.000 km ve 1.5 TSI Elegance girip
   tahmin alın. Beklenen sonuç **1.826.328 TL**’dir.
