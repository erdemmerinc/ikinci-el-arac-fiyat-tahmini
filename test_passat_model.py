"""Kayıtlı aktif modeli kaynak 2025 verisinden bağımsız olarak denetle."""
import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.model_selection import train_test_split

from model_hazirla import KOK, DATA, veri_2025
from passat_model import ALANLAR, MODEL_DOSYASI, emsaller, paket_normalize, tahmin_araligi


@pytest.fixture(scope="module")
def aktif():
    return joblib.load(KOK / "models" / MODEL_DOSYASI)


def test_teknik_paketler():
    assert paket_normalize("  1.5 tSi   ELEGANCE ") == "1.5 TSI Elegance"
    assert paket_normalize("1.6 TDi BlueMotion") != paket_normalize("1.6 TDI")
    assert paket_normalize("1.5 e-TSI Business") != paket_normalize("1.5 TSI Business")
    assert pd.isna(paket_normalize(None))
    assert pd.isna(paket_normalize("   "))


def test_esit_tahmin_ve_emsaller(aktif):
    adlar = ["1.5 TSI Elegance", "1.5 TSI  Elegance", " 1.5 tsi   ELEGANCE "]
    x = pd.DataFrame({"year": 2021, "km": 107000, "variant": adlar})
    fiyatlar = aktif["model"].predict(x)
    assert len(set(fiyatlar)) == 1
    assert fiyatlar[0] == pytest.approx(2285664.2027, abs=0.01)
    for ad in adlar:
        sayi, fiyat = emsaller(aktif["emsal_verisi"], 2021, 107000, ad)
        assert (sayi, len(fiyat), fiyat.median()) == (76, 24, 2390000)


def test_kalibrasyon_ve_test_ayri(aktif):
    egitim, test = veri_2025()
    fit, kal = train_test_split(egitim, test_size=0.1, random_state=42)
    assert (len(fit), len(kal), len(test)) == (7659, 852, 2128)
    assert set(fit.index) == set(aktif["emsal_verisi"].index)
    assert not set(kal.index) & set(fit.index)
    assert not set(egitim.index) & set(test.index)
    model = aktif["model"]
    skor = abs(np.log(kal.price) - np.log(model.predict(kal[ALANLAR])))
    assert aktif["esik"] == pytest.approx(skor.nsmallest(768).max(), abs=1e-12)
    t = model.predict(test[ALANLAR])
    alt, ust = tahmin_araligi(t, aktif["esik"])
    assert ((0 < alt) & (alt < t) & (t < ust)).all()
    assert test.price.between(alt, ust).sum() == 1949
    assert abs(test.price - t).mean() == pytest.approx(99787.024, abs=0.01)


def test_paket_raporu_gercek_testten(aktif):
    _, test = veri_2025()
    t = aktif["model"].predict(test[ALANLAR])
    hata = abs(t - test.price)
    grup = test.variant.map(paket_normalize)
    rapor = pd.read_csv(DATA / "aktif_paket.csv", index_col="segment")
    assert rapor.ilan_sayisi.sum() == len(test)
    for ad, idx in test.groupby(grup).groups.items():
        h = hata.loc[idx]
        oran = h / test.loc[idx, "price"]
        satir = rapor.loc[ad]
        assert satir.ilan_sayisi == len(idx)
        assert satir.mae_tl == pytest.approx(h.mean())
        assert satir.mape_pct == pytest.approx(100 * oran.mean())
        assert satir.pm10_pct == pytest.approx(100 * (oran <= .1).mean())
