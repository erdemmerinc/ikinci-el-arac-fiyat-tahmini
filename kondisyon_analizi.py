"""Yalnız beyanları özetler. Fiyat veya kondisyon puanı üretmez."""
import re
import unicodedata
from collections import Counter
from decimal import Decimal


PARCA_SATIRLARI = [
    [("sol_on_camurluk", "Sol ön çamurluk"), ("kaput", "Kaput"),
     ("sag_on_camurluk", "Sağ ön çamurluk")],
    [("sol_on_kapi", "Sol ön kapı"), ("tavan", "Tavan"),
     ("sag_on_kapi", "Sağ ön kapı")],
    [("sol_arka_kapi", "Sol arka kapı"), None,
     ("sag_arka_kapi", "Sağ arka kapı")],
    [("sol_arka_camurluk", "Sol arka çamurluk"), ("bagaj_kapagi", "Bagaj kapağı"),
     ("sag_arka_camurluk", "Sağ arka çamurluk")],
]

PARCA_DURUMLARI = {
    "bilinmiyor": ("Bilinmiyor", "#e5e7eb"),
    "orijinal": ("Orijinal", "#bbf7d0"),
    "lokal_boyali": ("Lokal boyalı", "#fef08a"),
    "boyali": ("Boyalı", "#fed7aa"),
    "degismis": ("Değişen", "#fecaca"),
}

PARCALAR = dict(parca for satir in PARCA_SATIRLARI for parca in satir if parca)
BOYA = {"boyali", "lokal_boyali"}
ISLEM = BOYA | {"degismis"}


def tramer_tutari(girdi):
    """Boş alanı None olarak koru. Türkçe binlik ve kuruş yazımını kabul et."""
    metin = "" if girdi is None else str(girdi).strip()
    if not metin:
        return None
    if re.fullmatch(r"(?:[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+)(?:,[0-9]{1,2})?", metin):
        metin = metin.replace(".", "").replace(",", ".")
    elif not re.fullmatch(r"[0-9]+\.[0-9]{1,2}", metin):
        raise ValueError("Geçerli bir TL tutarı girin. Örneğin 6670 veya 6.670,50.")
    return Decimal(metin)


# Yalnız araç geneline ilişkin açık cümleler. Örneğin "kaput boyasız",
# "ağır hasar kaydı yok" ve "boyasız olabilir" genel beyan sayılmaz.
BEYAN = {
    "boya": r"boyasız(?:dır)?|boya(?:lı parça)? yok(?:tur)?",
    "degisim": r"değişensiz(?:dir)?|değişen(?:i| parça)? yok(?:tur)?",
    "orijinal": r"(?:tamamen|tümüyle|%100) orijinal(?:dir)?",
    "kayit": r"(?:hasar kaydı|tramer(?: kaydı)?) (?:yok(?:tur)?|bulunmuyor|bulunmamaktadır)",
}


def acik_beyanlar(aciklama):
    metin = unicodedata.normalize("NFC", aciklama or "").translate(str.maketrans("İI", "iı")).lower()
    bulunan = set()
    for cumle in re.split(r"[.!;\n]+", metin):
        cumle = " ".join(cumle.split())
        if "?" in cumle or re.search(
            r"\b(?:ama|ancak|hariç|dışında|sanırım|galiba|belki|bildiğim|değil\w*|olabilir|emin|bilmiyorum)\b", cumle
        ):
            continue
        if cumle.startswith("satıcı değişen parça olmadığını,") and cumle.endswith("belirtiyor"):
            bulunan.add("degisim")
        for ifade in re.split(r"\s*,\s*|\s+ve\s+", cumle):
            ifade = re.sub(r"^(?:aracım|araç|araçta|aracın|aracımız|aracımızda|aracımda|kaporta) ", "", ifade)
            if ifade in ("boyasız değişensiz", "değişensiz boyasız"):
                bulunan.update(("boya", "degisim"))
            for tur, kalip in BEYAN.items():
                if re.fullmatch(kalip, ifade):
                    bulunan.add(tur)
    return bulunan


def uyumsuzluklar(aciklama, durumlar, tutar):
    beyan = acik_beyanlar(aciklama)
    uyarilar = []
    if "boya" in beyan and durumlar & BOYA:
        uyarilar.append("Boyasız beyanına rağmen boyalı veya lokal boyalı parça seçildi.")
    if "degisim" in beyan and "degismis" in durumlar:
        uyarilar.append("Değişensiz beyanına rağmen değişen parça seçildi.")
    if "orijinal" in beyan and durumlar & ISLEM:
        uyarilar.append("Tamamen orijinal beyanına rağmen işlem görmüş parça seçildi.")
    if "kayit" in beyan and tutar is not None and tutar > 0:
        uyarilar.append("Hasar kaydı olmadığı belirtilmiş ancak tramer tutarı pozitif.")
    return uyarilar


def degerlendir(secimler, aciklama="", tramer="", fiyat=None):
    durum = {k: secimler.get(k) if secimler.get(k) in PARCA_DURUMLARI else "bilinmiyor"
             for k in PARCALAR}
    sayi = Counter(durum.values())
    islemler = [(PARCALAR[k], PARCA_DURUMLARI[v][0]) for k, v in durum.items() if v in ISLEM]
    notlar = []
    if sayi["orijinal"] == len(PARCALAR):
        notlar.append("11 parçanın tamamı orijinal olarak beyan edildi.")
    if sayi["bilinmiyor"]:
        notlar.append(f"{sayi['bilinmiyor']} parçanın durumu bilinmiyor. Bu parçalar orijinal sayılmadı.")
    if islemler and not sayi["degismis"]:
        notlar.append("Bildirilen işlemler yalnızca boya veya lokal boya. Değişim bildirilmedi.")
    if len(islemler) > 1:
        notlar.append(f"{len(islemler)} parçada işlem bildirildi. İşlemler farklı tarihlerde yapılmış olabilir.")
    if sayi["degismis"]:
        notlar.append("Değişen parçalar için işlem nedenini ve servis belgelerini kontrol edin.")
    for alan, baslik, kontrol in (
        ("kaput", "Kaput", "menteşeler ve ön bağlantılar"),
        ("tavan", "Tavan", "tavan birleşimleri ve direkler"),
        ("bagaj_kapagi", "Bagaj kapağı", "kilit ve arka bağlantılar"),
        ("_kapi", "Kapılar", "kapı hizası ve menteşeler"),
        ("_camurluk", "Çamurluklar", "panel aralıkları ve bağlantı noktaları"),
    ):
        grup = [v for k, v in durum.items() if k.endswith(alan) and v in ISLEM]
        if grup:
            if alan in ("kaput", "tavan") and "degismis" in grup:
                notlar.append(f"{baslik} değişimi bildirildi. Ekspertizde {kontrol} özellikle incelensin.")
            else:
                notlar.append(f"{baslik} için {kontrol} ekspertizde kontrol edilebilir.")

    hata = None
    try:
        tutar = tramer_tutari(tramer)
    except ValueError as exc:
        tutar, hata = None, str(exc)
    oran = 100 * tutar / Decimal(str(fiyat)) if tutar is not None and fiyat and fiyat > 0 else None
    return {
        "sayilar": sayi, "islemler": islemler, "notlar": notlar,
        "tutar": tutar, "oran": oran, "hata": hata,
        "uyarilar": uyumsuzluklar(aciklama, set(durum.values()), tutar),
    }
