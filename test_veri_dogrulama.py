"""veri_dogrulama.py testleri. Çalıştırmak için: python -m pytest test_veri_dogrulama.py"""

import csv
from datetime import date

import pytest

import veri_dogrulama as vd

BUGUN = date(2026, 12, 18)

# data/ornek_ilanlar.csv içindeki 1236325566 numaralı kayda dayanan geçerli örnek.
GECERLI = {
    "ilan_id": "1236325566",
    "gozlem_tarihi": "2026-12-16",
    "marka": "Volkswagen",
    "model": "Passat",
    "model_yili": "2021",
    "km": "107000",
    "yakit": "Benzin",
    "vites": "Otomatik",
    "aciklama": (
        "1.5 TSI Elegance. Satıcı değişen parça olmadığını, sağ arka kapı ve sağ arka "
        "çamurluğun sürtme çizikleri nedeniyle boyandığını belirtiyor. Tramer tutarı 6670 TL. "
        "Yedek anahtar mevcut, cam tavan yok."
    ),
    "fiyat": "2325000",
    "para_birimi": "TL",
    "kaynak_url": "https://www.sahibinden.com/ilan/vasita-otomobil-volkswagen-2021-1236325566/detay",
    **{parca: "bilinmiyor" for parca in vd.PARCALAR},
    "sag_arka_kapi": "boyali",
    "sag_arka_camurluk": "boyali",
    "tramer_tutari_tl": "6670",
    "agir_hasar_kaydi": "bilinmiyor",
    "muayene_bitis_tarihi": "",
    "muayene_beyani": "",
    "bakim_beyani": "",
    "mekanik_sorun_beyani": "",
    "tramer_bilgi_kaynagi": "ilan_aciklamasi_manuel",
}

REFERANS = vd.ReferansVeri(
    grup_medyanlari={(1988, 2009): 607_000, (2010, 2014): 1_050_000,
                     (2015, 2019): 1_400_000, (2020, 2025): 1_819_000},
    km_en_cok=300_000,
)


def bul(referans=None, **degisiklik):
    kayit = {**GECERLI, **degisiklik}
    return vd.satir_bulgulari(2, kayit, bugun=BUGUN, referans=referans)


def ozet(bulgular):
    return {(b.alan, b.seviye) for b in bulgular}


def test_gecerli_kayit_bulgu_uretmez():
    assert bul(referans=REFERANS) == []


def test_depodaki_ornek_dosyada_hata_ve_uyari_yok():
    # Mevcut örnek kayıtlar temiz; yalnızca yüksek km için BİLGİ çıkabilir.
    bulgular = vd.dogrula(vd.VARSAYILAN_CSV, bugun=BUGUN)
    assert {b.seviye for b in bulgular} <= {vd.BILGI}


