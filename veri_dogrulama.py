"""data/ornek_ilanlar.csv için hatalı kayıt denetimi.

Kullanım (proje kökünden):

    python veri_dogrulama.py                      # data/ornek_ilanlar.csv dosyasını denetler
    python veri_dogrulama.py yeni_ilanlar.csv --mevcut data/ornek_ilanlar.csv
                                                  # eklemeden önce yeni dosyayı, mevcut
                                                  # kayıtlarla çakışma dahil denetler

Çıkış kodu: en az bir HATA varsa 1, yoksa 0 (UYARI çıkış kodunu etkilemez).

Seviyeler:
    HATA  - Kayıt veri sözlüğüne aykırı ya da uygulamayı yanlış çalıştırır. Eklenmemeli.
    UYARI - Kayıt şüpheli. Kaynak ilana bakılıp karar verilmeli.
    BİLGİ - Kayıt hatalı değil, ama modelin eğitim aralığının dışında (örn. çok yüksek km).

Yalnızca standart kütüphane kullanır (pandas/streamlit gerekmez).
Kurallar veri sözlüğüne (docs/veri-sozlugu.md) ve app.py'deki davranışa dayanır;
app.py değişirse aşağıdaki sabitler de güncellenmelidir.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import statistics
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

HATA = "HATA"
UYARI = "UYARI"
BILGI = "BİLGİ"

PROJE = Path(__file__).parent
VARSAYILAN_CSV = PROJE / "data" / "ornek_ilanlar.csv"
VARSAYILAN_REFERANS = PROJE / "data" / "turkey_used_cars.csv"
UYGULAMA_DOSYASI = PROJE / "app.py"

# --- Şema (docs/veri-sozlugu.md) -------------------------------------------------

PARCALAR = (
    "kaput", "tavan", "bagaj_kapagi",
    "sol_on_kapi", "sag_on_kapi", "sol_arka_kapi", "sag_arka_kapi",
    "sol_on_camurluk", "sag_on_camurluk", "sol_arka_camurluk", "sag_arka_camurluk",
)

SUTUNLAR = (
    "ilan_id", "gozlem_tarihi", "marka", "model", "model_yili", "km", "yakit", "vites",
    "aciklama", "fiyat", "para_birimi", "kaynak_url", *PARCALAR,
    "tramer_tutari_tl", "agir_hasar_kaydi", "muayene_bitis_tarihi", "muayene_beyani",
    "bakim_beyani", "mekanik_sorun_beyani", "tramer_bilgi_kaynagi",
)

PARCA_DURUMLARI = ("orijinal", "lokal_boyali", "boyali", "degismis", "bilinmiyor")
HASAR_DEGERLERI = ("var", "yok", "bilinmiyor")

# Bilinen değerler; sahada yeni bir değer çıkarsa buraya eklenebilir.
YAKITLAR = ("Benzin", "Dizel", "LPG", "Hibrit", "Elektrik")
VITESLER = ("Manuel", "Otomatik", "Yarı Otomatik")

MARKA, MODEL = "volkswagen", "passat"

# --- Uygulama / model sınırları ----------------------------------------------------

def uygulama_yil_araligi(yol: Path = UYGULAMA_DOSYASI) -> tuple[int, int]:
    """app.py'deki 'Model yılı' alanının (min, max) sınırını okur.

    Böylece formun sınırı değişince bu dosyayı elle güncellemek gerekmez.
    app.py okunamazsa ya da alan bulunamazsa 1988-2025 varsayılır.
    """
    try:
        kaynak = Path(yol).read_text(encoding="utf-8")
    except OSError:
        return (1988, 2025)
    m = re.search(r'"Model yılı",\s*min_value=(\d+),\s*max_value=(\d+)', kaynak)
    return (int(m[1]), int(m[2])) if m else (1988, 2025)


# app.py: st.number_input("Model yılı", min_value=..., max_value=...)
YIL_ARALIGI = uygulama_yil_araligi()
# Eğitim verisindeki model yılı grupları (data/segment_sonuclari.csv ile aynı).
YIL_GRUPLARI = ((1988, 2009), (2010, 2014), (2015, 2019), (2020, 2025))

KM_MUTLAK_UST = 1_000_000          # bunun üstü gerçekçi değil
YILLIK_KM_UST = 60_000             # eğitim verisinde yıllık km'nin %99,6'sı bunun altında
DUSUK_KM_ESIGI = 1_000             # >= 3 yaşındaki araçta bunun altı şüpheli
FIYAT_MUTLAK_ALT = 50_000          # eğitim verisinin en ucuz Passat'ı 185.000 TL
FIYAT_MUTLAK_UST = 10_000_000      # en pahalısı 3.725.000 TL
FIYAT_CARPAN_ALT, FIYAT_CARPAN_UST = 0.4, 2.5   # model yılı grubunun medyanına oranla

ID_DESENI = re.compile(r"[A-Za-z0-9_-]+")
TARIH_DESENI = re.compile(r"\d{4}-\d{2}-\d{2}")
BINLIK_AYRACI = re.compile(r"\d{1,3}(?:[.,]\d{3})+")
TUTAR_DESENI = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)\s*(bin\b)?\s*(tl\b|lira\b)?")
# Tutarın hasar/tramer ifadesine bitişik olduğu durumlar: "Tramer tutarı 6670 TL", "10.000 TL tramer".
TUTAR_ONCESI = re.compile(r"\b(?:tramer|hasar)(?:\s+(?:kaydı|tutarı|bedeli))?\s*[:\-]?\s*$")
TUTAR_SONRASI = re.compile(r"\s*(?:ağır\s+)?(?:tramer|hasar)\b")
# app.py'deki acik_kayit_yok_beyani ile aynı ifade: "tramer kaydı yok", "hasar kaydı yoktur".
KAYIT_YOK = re.compile(
    r"\b(?<!ağır\s)(?:tramer|hasar)\s+kaydı\s+(?:yoktur|yok|bulunmamaktadır|bulunmuyor)\b"
)
AGIR_YOK = re.compile(
    r"ağır\s+hasar(?:\s+kaydı)?\s*(?:yoktur|yok|bulunmuyor|bulunmamaktadır|olmadığı)"
)
AGIR_VAR = re.compile(
    r"ağır\s+hasar(?:\s+kaydı)?\s*(?:vardır|var|bulunmaktadır|mevcuttur|mevcut)"
)
TURKCE_ASCII = str.maketrans("ıİğĞşŞüÜöÖçÇ", "iigGsSuUoOcC")


@dataclass(frozen=True)
class Bulgu:
    satir: int | None      # dosyadaki satır numarası (başlık = 1); None = dosya düzeyi
    ilan_id: str
    seviye: str
    alan: str
    mesaj: str

    def __str__(self) -> str:
        yer = f"satır {self.satir}" if self.satir else "dosya"
        kimlik = f" ilan {self.ilan_id}" if self.ilan_id else ""
        return f"{yer}{kimlik} [{self.seviye}] {self.alan}: {self.mesaj}"


@dataclass(frozen=True)
class ReferansVeri:
    """Eğitim verisindeki Passat ilanlarından çıkarılan makul aralıklar."""

    grup_medyanlari: dict[tuple[int, int], float]
    km_en_cok: int

    def medyan(self, yil: int) -> float | None:
        for (alt, ust), deger in self.grup_medyanlari.items():
            if alt <= yil <= ust:
                return deger
        return None


# --- Yardımcılar -----------------------------------------------------------------

def _tl(sayi: float) -> str:
    return f"{sayi:,.0f}".replace(",", ".")


def _sayi(metin: str) -> tuple[float | None, str | None]:
    """Metni sayıya çevirir. (değer, hata) döndürür; ikisinden biri None'dır."""
    m = metin.strip()
    if not m:
        return None, "boş"
    if BINLIK_AYRACI.fullmatch(m):
        return None, f"'{m}' binlik ayracı içeriyor; ayraçsız yazın (örn. 180000)"
    try:
        deger = float(m)
    except ValueError:
        return None, f"'{m}' sayı değil"
    if not math.isfinite(deger):
        return None, f"'{m}' sayı değil"
    return deger, None


