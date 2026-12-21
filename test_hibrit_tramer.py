"""Türkçe regresyon seti. Gerçek Ollama gerekmez."""
from pathlib import Path
from decimal import Decimal
from time import sleep, perf_counter
from unittest.mock import Mock, patch

import pytest
from streamlit.testing.v1 import AppTest

import hibrit_tramer as h


SENARYOLAR = [
    ("İki ayrı kazadan 12.500 TL ve 18.750 TL tramer kaydı bulunmaktadır. Bakıma 45.000 TL harcadım. Fiyatım 1.950.000 TL.", 31250),
    ("Tramer tutarı 6670 TL.", 6670),
    ("Hasar kaydı yoktur. Fiyat 970.000 TL.", 0),
    ("Ağır hasar kaydı yok, 12.000 TL tramer var.", 12000),
    ("Kaskodan 8.500 TL hasar işlenmiş. 6.000 TL hasar yazılmış.", 14500),
    ("Tramer 5.000 TL ve 7.500 TL. Toplam tramer 12.500 TL.", 12500),
    ("Bakıma 19.000 TL harcadım. Araç 107.000 km.", None),
    ("Hasar kaydı yoktur. 8.000 TL tramer var.", None),
    ("Sorguda görünen 9.400 TL eski kazanın tramer bedeli.", 9400),
    ("Hasar kaydı var, tutarı net değil.", None),
    ("Araçta 12.600 TL hasar kaydı var.", 12600),
    ("15 bin TL'lik hasar kaydı bulunuyor.", 15000),
    ("Tramer 35 bin 500 lira, ağır hasar yok.", 35500),
    ("Tramer 5000, ağır hasar yok.", 5000),
    ("Tramer: 5 bin", 5000),
    ("8.500₺ tramer kaydı var.", 8500),
    ("Tramer kaydı toplam 18.000 TL.", 18000),
    ("İki ayrı kazadan 6.200 TL ve 14.800 TL tramer var.", 21000),
    ("Fiyatı 1.075.000 TL olan aracımın 23.400 TL trameri vardır.", 23400),
    ("Tramer kaydı 9.750 TL, debriyaja 31.000 TL ödedim.", 9750),
    ("Geçen yıl kaskodan 52 bin TL hasar yazılmış.", 52000),
    ("Ağır hasar yok.", None),
    ("HASAR KAYDI YOKTUR.", 0),
    ("Sadece bakım ve onarım 44.000 TL tuttu.", None),
    ("Tramer yok. Aracım 75.000 km.", 0),
    ("2019 model, tramer 0 TL.", 0),
    ("Tramer kaydı 3.500 TL + 4.500 TL. Bakım 21.000 TL.", 8000),
    ("Tramer 3.000 TL ve 2.000 TL. Toplam 7.000 TL.", None),
    ("Tramer 1.000 TL. Fiyatım 920.000 TL.", 1000),
    ("Kaza sonrası tamire 10 bin TL verdim.", None),
    ("Hasar kaydı için 9.000 TL harcadım.", None),
    ("Tramer kaydı mevcut. Tutarı bilinmiyor.", None),
    ("2021'de 5.000 TL, 2022'de 7.000 TL tramer var.", 12000),
    ("Tramer 5.000 TL ve 5.000 TL.", 10000),
    ("Tramer toplamı 10.000 TL. 4.000 TL ve 6.000 TL tramer.", 10000),
    ("Tutarı 7.500 TL olabilir, trameri bilmiyorum.", None),
    ("2020 model aracım 122.000 km, fiyatı 1.950.000 TL.", None),
    ("HASAR KAYDI BULUNMAMAKTADIR.", 0),
    ("Araca 12.300 TL hasar kaydedilmiş.", 12300),
    ("Tramer: 12.345,50 TL.", 12345.5),
    ("Bakım 7000 TL, tramer 8000 TL, satış 950000 TL.", 8000),
    ("Tramer 100.000 km'de sorgulandı.", None),
    ("Hasar kaydı yok. Tramer kaydı var.", None),
    ("Tramer 12.500 ve 18.750 TL.", 31250),
    ("Hasar onarımına 19.750 TL harcadım.", None),
    ("Tramer tutarı net değil, fiyat 1.500.000 TL.", None),
    ("Tramer yok, ağır hasar yok.", 0),
    ("Hasar kaydı: 2.900 TL. 4.100 TL hasar görünüyor.", 7000),
    ("Tramer 12.000 TL değil, 8.000 TL.", None),
    ("Hasar kaydı var ama tutarını bilmiyorum.", None),
    ("12.500 TL ve 18.750 TL olmak üzere toplam 31.250 TL tramer kaydı", 31250),
    ("İlk kaza 3.000 TL, ikinci kaza 7.000 TL tramer.", 10000),
    ("Tramer 0 TL. 14.000 TL hasar yazılmış.", None),
    ("Araç 110 bin km, 5.500 TL trameri var.", 5500),
    ("Toplam tramer kaydı 22.000 TL (10.000 TL ve 12.000 TL).", 22000),
    ("Tramer kaydı 2 adet, 12.000 TL ve 15.000 TL.", 27000),
    ("Tramer 2021 yılında 8.000 TL, 2023 yılında 10.000 TL.", 18000),
]