@pytest.mark.parametrize("degisiklik, beklenen", [
    ({"ilan_id": ""}, ("ilan_id", vd.HATA)),
    ({"ilan_id": "1,23457E+12"}, ("ilan_id", vd.HATA)),
    ({"ilan_id": "1236325566.0"}, ("ilan_id", vd.HATA)),
    ({"ilan_id": " 1236325566"}, ("ilan_id", vd.UYARI)),
    ({"gozlem_tarihi": "2026-13-01"}, ("gozlem_tarihi", vd.HATA)),
    ({"gozlem_tarihi": "16.12.2026"}, ("gozlem_tarihi", vd.HATA)),
    ({"gozlem_tarihi": "2026-12-19"}, ("gozlem_tarihi", vd.HATA)),
    ({"marka": "Audi"}, ("marka", vd.HATA)),
    ({"model": "Golf"}, ("model", vd.HATA)),
    ({"model_yili": "2026"}, ("model_yili", vd.HATA)),
    ({"model_yili": "1950"}, ("model_yili", vd.HATA)),
    ({"model_yili": "2.021"}, ("model_yili", vd.HATA)),
    ({"model_yili": "yirmi"}, ("model_yili", vd.HATA)),
    ({"km": "107.000"}, ("km", vd.HATA)),
    ({"km": ""}, ("km", vd.HATA)),
    ({"km": "-5"}, ("km", vd.HATA)),
    ({"km": "1500000"}, ("km", vd.HATA)),
    ({"km": "100"}, ("km", vd.UYARI)),              # 5 yaşında araç, 100 km
    ({"km": "900000"}, ("km", vd.UYARI)),           # yılda 180.000 km
    ({"fiyat": ""}, ("fiyat", vd.HATA)),
    ({"fiyat": "0"}, ("fiyat", vd.HATA)),
    ({"fiyat": "2325"}, ("fiyat", vd.HATA)),        # üç sıfır eksik
    ({"fiyat": "23250000"}, ("fiyat", vd.HATA)),    # fazladan sıfır
    ({"fiyat": "2.325.000"}, ("fiyat", vd.HATA)),
    ({"para_birimi": "USD"}, ("para_birimi", vd.HATA)),
    ({"kaynak_url": ""}, ("kaynak_url", vd.UYARI)),
    ({"kaynak_url": "www.sahibinden.com/ilan/1236325566"}, ("kaynak_url", vd.HATA)),
    ({"kaynak_url": "https://www.sahibinden.com/ilan/999/detay"}, ("kaynak_url", vd.UYARI)),
    ({"kaput": "boyalı"}, ("kaput", vd.HATA)),      # Türkçe karakter: app sessizce 'bilinmiyor' yapar
    ({"kaput": "Boyali "}, ("kaput", vd.UYARI)),    # app düzeltir ama veri temiz değil
    ({"kaput": ""}, ("kaput", vd.HATA)),
    ({"tavan": "hasarli"}, ("tavan", vd.HATA)),
    ({"tramer_tutari_tl": "-1"}, ("tramer_tutari_tl", vd.HATA)),
    ({"tramer_tutari_tl": "6.670"}, ("tramer_tutari_tl", vd.HATA)),
    ({"tramer_tutari_tl": "6.67"}, ("tramer_tutari_tl", vd.UYARI)),
    ({"tramer_tutari_tl": "2325000"}, ("tramer_tutari_tl", vd.UYARI)),   # fiyat kopyalanmış
    ({"tramer_tutari_tl": "abc"}, ("tramer_tutari_tl", vd.HATA)),
    ({"tramer_bilgi_kaynagi": ""}, ("tramer_bilgi_kaynagi", vd.UYARI)),
    ({"agir_hasar_kaydi": "evet"}, ("agir_hasar_kaydi", vd.HATA)),
    ({"agir_hasar_kaydi": ""}, ("agir_hasar_kaydi", vd.HATA)),
    ({"agir_hasar_kaydi": "var", "tramer_tutari_tl": "0",
      "aciklama": "Hasar yok."}, ("agir_hasar_kaydi", vd.UYARI)),
    ({"muayene_bitis_tarihi": "31.12.2027"}, ("muayene_bitis_tarihi", vd.HATA)),
    ({"yakit": "Dizl"}, ("yakit", vd.UYARI)),
    ({"vites": ""}, ("vites", vd.UYARI)),
    ({"aciklama": ""}, ("aciklama", vd.UYARI)),
])
def test_tek_alan_hatalari(degisiklik, beklenen):
    assert beklenen in ozet(bul(**degisiklik))


def test_tek_alan_hatasi_baska_alanlari_kirletmez():
    # Sadece km bozuk; başka alan için bulgu çıkmamalı.
    assert ozet(bul(km="107.000")) == {("km", vd.HATA)}


def test_bozuk_alan_zincirleme_uyari_uretmez():
    # Fiyat ya da yıl hatalıysa, onlara bağlı diğer kontroller gürültü çıkarmamalı.
    assert ozet(bul(fiyat="2325")) == {("fiyat", vd.HATA)}
    assert ozet(bul(model_yili="2026")) == {("model_yili", vd.HATA)}


def test_model_yili_1988_ve_2025_sinirda_gecerli():
    assert bul(model_yili="1988", km="300000", fiyat="600000") == []
    assert ("model_yili", vd.HATA) not in ozet(bul(model_yili="2025"))