def _tam_sayi(metin: str) -> tuple[int | None, str | None]:
    deger, hata = _sayi(metin)
    if hata:
        return None, hata
    if deger != int(deger):
        return None, f"'{metin.strip()}' tam sayı olmalı"
    return int(deger), None


def _tarih(metin: str) -> date | None:
    m = metin.strip()
    if not TARIH_DESENI.fullmatch(m):
        return None
    try:
        return date.fromisoformat(m)
    except ValueError:
        return None


def _kucuk_harf(metin: str) -> str:
    """app.py'deki acik_kayit_yok_beyani ile aynı Türkçe küçük harf dönüşümü."""
    return metin.translate(str.maketrans("Iİ", "ıi")).lower()


def _secenek_bulgusu(deger: str, secenekler: tuple[str, ...]) -> tuple[str, str] | None:
    """Değer geçerli değilse (seviye, mesaj) döndürür."""
    if deger in secenekler:
        return None
    if not deger.strip():
        return HATA, f"boş; bilinmiyorsa 'bilinmiyor' yazılmalı ({', '.join(secenekler)})"
    sade = deger.strip().lower()
    if sade in secenekler:
        # app.py strip().lower() yaptığı için uygulama çalışır, ama veri temiz değil.
        return UYARI, f"'{deger}' küçük harfli, boşluksuz yazılmalı: '{sade}'"
    ascii_hali = sade.translate(TURKCE_ASCII).lower()
    if ascii_hali in secenekler:
        # app.py bu değeri sessizce 'bilinmiyor'a çevirir; bilgi kaybolur.
        return HATA, f"'{deger}' Türkçe karakter içeriyor; '{ascii_hali}' yazılmalı"
    return HATA, f"'{deger}' geçersiz; şunlardan biri olmalı: {', '.join(secenekler)}"


