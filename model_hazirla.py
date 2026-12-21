"""09'un genel modelini üretir. Dış CSV yalnızca son değerlendirmede okunur."""
from pathlib import Path
import argparse
import hashlib

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from passat_model import ALANLAR, MODEL_DOSYASI, paket_duzelt, paket_normalize, kalibrasyon_esigi, tahmin_araligi

KOK = Path(__file__).resolve().parent
DATA = KOK / "data"


def veri_2025():
    v = pd.read_csv(DATA / "turkey_used_cars.csv")
    p = v[(v.brand.str.strip().str.lower() == "volkswagen") &
          (v.model.str.strip().str.lower() == "passat")].copy()
    for k in ("year", "km", "price"):
        p[k] = pd.to_numeric(p[k], errors="coerce")
    p = p[p.year.between(1988, 2025) & p.km.ge(0) & p.price.gt(0)]
    egitim = p.sample(frac=0.8, random_state=42)
    test = p.drop(egitim.index)
    assert (len(egitim), len(test)) == (8511, 2128)
    return egitim, test


def egit(v):
    on_islem = ColumnTransformer([
        ("sayisal", StandardScaler(), ["year", "km"]),
        ("paket", make_pipeline(SimpleImputer(strategy="constant", fill_value="Bilinmiyor"),
                                OneHotEncoder(handle_unknown="ignore", sparse_output=False)), ["variant"]),
    ])
    gb = GradientBoostingRegressor(n_estimators=180, learning_rate=0.08, max_depth=5, random_state=42)
    hedef = TransformedTargetRegressor(regressor=gb, func=np.log, inverse_func=np.exp)
    return make_pipeline(FunctionTransformer(paket_duzelt), on_islem, hedef).fit(v[ALANLAR], v.price)


def dis_veri(dosya, egitim):
    # 08'deki 397 ilanı koru. Yeni bir paket veya donanım tahmin etme.
    if hashlib.sha256(dosya.read_bytes()).hexdigest() != "436758934313a463bba0ebed02276d2b0ba866b1cde83dc13b95272c916a4d1d":
        raise ValueError("08'de kullanılan CSV ile dosya özeti farklı.")
    a = pd.read_csv(dosya)
    p = a[a.slug == "volkswagen-passat"].copy()
    p["variant"] = p.title.str.removeprefix("Volkswagen Passat ").map(paket_normalize)
    p = p[p.variant.isin(egitim.variant.map(paket_normalize)) & p.variant.ne("1.6 TDI BlueMotion")]
    assert len(p) == 397
    return p.rename(columns={"price_tl": "price"})


def olc(v, model, esik):
    t = model.predict(v[ALANLAR])
    alt, ust = tahmin_araligi(t, esik)
    hata = t - v.price
    yuzde = 100 * hata.abs() / v.price
    return dict(ilan_sayisi=len(v), mae_tl=hata.abs().mean(), rmse_tl=np.sqrt((hata**2).mean()),
                medyan_sapma_tl=hata.median(), mape_pct=yuzde.mean(),
                r2=r2_score(v.price, t) if v.price.nunique() > 1 else np.nan,
                **{f"pm{k}_pct": 100 * yuzde.le(k).mean() for k in (5, 10, 15, 20)},
                kapsama_pct=100 * v.price.between(alt, ust).mean())


def hazirla(dosya):
    egitim, test = veri_2025()
    fit, kal = train_test_split(egitim, test_size=0.1, random_state=42)
    model = egit(fit)
    esik = kalibrasyon_esigi(kal.price, model.predict(kal[ALANLAR]))
    emsal = paket_duzelt(fit[ALANLAR + ["price"]])
    kayit = dict(model=model, model_adi="Gradient Boosting", esik=esik, kalibrasyon_adedi=len(kal),
                 emsal_verisi=emsal, motor_paket_secenekleri=sorted(emsal.variant.dropna().unique()))
    dis = dis_veri(dosya, egitim)
    piyasa = pd.DataFrame({ad: olc(v, model, esik) for ad, v in
                           [("Aralık 2025", test), ("Temmuz 2026", dis)]}).T
    print(piyasa.to_string(), "Eşik", esik)
    gruplar = {
        "yil": pd.cut(test.year, [1987, 2009, 2014, 2019, 2025],
                      labels=["1988-2009", "2010-2014", "2015-2019", "2020-2025"]),
        "km": pd.cut(test.km, [0, 100000, 200000, 300000, np.inf], right=False,
                     labels=["0-99.999", "100.000-199.999", "200.000-299.999", "300.000+"]),
        "paket": test.variant.map(paket_normalize),
    }
    for ad, anahtar in gruplar.items():
        sonuc = pd.DataFrame({k: olc(v, model, esik) for k, v in test.groupby(anahtar, observed=True)}).T
        sonuc.to_csv(DATA / f"aktif_{ad}.csv", index_label="segment")
    piyasa.to_csv(DATA / "aktif_piyasa.csv", index_label="donem")
    joblib.dump(kayit, KOK / "models" / MODEL_DOSYASI, compress=3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dis_csv", type=Path)
    hazirla(parser.parse_args().dis_csv)