@pytest.mark.parametrize("metin,beklenen", SENARYOLAR)
def test_senaryo(metin, beklenen, monkeypatch):
    # Semantik sınıflandırıcı simülasyonu hiçbir zaman tutar döndürmez.
    def yanit(metin, adaylar, url, sure):
        return {"kayit": "var", "indeksler": list(range(len(adaylar)))}
    monkeypatch.setattr(h, "_istek", yanit)
    r = h.analiz(metin)
    assert not r["hata"]
    assert r["tutar"] == beklenen
    assert all(kaynak in metin for kaynak in r["kaynaklar"])


def test_ornek_hiz_ve_kaynak():
    with patch("requests.post") as post:
        r = h.analiz(SENARYOLAR[0][0])
        post.assert_not_called()
    assert r["tutarlar"] == [12500, 18750]
    assert r["tutar"] == 31250
    assert len(r["kaynaklar"]) == 1 and "Bakıma" not in r["kaynaklar"][0]
    assert r["sure"] < 1


@pytest.mark.parametrize("veri", [
    {"kayit":"var", "indeksler":[9]},
    {"kayit":"var", "indeksler":[0,0]},
    {"kayit":"var", "indeksler":[True]},
    {"kayit":"var", "indeksler":[-1]},
    {"kayit":"var", "indeksler":[0], "tutar":50000},
    {"kayit":"yok", "indeksler":[]},
    {"kayit":"var", "indeksler":[]},
    None, "bozuk",
])
def test_uydurma_ve_gecersiz_yanit(veri, monkeypatch):
    monkeypatch.setattr(h, "_istek", lambda *a: veri)
    assert h.analiz(SENARYOLAR[8][0])["tutar"] is None


def test_api_sinirlari():
    cevap = Mock()
    cevap.json.return_value = {"message":{"content":'{"kayit":"var","indeksler":[0]}'}}
    with patch("requests.post", return_value=cevap) as post:
        r = h.analiz(SENARYOLAR[8][0])
    veri = post.call_args.kwargs["json"]
    assert veri["think"] is False and veri["stream"] is False
    assert veri["options"] == {"temperature":0, "num_predict":96}
    assert veri["format"]["additionalProperties"] is False
    assert r["tutar"] == Decimal(9400)


def test_bekleme_siniri(monkeypatch):
    assert h.SURE <= 8
    monkeypatch.setattr(h, "SURE", .05)
    monkeypatch.setattr(h, "_istek", lambda *args: sleep(1))
    basla = perf_counter()
    r = h.analiz(SENARYOLAR[8][0])
    assert r["hata"] and r["tutar"] is None
    assert perf_counter() - basla < .8


def test_ekran_onay_duzenleme_ve_oturum():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=40).run()

    def bas(ad="Açıklamadan tramer oku"):
        next(b for b in app.button if b.label == ad).click().run()
        assert not app.exception and not app.error

    def kutu():
        return app.text_input(key="tramer_girdisi")

    app.text_area(key="arac_aciklamasi").set_value(SENARYOLAR[0][0])
    with patch("requests.post") as post:
        bas()
        post.assert_not_called()
    assert kutu().value == ""
    assert app.session_state["tramer_okuma_sonucu"]["tutarlar"] == [12500,18750]
    bas("Öneriyi kutuya aktar")
    assert kutu().value == "31250"
    kutu().set_value("4000").run()
    assert kutu().value == "4000"
    with patch("hibrit_tramer._istek", return_value={"kayit":"var","indeksler":[0]}) as api:
        app.text_area(key="arac_aciklamasi").set_value(SENARYOLAR[8][0])
        bas()
        bas()
        api.assert_called_once()
        assert app.session_state["tramer_okuma_sonucu"]["onbellek"]
        assert kutu().value == "4000"
    bas("Yeni araç / Formu temizle")
    assert "tramer_okuma_sonucu" not in app.session_state
    assert kutu().value == ""