# --- Referans veri ---------------------------------------------------------------

def referans_oku(yol: Path) -> ReferansVeri | None:
    """Eğitim CSV'sinden Passat fiyat medyanlarını ve en yüksek km'yi çıkarır."""
    try:
        fiyatlar: dict[tuple[int, int], list[float]] = {g: [] for g in YIL_GRUPLARI}
        km_en_cok = 0
        with open(yol, encoding="utf-8-sig", newline="") as f:
            for satir in csv.DictReader(f):
                if (satir["brand"].strip().lower(), satir["model"].strip().lower()) != (MARKA, MODEL):
                    continue
                yil, km, fiyat = int(satir["year"]), int(satir["km"]), float(satir["price"])
                km_en_cok = max(km_en_cok, km)
                for (alt, ust), liste in fiyatlar.items():
                    if alt <= yil <= ust:
                        liste.append(fiyat)
        medyanlar = {g: statistics.median(l) for g, l in fiyatlar.items() if l}
        return ReferansVeri(medyanlar, km_en_cok) if medyanlar else None
    except (OSError, KeyError, ValueError):
        return None


# --- CSV okuma -------------------------------------------------------------------

def csv_oku(yol: Path) -> tuple[list[tuple[int, dict[str, str]]], list[Bulgu]]:
    """Dosyayı satır satır okur. (kayıtlar, yapısal bulgular) döndürür.

    Sütun yapısı bozuksa kayıt listesi boş döner. Tüm değerler metin olarak
    kalır; böylece '10.000' ya da boş hücre gibi sorunlar pandas'ın tür
    dönüşümü tarafından gizlenmez.
    """
    try:
        with open(yol, encoding="utf-8-sig", newline="") as f:
            okuyucu = csv.reader(f)
            try:
                baslik = [b.strip() for b in next(okuyucu)]
            except StopIteration:
                return [], [Bulgu(None, "", HATA, "dosya", "dosya boş")]

            eksik = [s for s in SUTUNLAR if s not in baslik]
            fazla = [s for s in baslik if s not in SUTUNLAR]
            tekrar = sorted({s for s in baslik if baslik.count(s) > 1})
            bulgular: list[Bulgu] = []
            if tekrar:
                bulgular.append(Bulgu(1, "", HATA, "başlık", f"yinelenen sütun: {', '.join(tekrar)}"))
            if eksik:
                ipucu = ""
                if len(baslik) == 1 and ";" in baslik[0]:
                    ipucu = " (Ayraç ';' görünüyor; Excel Türkçe ayarlarda böyle kaydeder. Virgülle kaydedin.)"
                bulgular.append(Bulgu(1, "", HATA, "başlık", f"eksik sütun: {', '.join(eksik)}{ipucu}"))
            if fazla:
                bulgular.append(Bulgu(1, "", UYARI, "başlık", f"tanımsız sütun: {', '.join(fazla)}"))
            if eksik or tekrar:
                return [], bulgular

            kayitlar = []
            onceki_satir = okuyucu.line_num
            for alanlar in okuyucu:
                satir_no = onceki_satir + 1
                onceki_satir = okuyucu.line_num
                if not alanlar:
                    continue  # boş satır
                if len(alanlar) != len(baslik):
                    bulgular.append(Bulgu(
                        satir_no, alanlar[0].strip() if alanlar else "", HATA, "satır",
                        f"{len(alanlar)} hücre var, başlıkta {len(baslik)} sütun var "
                        "(tırnaksız virgül ya da eksik hücre olabilir)",
                    ))
                    continue
                kayitlar.append((satir_no, dict(zip(baslik, alanlar))))
            return kayitlar, bulgular
    except UnicodeDecodeError:
        return [], [Bulgu(None, "", HATA, "dosya",
                          "UTF-8 olarak okunamadı; dosyayı 'CSV UTF-8' olarak kaydedin")]
    except OSError as hata:
        return [], [Bulgu(None, "", HATA, "dosya", f"açılamadı: {hata}")]


