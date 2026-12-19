"""Streamlit uygulamasının depodaki CSV ve fiyat modeliyle regresyon testleri."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


APP_DOSYASI = Path(__file__).resolve().with_name("app.py")
KAYITLI_ILAN_NO = "1236325566"
TEMIZLE_DUGMESI = "Yeni araç / Formu temizle"
TAHMIN_ET_DUGMESI = "Fiyat tahmin et"
TAHMIN_ETIKETI = "Tahmini ilan fiyatı"
SATICI_FIYATI_ETIKETI = "Satıcının istediği ilan fiyatı"


def hata_yok(app):
    assert not app.exception, app.exception
    assert not app.error, app.error


def dugmeye_bas(app, etiket):
    next(dugme for dugme in app.button if dugme.label == etiket).click().run()
    hata_yok(app)


def ilan_getir(app, ilan_no):
    app.text_input(key="ilan_no").set_value(ilan_no)
    dugmeye_bas(app, "İlanı getir")


def arac_bilgileri(app):
    return (
        app.number_input(key="form_yili").value,
        app.number_input(key="form_km").value,
        app.selectbox(key="form_paketi").value,
    )


def fiyat_kartlari(app):
    return {kart.label: kart.value for kart in app.tabs[0].metric}


def kaporta_durumlari(app):
    return {
        secim.key: secim.value
        for secim in app.selectbox
        if secim.key and secim.key.startswith("kaporta_")
    }


def form_bos(app, ilan_no=""):
    assert app.text_input(key="ilan_no").value == ilan_no
    assert arac_bilgileri(app) == (2017, 150_000, None)
    assert app.text_area(key="arac_aciklamasi").value == ""
    assert app.text_input(key="tramer_girdisi").value == ""
    assert fiyat_kartlari(app) == {}
    assert "getirilen_ilan_fiyati" not in app.session_state


@pytest.fixture
def app():
    uygulama = AppTest.from_file(str(APP_DOSYASI), default_timeout=30).run()
    hata_yok(uygulama)
    return uygulama


@pytest.fixture
def kayitli_arac(app):
    ilan_getir(app, KAYITLI_ILAN_NO)
    return app


def test_uygulama_hatasiz_acilir(app):
    assert [sekme.label for sekme in app.tabs] == ["Fiyat tahmini", "Model analizi"]
    form_bos(app)


def test_kayitli_ilan_getirilir(kayitli_arac):
    assert kayitli_arac.text_input(key="ilan_no").value == KAYITLI_ILAN_NO
    assert "İlan bilgileri forma aktarıldı." in [
        mesaj.value for mesaj in kayitli_arac.success
    ]
    assert "Tramer tutarı 6670 TL." in kayitli_arac.text_area(key="arac_aciklamasi").value
    assert kayitli_arac.text_input(key="tramer_girdisi").value == "6670"


def test_kayitli_ilanin_arac_bilgileri_dogru_dolar(kayitli_arac):
    assert arac_bilgileri(kayitli_arac) == (2021, 107_000, "1.5 TSI Elegance")


def test_kayitli_ilan_icin_gercek_modelle_tahmin_alinir(kayitli_arac):
    dugmeye_bas(kayitli_arac, TAHMIN_ET_DUGMESI)
    assert fiyat_kartlari(kayitli_arac)[TAHMIN_ETIKETI] == "1.758.848 TL"


def test_kayitli_ilanin_satici_fiyati_gosterilir(kayitli_arac):
    dugmeye_bas(kayitli_arac, TAHMIN_ET_DUGMESI)
    assert fiyat_kartlari(kayitli_arac)[SATICI_FIYATI_ETIKETI] == "2.325.000 TL"


def test_yeni_arac_dugmesi_formu_ve_sonuclari_temizler(kayitli_arac):
    dugmeye_bas(kayitli_arac, TAHMIN_ET_DUGMESI)
    assert TAHMIN_ETIKETI in fiyat_kartlari(kayitli_arac)

    dugmeye_bas(kayitli_arac, TEMIZLE_DUGMESI)
    form_bos(kayitli_arac)


def test_gecersiz_ilan_eski_bilgileri_temizler_ve_numarayi_korur(kayitli_arac):
    dugmeye_bas(kayitli_arac, TAHMIN_ET_DUGMESI)
    assert TAHMIN_ETIKETI in fiyat_kartlari(kayitli_arac)

    gecersiz_ilan_no = "9999999999"
    ilan_getir(kayitli_arac, gecersiz_ilan_no)
    assert [mesaj.value for mesaj in kayitli_arac.warning] == [
        "Bu ilan numarası örnek veri dosyamızda bulunamadı."
    ]
    form_bos(kayitli_arac, ilan_no=gecersiz_ilan_no)
    assert set(kaporta_durumlari(kayitli_arac).values()) == {"bilinmiyor"}


def test_manuel_arac_bilgileriyle_tahmin_alinir(app):
    app.number_input(key="form_yili").set_value(2019)
    app.number_input(key="form_km").set_value(95_000)
    app.selectbox(key="form_paketi").select("1.5 TSI Elegance")

    dugmeye_bas(app, TAHMIN_ET_DUGMESI)

    kartlar = fiyat_kartlari(app)
    assert kartlar[TAHMIN_ETIKETI] == "1.582.761 TL"
    assert SATICI_FIYATI_ETIKETI not in kartlar


def test_model_yili_paneli_secime_gore_guncellenir(app):
    def panel():
        return next(
            bolum for bolum in app.tabs[1].expander
            if bolum.label == "Model yılına göre hata analizi"
        )

    secici = next(secim for secim in panel().selectbox if secim.label == "Model yılı grubu")
    assert secici.options == ["1988-2009", "2010-2014", "2015-2019", "2020-2025"]
    assert {kart.label: kart.value for kart in panel().metric} == {
        "Test ilanı": "181",
        "Ortalama mutlak hata": "62.401 TL",
        "Medyan sapma": "-13.012 TL",
    }

    secici.select("2020-2025").run()
    hata_yok(app)

    assert {kart.label: kart.value for kart in panel().metric} == {
        "Test ilanı": "429",
        "Ortalama mutlak hata": "115.836 TL",
        "Medyan sapma": "+11.242 TL",
    }


def test_formu_temizle_tum_kaporta_secimlerini_sifirlar(kayitli_arac):
    assert kaporta_durumlari(kayitli_arac)["kaporta_sag_arka_kapi"] == "boyali"
    kayitli_arac.selectbox(key="kaporta_kaput").select("degismis").run()
    hata_yok(kayitli_arac)
    assert kaporta_durumlari(kayitli_arac)["kaporta_kaput"] == "degismis"

    dugmeye_bas(kayitli_arac, TEMIZLE_DUGMESI)

    durumlar = kaporta_durumlari(kayitli_arac)
    assert len(durumlar) == 11
    assert set(durumlar.values()) == {"bilinmiyor"}
