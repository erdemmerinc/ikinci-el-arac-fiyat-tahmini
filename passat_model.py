"""Fiyat pipeline'ı ve Streamlit için ortak işlemler."""
import math
import unicodedata

import numpy as np
import pandas as pd


MODEL_DOSYASI = "passat_normalize_gb.joblib"
ALANLAR = ["year", "km", "variant"]
YAZIM = {s.casefold(): s for s in ("TSI", "FSI", "TDI", "e-TSI", "BlueMotion", "eHybrid", "CL", "GL")}


def paket_normalize(x):
    """09'daki kurallar. Noktalama ve teknik niteleyiciler korunur."""
    if pd.isna(x) or not str(x).strip():
        return np.nan
    kelimeler = unicodedata.normalize("NFC", str(x)).casefold().split()
    return " ".join(YAZIM.get(s, s.capitalize()) for s in kelimeler)


def paket_duzelt(df):
    return df.assign(variant=df.variant.map(paket_normalize))


def emsaller(veri, yil, km, paket):
    # Fiyat modeliyle birlikte kaydedilen emsaller zaten normalize edildi.
    grup = veri[(veri.year == yil) & (veri.variant == paket_normalize(paket))]
    return len(grup), grup.loc[grup.km.between(km - 20_000, km + 20_000), "price"]


def kalibrasyon_esigi(gercek, tahmin):
    skor = np.abs(np.log(np.asarray(gercek) / np.asarray(tahmin)))
    sira = math.ceil((len(skor) + 1) * 0.90)
    if sira > len(skor) or not np.isfinite(skor).all():
        raise ValueError("Kalibrasyon skorları geçersiz veya yetersiz.")
    return np.sort(skor)[sira - 1]


def tahmin_araligi(fiyat, esik):
    return fiyat * np.exp(-esik), fiyat * np.exp(esik)