# --- Satır denetimi --------------------------------------------------------------

def satir_bulgulari(
    satir_no: int,
    k: dict[str, str],
    *,
    bugun: date,
    referans: ReferansVeri | None = None,
) -> list[Bulgu]:
    """Tek bir kaydı denetler. k: sütun adı -> ham metin."""
    ilan_id = k["ilan_id"].strip()
    bulgular: list[Bulgu] = []

    def ekle(seviye: str, alan: str, mesaj: str) -> None:
        bulgular.append(Bulgu(satir_no, ilan_id, seviye, alan, mesaj))

    # ilan_id
    if not ilan_id:
        ekle(HATA, "ilan_id", "boş")
    elif not ID_DESENI.fullmatch(ilan_id):
        ekle(HATA, "ilan_id",
             f"'{ilan_id}' geçersiz karakter içeriyor (Excel uzun sayıları '1,2E+12' gibi bozabilir)")
    elif k["ilan_id"] != ilan_id:
        ekle(UYARI, "ilan_id", "başında/sonunda boşluk var")

    # gozlem_tarihi
    gozlem = _tarih(k["gozlem_tarihi"])
    if gozlem is None:
        ekle(HATA, "gozlem_tarihi", f"'{k['gozlem_tarihi']}' geçerli bir YYYY-AA-GG tarihi değil")
    elif gozlem > bugun:
        ekle(HATA, "gozlem_tarihi", f"{gozlem} gelecekte; bugün {bugun}")

    # marka / model: uygulama ve fiyat modeli yalnızca Volkswagen Passat içindir
    for alan, beklenen in (("marka", MARKA), ("model", MODEL)):
        if k[alan].strip().casefold() != beklenen:
            ekle(HATA, alan, f"'{k[alan]}'; uygulama yalnızca Volkswagen Passat ilanları içindir")

    # model_yili
    yil, hata = _tam_sayi(k["model_yili"])
    if hata:
        ekle(HATA, "model_yili", hata)
    elif not YIL_ARALIGI[0] <= yil <= YIL_ARALIGI[1]:
        ekle(HATA, "model_yili",
             f"{yil}; formun kabul ettiği aralık {YIL_ARALIGI[0]}-{YIL_ARALIGI[1]} "
             "(app.py, 'Model yılı' alanı)")

    # km
    km, hata = _tam_sayi(k["km"])
    if hata:
        ekle(HATA, "km", hata)
    elif km < 0:
        ekle(HATA, "km", f"{km} negatif olamaz")
    elif km > KM_MUTLAK_UST:
        ekle(HATA, "km", f"{_tl(km)} km gerçekçi değil")
    else:
        if referans and km > referans.km_en_cok:
            # Kayıt hatalı değil; yalnızca model bu aralığı eğitimde görmedi.
            ekle(BILGI, "km",
                 f"{_tl(km)} km, eğitim verisindeki en yüksek değerin ({_tl(referans.km_en_cok)}) "
                 "üstünde; model bu aralığı görmedi, tahmin güvenilir olmayabilir")
        if yil is not None and YIL_ARALIGI[0] <= yil <= YIL_ARALIGI[1]:
            yas = max((gozlem.year if gozlem else bugun.year) - yil, 1)
            if km / yas > YILLIK_KM_UST:
                ekle(UYARI, "km", f"yılda ortalama {_tl(km / yas)} km; fazla yüksek, hane hatası olabilir")
            if km < DUSUK_KM_ESIGI and yas >= 3:
                ekle(UYARI, "km", f"{yas} yaşındaki araç için {_tl(km)} km çok düşük; sıfır eksik olabilir")

    # yakit / vites / aciklama
    for alan, bilinenler in (("yakit", YAKITLAR), ("vites", VITESLER)):
        deger = k[alan].strip()
        if not deger:
            ekle(UYARI, alan, "boş")
        elif deger not in bilinenler:
            ekle(UYARI, alan, f"'{deger}' bilinen değerlerden biri değil ({', '.join(bilinenler)})")
    aciklama = k["aciklama"].strip()
    if not aciklama:
        ekle(UYARI, "aciklama", "boş; açıklamalı model bu kayıttan yararlanamaz")

    # fiyat / para_birimi
    fiyat, hata = _sayi(k["fiyat"])
    if hata:
        ekle(HATA, "fiyat", hata)
        fiyat = None
    elif fiyat <= 0:
        ekle(HATA, "fiyat", f"{_tl(fiyat)} sıfır ya da negatif olamaz")
        fiyat = None
    elif not FIYAT_MUTLAK_ALT <= fiyat <= FIYAT_MUTLAK_UST:
        ekle(HATA, "fiyat", f"{_tl(fiyat)} TL gerçekçi değil; sıfır eksik/fazla ya da birim hatası olabilir")
        fiyat = None  # güvenilmez fiyat, başka alanların kontrolünde kullanılmasın
    elif referans and yil is not None and (medyan := referans.medyan(yil)) is not None:
        if fiyat < FIYAT_CARPAN_ALT * medyan or fiyat > FIYAT_CARPAN_UST * medyan:
            ekle(UYARI, "fiyat",
                 f"{_tl(fiyat)} TL, {yil} model grubunun eğitim verisi medyanından ({_tl(medyan)} TL) "
                 f"çok uzak (x{fiyat / medyan:.2f})")
    if k["para_birimi"].strip() != "TL":
        ekle(HATA, "para_birimi", f"'{k['para_birimi']}'; fiyatlar TL olmalı, uygulama TL varsayıyor")

    # kaynak_url
    url = k["kaynak_url"].strip()
    if not url:
        ekle(UYARI, "kaynak_url", "boş")
    elif not re.match(r"https?://", url):
        ekle(HATA, "kaynak_url", "http:// veya https:// ile başlamıyor")
    elif ilan_id and ilan_id not in url:
        ekle(UYARI, "kaynak_url", "adreste ilan_id geçmiyor; yanlış ilanın bağlantısı olabilir")

    # kaporta parçaları
    for parca in PARCALAR:
        sorun = _secenek_bulgusu(k[parca], PARCA_DURUMLARI)
        if sorun:
            ekle(sorun[0], parca, sorun[1])

    # tramer
    tramer = None
    tramer_metni = k["tramer_tutari_tl"].strip()
    if tramer_metni:
        tramer, hata = _sayi(tramer_metni)
        if hata:
            ekle(HATA, "tramer_tutari_tl", hata)
        elif tramer < 0:
            ekle(HATA, "tramer_tutari_tl", f"{_tl(tramer)} negatif olamaz")
        elif tramer != int(tramer):
            ekle(UYARI, "tramer_tutari_tl",
                 f"'{tramer_metni}' ondalıklı; uygulama ondalığı atar. Binlik ayracı karışmış olabilir")
        elif fiyat and tramer >= fiyat:
            ekle(UYARI, "tramer_tutari_tl",
                 f"{_tl(tramer)} TL ilan fiyatına ({_tl(fiyat)} TL) eşit ya da büyük; "
                 "fiyat tramer alanına geçmiş olabilir")
    kaynak_dolu = bool(k["tramer_bilgi_kaynagi"].strip())
    if tramer is not None and not kaynak_dolu:
        ekle(UYARI, "tramer_bilgi_kaynagi", "tramer tutarı var ama bilgi kaynağı boş")
    elif tramer is None and kaynak_dolu and not hata:
        ekle(UYARI, "tramer_bilgi_kaynagi", "bilgi kaynağı yazılmış ama tramer tutarı boş")

    # agir_hasar_kaydi
    sorun = _secenek_bulgusu(k["agir_hasar_kaydi"], HASAR_DEGERLERI)
    if sorun:
        ekle(sorun[0], "agir_hasar_kaydi", sorun[1])
    agir = k["agir_hasar_kaydi"].strip().lower()
    if agir == "var" and tramer == 0:
        ekle(UYARI, "agir_hasar_kaydi", "ağır hasar 'var' ama tramer tutarı 0")

    # muayene_bitis_tarihi (boş olabilir)
    muayene = k["muayene_bitis_tarihi"].strip()
    if muayene and _tarih(muayene) is None:
        ekle(HATA, "muayene_bitis_tarihi", f"'{muayene}' geçerli bir YYYY-AA-GG tarihi değil")

    # açıklama - şema tutarsızlıkları (yalnızca açık ifadeler; her biri UYARI)
    if aciklama:
        metin = _kucuk_harf(aciklama)
        tutarlar = set()
        for m in TUTAR_DESENI.finditer(metin):
            deger = int(m.group(1).replace(".", ""))
            once = TUTAR_ONCESI.search(metin[max(0, m.start() - 30): m.start()])
            if m.group(2) or m.group(3):
                # 'TL', 'lira' ya da 'bin' var: tutarın hasar/tramer yanında olması yeter.
                if m.group(2) and deger < 1000:
                    deger *= 1000
                bitisik = once or TUTAR_SONRASI.match(metin, m.end())
                gecerli = deger >= 100
            else:
                # Para birimi yok ("Tramer tutarı: 6670"): yalnızca kelimeden hemen sonra gelen,
                # en az 4 haneli ve model yılına benzemeyen sayıları tutar say (1.5 TSI, 2021 elenir).
                bitisik = once
                gecerli = deger >= 1000 and not 1980 <= deger <= 2030
            if gecerli and deger != fiyat and bitisik:
                tutarlar.add(deger)
        if tutarlar and tramer is None and not hata:
            ekle(UYARI, "tramer_tutari_tl",
                 f"açıklamada tramer/hasar yanında {', '.join(_tl(t) for t in sorted(tutarlar))} TL geçiyor "
                 "ama tramer_tutari_tl boş")
        elif tutarlar and tramer is not None and tramer not in tutarlar:
            ekle(UYARI, "tramer_tutari_tl",
                 f"{_tl(tramer)} TL yazılmış; açıklamada {', '.join(_tl(t) for t in sorted(tutarlar))} TL geçiyor")
        if KAYIT_YOK.search(metin) and tramer:
            ekle(UYARI, "tramer_tutari_tl",
                 f"açıklama tramer/hasar kaydı olmadığını söylüyor ama tutar {_tl(tramer)} TL")
        if AGIR_YOK.search(metin) and agir == "var":
            ekle(UYARI, "agir_hasar_kaydi", "açıklama ağır hasar olmadığını söylüyor ama kayıt 'var'")
        if AGIR_VAR.search(metin) and agir == "yok":
            ekle(UYARI, "agir_hasar_kaydi", "açıklama ağır hasar olduğunu söylüyor ama kayıt 'yok'")

    return bulgular


