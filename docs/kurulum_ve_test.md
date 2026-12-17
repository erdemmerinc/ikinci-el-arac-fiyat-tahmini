# Kurulum ve test raporu

- **Tarih:** 17.12.2026
- **Test eden:** Göktuğ Yeter
- **Sürüm:** `main`, `497977c`
- **Ortam:** Windows, Anaconda Prompt, Python 3.12, Chrome
- **Tramer okuma için:** Ollama ve `qwen3:1.7b`

## Sonuç

Uygulama açıldı, fiyat tahmini ve tramer okuma beklendiği gibi çalıştı. README'deki kurulum komutuyla **Model analizi** sekmesi hata verdi. `pyarrow` sürümü değiştirilince hata düzeldi.

## Test adımları

| Adım | Görülen sonuç | Durum |
|---|---|---|
| README'deki paketleri kurma | Kurulum hatasız tamamlandı | Başarılı |
| Uygulamayı açma | `http://127.0.0.1:8502` adresinde açıldı | Başarılı |
| Model analizi sekmesi, ilk deneme | Grafik yerine `ImportError` çıktı, model yılı paneli görünmedi | **Hatalı** |
| Model analizi sekmesi, düzeltmeden sonra | Grafik ve tablo geldi. 2020-2025 için 429 ilan, 115.836 TL ortalama hata, +11.242 TL medyan sapma | Başarılı |
| `1236325566` numaralı ilanı getirme | 2021, 107.000 km, 1.5 TSI Elegance. Sağ arka kapı ve sağ arka çamurluk "Boyalı" | Başarılı |
| Fiyat tahmini | Tahmin 1.758.848 TL, satıcı fiyatı 2.325.000 TL, yakın emsal 0 | Başarılı |
| Formu temizleme | Yıl 2017, km 150.000 oldu. Diğer alanlar boşaldı, kaporta "Bilinmiyor" oldu | Başarılı |
| `22.500 TL hasar işlenmiş` | 22.500 TL önerildi. Onay verilmeden tramer kutusu dolmadı | Başarılı |
| Öneriyi kutuya aktarma | Tutar tramer kutusuna geçti | Başarılı |
| Öneriden sonra formu temizleme | Eski öneri ve kutudaki tutar kayboldu | Başarılı |
| `Hasar onarımına 22.500 TL harcadım` | "Kullanıcı kontrolü gerekli." yazdı. Tutar önerilmedi, aktarma düğmesi çıkmadı | Başarılı |

## Bulunan sorunlar

### 1. Model analizi sekmesi açılmıyor (önemli)

Hata mesajı:

```text
ImportError: pyarrow requires NumPy 2.0 or newer, found 1.26.4
```

**Nedeni:** README'deki kurulum komutunda `pyarrow` sürümü yazmıyor. Bu yüzden en yeni sürüm olan 26.0.1 kuruldu ve projedeki `numpy==1.26.4` ile uyuşmadı.

**Çözüm:** Aşağıdaki komuttan sonra uygulama yeniden başlatıldı ve sekme açıldı.

```powershell
python -m pip install pyarrow==17.0.0
```

**Öneri:** README'deki kurulum komutuna `pyarrow==17.0.0` eklenmeli.

### 2. README'deki 4. demo adımı eski ekranı anlatıyor

README, hata panelinin sayfanın altında olduğunu söylüyor. Panel yeni ekranda **Model analizi** sekmesinde.

### 3. Önerilen tutar virgülle yazılıyor

Öneride `22,500 TL`, kaynak cümlede `22.500 TL` yazıyor. Türkçede virgül ondalık ayırıcı olduğu için öneri de noktalı yazılmalı.

## Takıldığım yerler

- İlk indirdiğim sürüm, ekran yenilenmeden birkaç dakika öncesine aitti. `main`'i tekrar indirdim. Paketleri yeniden kurmadım, ilk klasördeki `.venv` ortamını kullandım.
- README komutları PowerShell için yazılmış. Anaconda Prompt'ta ortamı `.venv\Scripts\activate.bat` ile açtım.
- `cd` komutunda klasör yolunu yazarken zorlandım. README'ye örnek bir yol eklenebilir.

## Not

Bu ilanda tahmin, satıcı fiyatının 566.152 TL altında kaldı. Uygulama, eğitim verisinde aynı yıl ve pakette 2 ilan olduğunu, yakın kilometrede ilan olmadığını gösterdi. Bu yüzden bu tahmine temkinli yaklaşılmalı.