def test_referansla_fiyat_ve_km_araligi():
    assert ("fiyat", vd.UYARI) in ozet(bul(referans=REFERANS, fiyat="5000000"))   # > 2,5 x medyan
    assert ("fiyat", vd.UYARI) in ozet(bul(referans=REFERANS, fiyat="600000"))    # < 0,4 x medyan
    # Eğitim aralığı dışındaki km hata değil, yalnızca bilgi.
    assert ozet(bul(referans=REFERANS, km="350000", model_yili="2010", fiyat="1000000")) == {("km", vd.BILGI)}
    # Referans yoksa bu kontroller atlanır.
    assert ("fiyat", vd.UYARI) not in ozet(bul(referans=None, fiyat="5000000"))


class TestAciklamaSemaTutarsizligi:
    def test_tutar_uyusmuyorsa_uyari(self):
        assert ("tramer_tutari_tl", vd.UYARI) in ozet(
            bul(aciklama="Tramer tutarı 9.999 TL.", tramer_tutari_tl="6670"))

    def test_tutar_aciklamada_var_alan_bos(self):
        sonuc = bul(aciklama="15 bin TL hasar kaydı var.", tramer_tutari_tl="",
                    tramer_bilgi_kaynagi="")
        assert ("tramer_tutari_tl", vd.UYARI) in ozet(sonuc)

    def test_bin_ifadesi_dogru_cevrilir(self):
        assert bul(aciklama="15 bin TL hasar kaydı var.", tramer_tutari_tl="15000") == []

    def test_satis_fiyati_hasar_tutari_sayilmaz(self):
        sonuc = bul(aciklama="Hasarsız, boyasız. Hasar yok. Fiyat 950.000 TL.",
                    tramer_tutari_tl="", tramer_bilgi_kaynagi="")
        assert sonuc == []

    def test_motor_hacmi_tutar_sayilmaz(self):
        assert bul(aciklama="2.0 TDI, hasar kaydı yok.", tramer_tutari_tl="0") == []

    def test_para_birimsiz_tutar_kelimeden_hemen_sonra_okunur(self):
        sonuc = bul(aciklama="Tramer tutarı: 6670", tramer_tutari_tl="", tramer_bilgi_kaynagi="")
        assert ("tramer_tutari_tl", vd.UYARI) in ozet(sonuc)
        assert bul(aciklama="Tramer tutarı: 6670") == []

    @pytest.mark.parametrize("aciklama", [
        "2021 model, hasar kaydı yok.",      # yıl tutar sayılmaz (tramer boş ve kayıt yok beyanı)
        "1.5 TSI, tramer kaydı yok.",        # motor hacmi tutar sayılmaz
        "Tramer 2 adet parça, 150 bin km.",  # küçük sayı tutar sayılmaz
    ])
    def test_tutar_olmayan_sayilar_yanlis_uyari_uretmez(self, aciklama):
        assert bul(aciklama=aciklama, tramer_tutari_tl="", tramer_bilgi_kaynagi="") == []

    def test_kayit_yok_denmis_ama_tutar_var(self):
        sonuc = bul(aciklama="Hasar kaydı yoktur.", tramer_tutari_tl="6670")
        assert ("tramer_tutari_tl", vd.UYARI) in ozet(sonuc)

    def test_agir_hasar_yok_demek_tramer_yok_demek_degildir(self):
        # app.py ile aynı kural: "ağır hasar kaydı yok" genel kaydı olmadığı anlamına gelmez.
        assert bul(aciklama="Ağır hasar kaydı yoktur. Tramer tutarı 6670 TL.") == []

    def test_agir_hasar_celiskisi(self):
        assert ("agir_hasar_kaydi", vd.UYARI) in ozet(
            bul(aciklama="Ağır hasar kaydı yoktur.", agir_hasar_kaydi="var",
                tramer_tutari_tl="", tramer_bilgi_kaynagi=""))
        assert ("agir_hasar_kaydi", vd.UYARI) in ozet(
            bul(aciklama="Ağır hasar kaydı vardır.", agir_hasar_kaydi="yok",
                tramer_tutari_tl="", tramer_bilgi_kaynagi=""))