# --- Kayıtlar arası denetim ------------------------------------------------------

def tekrar_bulgulari(
    kayitlar: list[tuple[int, dict[str, str]]],
    mevcut: list[tuple[int, dict[str, str]]] | None = None,
) -> list[Bulgu]:
    """Aynı ilan_id + gozlem_tarihi tekrarı (HATA) ve aynı ilanın birden çok gözlemi (UYARI)."""
    bulgular: list[Bulgu] = []
    anahtarlar: dict[tuple[str, str], str] = {}   # (id, tarih) -> "satır N" ya da "mevcut dosyada satır N"
    ilk_gozlem: dict[str, str] = {}               # id -> ilk gördüğümüz yer

    for satir_no, k in mevcut or []:
        kimlik, tarih = k["ilan_id"].strip(), k["gozlem_tarihi"].strip()
        anahtarlar.setdefault((kimlik, tarih), f"mevcut dosyada satır {satir_no}")
        ilk_gozlem.setdefault(kimlik, f"mevcut dosyada satır {satir_no}")

    for satir_no, k in kayitlar:
        kimlik, tarih = k["ilan_id"].strip(), k["gozlem_tarihi"].strip()
        if not kimlik:
            continue
        if (kimlik, tarih) in anahtarlar:
            bulgular.append(Bulgu(
                satir_no, kimlik, HATA, "ilan_id",
                f"aynı ilan_id ve gozlem_tarihi ({tarih}) {anahtarlar[(kimlik, tarih)]} ile tekrar",
            ))
        elif kimlik in ilk_gozlem:
            bulgular.append(Bulgu(
                satir_no, kimlik, UYARI, "ilan_id",
                f"bu ilan {ilk_gozlem[kimlik]} içinde de var (farklı tarih). "
                "'İlanı getir' yalnızca ilk eşleşen satırı kullanır",
            ))
        anahtarlar.setdefault((kimlik, tarih), f"satır {satir_no}")
        ilk_gozlem.setdefault(kimlik, f"satır {satir_no}")
    return bulgular


