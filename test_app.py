"""Streamlit uygulamasının depodaki CSV ve fiyat modeliyle regresyon testleri."""

from pathlib import Path

import joblib
import pandas as pd
import pytest
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor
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
    assert fiyat_kartlari(kayitli_arac)[TAHMIN_ETIKETI] == "2.285.664 TL"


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
    assert kartlar[TAHMIN_ETIKETI] == "2.201.086 TL"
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
        "Ortalama mutlak hata": "65.716 TL",
        "Medyan sapma": "-16.452 TL",
    }

    secici.select("2020-2025").run()
    hata_yok(app)

    assert {kart.label: kart.value for kart in panel().metric} == {
        "Test ilanı": "429",
        "Ortalama mutlak hata": "121.135 TL",
        "Medyan sapma": "-20.543 TL",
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


def test_gradient_boosting_modeli_dogrudan_tl_dondurur():
    kayit = joblib.load(APP_DOSYASI.parent / "models" / "passat_gradient_boosting.joblib")
    model = kayit["model"]
    assert isinstance(model[-1], TransformedTargetRegressor)
    assert isinstance(model[-1].regressor_, GradientBoostingRegressor)
    assert kayit["emsal_verisi"].shape == (8511, 3)
    assert "1.5 TSI Elegance" in kayit["motor_paket_secenekleri"]
    araclar = pd.DataFrame({
        "year": [2021, 2019], "km": [107_000, 95_000],
        "variant": ["1.5 TSI Elegance"] * 2,
    })
    assert model.predict(araclar) == pytest.approx([1853262.011, 1826327.567], abs=0.01)


def test_model_karsilastirma_paneli(app):
    analiz = app.tabs[1]
    assert analiz.subheader[0].value == "Aktif model • Gradient Boosting"
    assert analiz.metric[0].value == "%4,69"
    assert len(analiz.get("arrow_vega_lite_chart")) == 1
    tablo = analiz.dataframe[0].value
    assert set(tablo.index) == {
        "Gradient Boosting", "Gradient Boosting (07)", "Ridge", "Extra Trees", "Random Forest", "HistGradientBoosting",
    }
    assert tablo.loc["Gradient Boosting"].to_dict() == {
        "MAE (TL)": 99787.024, "R²": 0.914, "MAPE (%)": 7.782,
        "±%5": 43.985, "±%10": 72.838, "±%15": 88.064, "±%20": 93.891,
    }
    assert tablo.loc["Gradient Boosting (07)"].to_dict() == {
        "MAE (TL)": 97415.696, "R²": 0.920, "MAPE (%)": 7.657,
        "±%5": 44.549, "±%10": 73.496, "±%15": 88.675, "±%20": 94.314,
    }


def test_kilometre_paneli_grup_degisimini_yansitir(app):
    def panel():
        return next(b for b in app.tabs[1].expander if b.label == "Kilometreye göre hata analizi")

    assert [m.value for m in panel().metric] == ["299", "136.148 TL", "-35.807 TL"]
    panel().selectbox[0].select("300.000+").run()
    hata_yok(app)
    assert [m.value for m in panel().metric] == ["16", "79.363 TL", "+39.294 TL"]


def test_paket_listesi_tekil_ve_teknik_ayrimlar_korunur(app):
    secenekler = app.selectbox(key="form_paketi").options
    assert len(secenekler) == len(set(secenekler)) == 61
    assert "1.5 TSI Elegance" in secenekler
    assert "1.5 e-TSI Elegance" in secenekler
    assert all("  " not in p for p in secenekler)


def test_ilan_degerlendirme_ve_sifirlama(kayitli_arac):
    dugmeye_bas(kayitli_arac, TAHMIN_ET_DUGMESI)
    kartlar = fiyat_kartlari(kayitli_arac)
    assert kartlar["Yakın emsal"] == "24"
    assert kartlar["Yakın emsallerin medyan fiyatı"] == "2.390.000 TL"
    assert kartlar["Tahmin aralığı · %90 hedef"] == "1.922.879 TL – 2.716.895 TL"
    assert kartlar["Paket test ilanı"] == "69"
    assert kartlar["Ortalama mutlak hata"] == "196.988 TL"
    assert kartlar["Ortalama mutlak yüzde hata"] == "%8,96"
    assert kartlar["±%10 içinde"] == "%66,67"
    dugmeye_bas(kayitli_arac, TEMIZLE_DUGMESI)
    form_bos(kayitli_arac)


def test_yetersiz_paket_ve_emsal_yok(app):
    dugmeye_bas(app, TAHMIN_ET_DUGMESI)
    assert any("motor ve paket seç" in m.value for m in app.warning)
    assert not fiyat_kartlari(app)
    app.selectbox(key="form_paketi").select("1.5 eHybrid Impression")
    dugmeye_bas(app, TAHMIN_ET_DUGMESI)
    assert any("yeterli veri yok" in m.value for m in app.info)
    assert fiyat_kartlari(app)["Yakın emsallerin medyan fiyatı"] == "Veri yok"
    assert "±%10 içinde" not in fiyat_kartlari(app)


def test_piyasa_karsilastirmasi(app):
    panel = next(x for x in app.tabs[1].expander if x.label == "2025 ve 2026 Piyasa Karşılaştırması")
    tablo = panel.table[0].value
    assert list(tablo["Aralık 2025"]) == [
        "2128", "99.787 TL", "%7,78", "0,914", "%72,84", "-16.701 TL", "%91,59"
    ]
    assert list(tablo["Temmuz 2026"]) == [
        "397", "191.148 TL", "%9,99", "0,666", "%59,45", "-115.674 TL", "%80,35"
    ]