class TestYilAraligi:
    def test_depodaki_app_py_den_okunur(self):
        assert vd.uygulama_yil_araligi(vd.UYGULAMA_DOSYASI) == (1988, 2025)

    def test_app_py_degisince_sinir_degisir(self, tmp_path):
        app = tmp_path / "app.py"
        app.write_text('yil = st.number_input(\n    "Model yılı", min_value=1990, max_value=2026, key="x",\n)',
                       encoding="utf-8")
        assert vd.uygulama_yil_araligi(app) == (1990, 2026)

    def test_app_py_yoksa_ya_da_alan_bulunamazsa_varsayilan(self, tmp_path):
        assert vd.uygulama_yil_araligi(tmp_path / "yok.py") == (1988, 2025)
        bos = tmp_path / "app.py"
        bos.write_text("print('merhaba')", encoding="utf-8")
        assert vd.uygulama_yil_araligi(bos) == (1988, 2025)

    def test_denetim_okunan_siniri_kullanir(self, monkeypatch):
        monkeypatch.setattr(vd, "YIL_ARALIGI", (1990, 2026))
        assert ("model_yili", vd.HATA) not in ozet(bul(model_yili="2026"))
        assert ("model_yili", vd.HATA) in ozet(bul(model_yili="1989"))


def kayit_listesi(*kayitlar):
    return [(i + 2, {**GECERLI, **k}) for i, k in enumerate(kayitlar)]


class TestTekrarlar:
    def test_ayni_id_ve_tarih_hatadir(self):
        bulgular = vd.tekrar_bulgulari(kayit_listesi({}, {}))
        assert [(b.satir, b.seviye) for b in bulgular] == [(3, vd.HATA)]

    def test_ayni_id_farkli_tarih_uyaridir(self):
        bulgular = vd.tekrar_bulgulari(kayit_listesi({}, {"gozlem_tarihi": "2026-12-17"}))
        assert [(b.satir, b.seviye) for b in bulgular] == [(3, vd.UYARI)]

    def test_farkli_ilanlar_sorunsuz(self):
        assert vd.tekrar_bulgulari(kayit_listesi({}, {"ilan_id": "1"})) == []

    def test_mevcut_dosyayla_cakisma(self):
        mevcut = kayit_listesi({})
        bulgular = vd.tekrar_bulgulari([(2, dict(GECERLI))], mevcut)
        assert len(bulgular) == 1 and bulgular[0].seviye == vd.HATA
        assert "mevcut dosyada" in bulgular[0].mesaj


def yaz(yol, satirlar, *, baslik=vd.SUTUNLAR, **acma):
    with open(yol, "w", encoding=acma.pop("encoding", "utf-8"), newline="") as f:
        yazici = csv.writer(f, **acma)
        yazici.writerow(baslik)
        for s in satirlar:
            yazici.writerow([s[sutun] for sutun in baslik] if isinstance(s, dict) else s)


