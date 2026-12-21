"""Aralık dış doğrulaması ve Streamlit'in çevrimdışı davranışı."""
from pathlib import Path
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd
import pytest
import requests
from streamlit.testing.v1 import AppTest

from passat_model import ALANLAR, MODEL_DOSYASI, paket_normalize


KOK = Path(__file__).resolve().parent


def test_aralik_ozeti_kayitli_modelle_eslesir():
    a = pd.read_csv(KOK / "data/guncel_ilanlar.csv", dtype={"ilan_id": str})
    v = a[a.ilan_id != "1236325566"].rename(columns={"model_yili": "year"})
    assert len(v) == v.ilan_id.nunique() == 505
    v["variant"] = v.aciklama.str.partition(". ")[0].map(paket_normalize)
    kayit = joblib.load(KOK / "models" / MODEL_DOSYASI)
    assert v.variant.isin(kayit["motor_paket_secenekleri"]).all()
    t = kayit["model"].predict(v[ALANLAR])
    hata = t - v.fiyat
    oran = abs(hata) / v.fiyat
    satir = pd.read_csv(KOK / "data/aralik_2026_ozet.csv").iloc[0]
    assert satir.ilan_sayisi == len(v)
    assert satir.mae_tl == pytest.approx(abs(hata).mean())
    assert satir.rmse_tl == pytest.approx(np.sqrt((hata**2).mean()))
    assert satir.mape_pct == pytest.approx(100 * oran.mean())
    assert satir.medyan_sapma_tl == pytest.approx(hata.median())
    assert satir.r2 == pytest.approx(1 - (hata**2).sum() / ((v.fiyat-v.fiyat.mean())**2).sum())
    for k in (5, 10, 15, 20):
        assert satir[f"pm{k}_pct"] == pytest.approx(100 * (oran <= k/100).mean())
    kapsama = abs(np.log(v.fiyat/t)) <= kayit["esik"]
    assert kapsama.sum() == 422
    assert satir.kapsama_pct == pytest.approx(100 * kapsama.mean())


def test_analiz_ve_ollama_baglanti_hatasi():
    app = AppTest.from_file(str(KOK / "app.py"), default_timeout=45).run()
    assert not app.exception
    assert list(app.tabs[1].table[0].value["Aralık 2026"]) == [
        "505", "195.186 TL", "%9,22", "0,457", "%61,58", "-106.813 TL", "%83,56"
    ]
    def tikla(ad):
        next(b for b in app.button if b.label == ad).click().run()
        assert not app.exception

    app.text_input(key="ilan_no").set_value("1236325566")
    tikla("İlanı getir")
    tikla("Fiyat tahmin et")
    # Açık 6.670 TL beyanı artık yerelde çözülür. Bağlantı yolunu belirsiz metinle sına.
    app.text_area(key="arac_aciklamasi").set_value("Sorguda görünen 9.400 TL eski kazanın tramer bedeli.")
    with patch("requests.post", side_effect=requests.ConnectionError("offline")) as post:
        tikla("Açıklamadan tramer oku")
        post.assert_called_once()
    assert "Açıklama okunamadı" in app.error[0].value
    assert app.text_input(key="tramer_girdisi").value == "6670"
    assert "tramer_okuma_sonucu" not in app.session_state
    assert app.tabs[0].metric[0].value == "2.285.664 TL"
    tikla("Yeni araç / Formu temizle")
    assert not app.error and not app.tabs[0].metric