# --- Giriş noktası ---------------------------------------------------------------

def dogrula(
    yol: Path | str,
    *,
    mevcut_yol: Path | str | None = None,
    referans_yol: Path | str | None = VARSAYILAN_REFERANS,
    bugun: date | None = None,
) -> list[Bulgu]:
    """CSV dosyasını denetler ve bulguları satır sırasına göre döndürür."""
    bugun = bugun or date.today()
    kayitlar, bulgular = csv_oku(Path(yol))
    if not kayitlar:
        return bulgular

    referans = referans_oku(Path(referans_yol)) if referans_yol else None
    if referans is None and referans_yol:
        bulgular.append(Bulgu(None, "", UYARI, "referans",
                              f"{referans_yol} okunamadı; fiyat ve km aralık kontrolleri atlandı"))

    mevcut = None
    if mevcut_yol:
        mevcut, mevcut_bulgulari = csv_oku(Path(mevcut_yol))
        if any(b.seviye == HATA for b in mevcut_bulgulari):
            bulgular.append(Bulgu(None, "", HATA, "mevcut",
                                  f"{mevcut_yol} okunamadığı için çakışma denetimi yapılamadı"))
            mevcut = None

    for satir_no, k in kayitlar:
        bulgular.extend(satir_bulgulari(satir_no, k, bugun=bugun, referans=referans))
    bulgular.extend(tekrar_bulgulari(kayitlar, mevcut))
    return sorted(bulgular, key=lambda b: (b.satir or 0, b.seviye != HATA))


