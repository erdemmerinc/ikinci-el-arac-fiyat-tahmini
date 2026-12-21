"""Beyan kuralları ve gerçek uygulama akışı."""
from decimal import Decimal
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from kondisyon_analizi import PARCALAR, degerlendir


def test_bilinmeyen_orijinal_sayilmaz():
    r = degerlendir({"kaput": "orijinal", "tavan": "tanımsız"})
    assert r["sayilar"] == {"orijinal": 1, "bilinmiyor": 10}
    assert not r["islemler"]
    assert "bilinmiyor" in r["notlar"][0]


def test_tum_parcalar_orijinal():
    r = degerlendir(dict.fromkeys(PARCALAR, "orijinal"))
    assert r["sayilar"]["orijinal"] == 11
    assert "tamamı orijinal" in r["notlar"][0]


def test_boya_ve_lokal_boya():
    r = degerlendir({"sol_on_kapi": "lokal_boyali", "sag_arka_camurluk": "boyali"})
    assert r["islemler"] == [("Sol ön kapı", "Lokal boyalı"), ("Sağ arka çamurluk", "Boyalı")]
    for ifade in ("yalnızca boya", "2 parçada", "Kapılar", "Çamurluklar"):
        assert ifade in " ".join(r["notlar"])


def test_karisik_islemler():
    r = degerlendir({"tavan": "degismis", "kaput": "degismis", "bagaj_kapagi": "boyali"})
    assert r["sayilar"] == {"degismis": 2, "boyali": 1, "bilinmiyor": 8}
    metin = " ".join(r["notlar"])
    assert "Kaput değişimi" in metin and "Tavan değişimi" in metin
    assert "Bagaj kapağı" in metin and "yalnızca boya" not in metin


@pytest.mark.parametrize("aciklama,kod", [
    ("Araç BOYASIZDIR.", "boyali"),
    ("BOYASIZ", "lokal_boyali"),
    ("DEĞİŞENSİZ", "degismis"),
    ("Değişen parça yoktur.", "degismis"),
    ("Tamamen orijinal", "lokal_boyali"),
    ("ARAÇ TAMAMEN ORİJİNAL.", "degismis"),
])
def test_celiski(aciklama, kod):
    assert len(degerlendir({"kaput": kod}, aciklama)["uyarilar"]) == 1


@pytest.mark.parametrize("metin", [
    "Hasar kaydı yok.", "Ağır hasar kaydı yok.", "Boyasız olabilir.",
    "Kaput boyasız.", "Değişensiz değil.", "Tamamen orijinal mi?",
    "Sanırım boyasız.", "Boyasız, ancak emin değilim.", "Boyasız denemez.",
])
def test_belirsiz_veya_kismi_beyan(metin):
    assert not degerlendir({"tavan": "boyali", "sol_on_kapi": "degismis"}, metin)["uyarilar"]


def test_tramer_celiski_ve_oran():
    r = degerlendir({}, "HASAR KAYDI YOKTUR.", "6.670,50", 2000000)
    assert len(r["uyarilar"]) == 1
    assert r["oran"] == Decimal("0.333525")
    assert not degerlendir({}, "Ağır hasar kaydı yok.", "6670")["uyarilar"]


def test_bos_sifir_ve_gecersiz():
    assert degerlendir({}, tramer=" ")["tutar"] is None
    assert degerlendir({}, tramer="0", fiyat=2000000)["oran"] == 0
    assert degerlendir({}, tramer="15500")["oran"] is None
    for girdi in ("-50", "NaN", "abc", "12.3.4"):
        r = degerlendir({}, tramer=girdi, fiyat=2000000)
        assert r["hata"] and r["tutar"] is None and r["oran"] is None


def test_kart_guncelleme_ve_sifirlama():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=45).run()

    def bas(ad):
        next(b for b in app.button if b.label == ad).click().run()
        assert not app.exception

    def metin():
        return " ".join(str(m.value) for m in app.tabs[0].markdown)

    app.text_input(key="ilan_no").set_value("1236325566")
    bas("İlanı getir")
    assert "Sağ arka kapı · Boyalı" in metin() and "6.670 TL" in metin()
    bas("Fiyat tahmin et")
    assert "%0,29" in metin()
    app.selectbox(key="kaporta_tavan").select("degismis").run()
    assert "Tavan değişimi" in metin()
    assert any("Değişensiz" in w.value for w in app.warning)
    app.text_area(key="arac_aciklamasi").set_value("Boyasız. Hasar kaydı yok.").run()
    assert len(app.warning) == 2
    app.text_input(key="tramer_girdisi").set_value("0").run()
    assert len(app.warning) == 1 and "%0,00" in metin()
    assert [m.value for m in app.tabs[0].metric][0:3] == ["2.285.664 TL", "2.325.000 TL", "24"]
    bas("Yeni araç / Formu temizle")
    assert not app.warning and not app.tabs[0].metric
    assert "Tutar belirtilmedi" in metin() and "11 parçanın durumu bilinmiyor" in metin()
    assert "Tavan değişimi" not in metin() and "%0,00" not in metin()
