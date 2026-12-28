"""Unit tests for Stage 2 cleaning and Stage 6 feature engineering."""

import pandas as pd

from preprocessing.data_loader import clean_oil_data, clean_sales_data
from preprocessing.feature_engineering import build_features


def test_clean_sales_clips_negative_and_deduplicates():
    raw = pd.DataFrame(
        {
            "id": [1, 1, 2],
            "date": pd.to_datetime(["2023-01-01", "2023-01-01", "2023-01-02"]),
            "store_nbr": [1, 1, 1],
            "family": ["GROCERY", "GROCERY", "GROCERY"],
            "sales": [-5.0, -5.0, 12.5],
            "onpromotion": [None, None, 2],
        }
    )
    cleaned = clean_sales_data(raw)
    assert len(cleaned) == 2
    assert (cleaned["sales"] >= 0).all()
    assert cleaned["onpromotion"].isna().sum() == 0


def test_clean_oil_fills_missing_values():
    raw = pd.DataFrame(
        {
            "date": pd.to_datetime(["2023-01-01", "2023-01-02", "2023-01-03"]),
            "dcoilwtico": [50.0, None, 54.0],
        }
    )
    cleaned = clean_oil_data(raw)
    assert cleaned["dcoilwtico"].isna().sum() == 0
    assert cleaned.loc[1, "dcoilwtico"] == 52.0


def test_build_features_creates_expected_columns():
    dates = pd.date_range("2023-01-01", periods=40, freq="D")
    sales = pd.DataFrame(
        {
            "id": range(40),
            "date": dates,
            "store_nbr": 1,
            "family": "GROCERY",
            "sales": range(1, 41),
            "onpromotion": 0,
        }
    )
    features = build_features(sales, drop_na_lags=True)
    for col in ["day", "week", "month", "year", "is_weekend", "sales_lag_7", "sales_rolling_mean_7"]:
        assert col in features.columns
    assert len(features) == 10  # 40 rows minus first 30 NaN lag_30 rows