def main(argv: list[str] | None = None) -> int:
    ayrac = argparse.ArgumentParser(description="İlan CSV dosyasındaki hatalı kayıtları bulur.")
    ayrac.add_argument("csv_yolu", nargs="?", default=str(VARSAYILAN_CSV),
                       help="denetlenecek CSV (varsayılan: data/ornek_ilanlar.csv)")
    ayrac.add_argument("--mevcut", help="çakışma denetimi için mevcut CSV (örn. data/ornek_ilanlar.csv)")
    ayrac.add_argument("--referans", default=str(VARSAYILAN_REFERANS),
                       help="fiyat/km aralıkları için eğitim verisi CSV'si")
    args = ayrac.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # Windows konsollarında kodlama hatası olmasın

    bulgular = dogrula(args.csv_yolu, mevcut_yol=args.mevcut, referans_yol=args.referans)
    kayitlar, _ = csv_oku(Path(args.csv_yolu))
    hatalar = sum(b.seviye == HATA for b in bulgular)
    uyarilar = sum(b.seviye == UYARI for b in bulgular)
    bilgiler = sum(b.seviye == BILGI for b in bulgular)
    for b in bulgular:
        print(b)
    print(f"\n{args.csv_yolu}: {len(kayitlar)} kayıt okundu: "
          f"{hatalar} hata, {uyarilar} uyarı, {bilgiler} bilgi")
    return 1 if hatalar else 0


if __name__ == "__main__":
    sys.exit(main())
