"""Tramer form önerisi kurallarının Ollama gerektirmeyen testleri."""

import ast
import re
from pathlib import Path

import pytest


APP_DOSYASI = Path(__file__).resolve().with_name("app.py")
FONKSIYONLAR = {"acik_kayit_yok_beyani", "tramer_form_onerisi"}


def kurallari_yukle():
    agac = ast.parse(APP_DOSYASI.read_text(encoding="utf-8"))
    tanimlar = [
        dugum for dugum in agac.body
        if isinstance(dugum, ast.FunctionDef) and dugum.name in FONKSIYONLAR
    ]
    ortam = {"re": re}
    exec(compile(ast.Module(body=tanimlar, type_ignores=[]), "app.py", "exec"), ortam)
    return ortam["tramer_form_onerisi"]


tramer_form_onerisi = kurallari_yukle()


def oneri(metin, tutar, kaynak=None, hasar_kaydi="var"):
    sonuc = {
        "hasar_kaydi": hasar_kaydi,
        "tramer_tutari_tl": tutar,
        "tutar_kaynak_cumlesi": metin if kaynak is None else kaynak,
    }
    return tramer_form_onerisi(metin, sonuc)[0]


@pytest.mark.parametrize("metin, tutar", [
    ("Araca 18.400 TL hasar yazılmış.", 18400),
    ("Geçen yıl kaskodan 52 bin TL hasar yazılmış.", 52000),
    ("ARACA 18.400 TL HASAR YAZILMIŞ.", 18400),
    ("Aracın 27.300 TL hasarı var.", 27300),
    ("Önceki sahibinden kalma 8.500 TL hasarı var.", 8500),
    ("22.500 TL hasar işlenmiş.", 22500),
    ("Araçta 12.600 TL hasar kaydı var.", 12600),
    ("15 bin TL'lik hasar kaydı bulunuyor.", 15000),
    ("Tramer 35 bin 500 lira, ağır hasar yok.", 35500),
    ("Tramer tutarı 6670 TL.", 6670),
    ("Tramer 5000, ağır hasar yok.", 5000),
    ("Tramer: 5 bin", 5000),
    ("8.500₺ tramer kaydı var.", 8500),
    ("Tramer kaydı toplam 18.000 TL.", 18000),
    ("Yaklaşık 39.000 TL ağır hasar kaydı var.", 39000),
    ("İki ayrı kazadan 6.200 TL ve 14.800 TL tramer var.", 21000),
    ("Fiyatı 1.075.000 TL olan aracımın 23.400 TL trameri vardır.", 23400),
])
def test_kayitli_hasar_tutari_onerilir(metin, tutar):
    assert oneri(metin, tutar) == tutar


@pytest.mark.parametrize("metin, tutar", [
    ("Hasar onarımına 19.750 TL harcadım.", 19750),
    ("Kazadan sonra hasar tamiri için 17.800 TL ödedim.", 17800),
    ("Hasarlı tamponu 40.000 TL'ye değiştirdim.", 40000),
    ("Sağ kapıda hasarı var, boyatmak 14.000 TL tutar.", 14000),
    ("Hasar kaydı için 9.000 TL harcadım.", 9000),
    ("Hasar kaydı var mı bilmiyorum, kaportaya 12.600 TL masraf yaptım.", 12600),
])
def test_onarim_masrafi_onerilmez(metin, tutar):
    assert oneri(metin, tutar) is None


@pytest.mark.parametrize("metin, tutar", [
    ("Tramer kaydı mevcut ama miktarını hatırlamıyorum, aracın fiyatı 890.000 TL.", 890000),
    ("Hasar yazılmış, tutarı belli değil, aracın fiyatı 985.000 TL.", 985000),
    ("Aracın fiyatı 1.240.000 TL, üzerine 31.500 TL hasar işlenmiş.", 1240000),
])
def test_ilan_fiyati_onerilmez(metin, tutar):
    assert oneri(metin, tutar) is None


@pytest.mark.parametrize("metin, dogru_tutar, yanlis_tutar", [
    ("Araca 24.600 TL hasar yazılmış, hasar onarımına 30.000 TL harcadım.", 24600, 30000),
    ("Hasar onarımına 30.000 TL harcadım, aracın 24.600 TL hasarı var.", 24600, 30000),
    ("Tramer kaydı 9.750 TL, debriyaja 31.000 TL ödedim.", 9750, 31000),
    ("6.200 TL ve 14.800 TL tramer var.", 21000, 14800),
    ("Araca 18.400 TL hasar yazılmış.", 18400, 184000),
])
def test_tutar_kaynaktaki_hasar_tutariyla_eslesmeli(metin, dogru_tutar, yanlis_tutar):
    assert oneri(metin, dogru_tutar) == dogru_tutar
    assert oneri(metin, yanlis_tutar) is None


def test_kaynak_cumle_ilanda_yoksa_onerilmez():
    assert oneri("Araca hasar yazılmış.", 18400, "18.400 TL hasar yazılmış.") is None


def test_tutar_belirsizse_kutu_bos_kalir():
    assert oneri("Araca hasar yazılmış ama tutarını bilmiyorum.", None, "") is None


def test_kayit_yok_beyani_sifir_onerir():
    assert oneri("HASAR KAYDI YOKTUR.", None, "", hasar_kaydi="yok") == 0


def test_kayit_yok_beyaniyla_tutar_celisirse_onerilmez():
    assert oneri("Hasar kaydı yoktur. 5.000 TL hasar yazılmış.", 5000) is None