class TestDosyaDuzeyi:
    def test_gecerli_dosya(self, tmp_path):
        yol = tmp_path / "ilanlar.csv"
        yaz(yol, [GECERLI])
        assert vd.dogrula(yol, referans_yol=None, bugun=BUGUN) == []

    def test_bom_li_dosya_okunur(self, tmp_path):
        yol = tmp_path / "ilanlar.csv"
        yaz(yol, [GECERLI], encoding="utf-8-sig")
        assert vd.dogrula(yol, referans_yol=None, bugun=BUGUN) == []

    def test_noktalivirgul_ayraci_ipucu_verir(self, tmp_path):
        yol = tmp_path / "ilanlar.csv"
        yaz(yol, [GECERLI], delimiter=";")
        bulgular = vd.dogrula(yol, referans_yol=None, bugun=BUGUN)
        assert bulgular[0].seviye == vd.HATA and "';'" in bulgular[0].mesaj

    def test_utf8_olmayan_dosya(self, tmp_path):
        yol = tmp_path / "ilanlar.csv"
        yaz(yol, [GECERLI], encoding="cp1254")   # Türkçe Excel'in varsayılan kodlaması
        bulgular = vd.dogrula(yol, referans_yol=None, bugun=BUGUN)
        assert bulgular[0].seviye == vd.HATA and "UTF-8" in bulgular[0].mesaj

    def test_eksik_sutun(self, tmp_path):
        yol = tmp_path / "ilanlar.csv"
        baslik = [s for s in vd.SUTUNLAR if s != "fiyat"]
        yaz(yol, [GECERLI], baslik=baslik)
        bulgular = vd.dogrula(yol, referans_yol=None, bugun=BUGUN)
        assert len(bulgular) == 1 and "fiyat" in bulgular[0].mesaj

    def test_hucre_sayisi_uymayan_satir(self, tmp_path):
        yol = tmp_path / "ilanlar.csv"
        yaz(yol, [GECERLI, ["1", "2", "3"]])
        bulgular = vd.dogrula(yol, referans_yol=None, bugun=BUGUN)
        assert [(b.satir, b.seviye) for b in bulgular] == [(3, vd.HATA)]

    def test_cok_satirli_aciklamadan_sonra_satir_numarasi_dogru(self, tmp_path):
        yol = tmp_path / "ilanlar.csv"
        ilk = {**GECERLI, "aciklama": "1.5 TSI Elegance.\nİkinci satır.\nTramer tutarı 6670 TL."}
        ikinci = {**GECERLI, "ilan_id": "1236325567", "km": "107.000",
                  "kaynak_url": "https://x.com/1236325567"}
        yaz(yol, [ilk, ikinci])
        bulgular = vd.dogrula(yol, referans_yol=None, bugun=BUGUN)
        # Başlık 1. satır; ilk kayıt 2-4; ikinci kayıt 5. satırda başlar.
        assert [(b.satir, b.alan) for b in bulgular] == [(5, "km")]

    def test_referans_dosyasi_yoksa_uyari_verir_ama_calisir(self, tmp_path):
        yol = tmp_path / "ilanlar.csv"
        yaz(yol, [GECERLI])
        bulgular = vd.dogrula(yol, referans_yol=tmp_path / "yok.csv", bugun=BUGUN)
        assert [(b.alan, b.seviye) for b in bulgular] == [("referans", vd.UYARI)]

    def test_referans_okuma(self, tmp_path):
        yol = tmp_path / "referans.csv"
        yol.write_text(
            "brand,model,variant,year,km,color,price,city\n"
            "volkswagen,passat,x,2021,100000,White,1800000,Ankara\n"
            "volkswagen,passat,x,2022,120000,White,2000000,Ankara\n"
            "audi,a1,x,2021,999999,White,1,Ankara\n",
            encoding="utf-8",
        )
        referans = vd.referans_oku(yol)
        assert referans.km_en_cok == 120000          # Passat dışı satır sayılmaz
        assert referans.medyan(2021) == 1_900_000


class TestKomutSatiri:
    def test_temiz_dosya_cikis_kodu_0(self, tmp_path, capsys):
        yol = tmp_path / "ilanlar.csv"
        yaz(yol, [GECERLI])
        assert vd.main([str(yol), "--referans", str(tmp_path / "yok.csv")]) == 0
        assert "0 hata" in capsys.readouterr().out

    def test_hatali_dosya_cikis_kodu_1(self, tmp_path, capsys):
        yol = tmp_path / "ilanlar.csv"
        yaz(yol, [{**GECERLI, "km": "107.000"}])
        assert vd.main([str(yol), "--referans", str(tmp_path / "yok.csv")]) == 1
        assert "satır 2" in capsys.readouterr().out

    def test_mevcut_dosyayla_cakisan_yeni_kayit(self, tmp_path):
        mevcut, yeni = tmp_path / "mevcut.csv", tmp_path / "yeni.csv"
        yaz(mevcut, [GECERLI])
        yaz(yeni, [GECERLI])
        assert vd.main([str(yeni), "--mevcut", str(mevcut),
                        "--referans", str(tmp_path / "yok.csv")]) == 1
