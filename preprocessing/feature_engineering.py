"""Stage 6: Leak-Free Feature Engineering for Demand Forecasting.

Builds calendar, holiday, promotion, lag, rolling-average, and store-level
features for each (store_nbr, family, date) time series.

CRITICAL (No Data Leakage):
All lag and rolling features are shifted by at least 1 day so that only
past information available at prediction time is used.
"""

import logging
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from config import PROCESSED_DATA_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    """Extract day, week, month, year, day_of_week, and weekend indicator."""
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"])
    out["day"] = out["date"].dt.day.astype(np.int16)
    out["week"] = out["date"].dt.isocalendar().week.astype(np.int16)
    out["month"] = out["date"].dt.month.astype(np.int16)
    out["year"] = out["date"].dt.year.astype(np.int16)
    out["day_of_week"] = out["date"].dt.dayofweek.astype(np.int16)
    out["is_weekend"] = (out["day_of_week"] >= 5).astype(np.int8)
    return out


def add_holiday_feature(
    df: pd.DataFrame,
    holidays_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Add binary `is_holiday` indicator based on non-transferred holidays."""
    out = df.copy()
    if holidays_df is not None and not holidays_df.empty:
        holiday_dates = pd.to_datetime(holidays_df["date"]).dt.normalize().unique()
        out["is_holiday"] = out["date"].dt.normalize().isin(holiday_dates).astype(np.int8)
    else:
        out["is_holiday"] = 0
    return out


def add_lag_and_rolling_features(
    df: pd.DataFrame,
    lags: tuple[int, ...] = (7, 14, 30),
    windows: tuple[int, ...] = (7, 30),
) -> pd.DataFrame:
    """Create leak-free lag and rolling-average features per store & product."""
    out = df.sort_values(["store_nbr", "family", "date"]).copy()
    group = out.groupby(["store_nbr", "family"])["sales"]

    for lag in lags:
        out[f"sales_lag_{lag}"] = group.shift(lag)

    # Shift by 1 BEFORE rolling so the current day's sales never leak in
    shifted_sales = group.shift(1)
    for window in windows:
        out[f"sales_rolling_mean_{window}"] = (
            shifted_sales.groupby([out["store_nbr"], out["family"]])
            .rolling(window=window, min_periods=1)
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )

    return out


def build_features(
    sales_df: pd.DataFrame,
    stores_df: Optional[pd.DataFrame] = None,
    holidays_df: Optional[pd.DataFrame] = None,
    drop_na_lags: bool = True,
) -> pd.DataFrame:
    """Run the full feature engineering pipeline on a cleaned sales DataFrame."""
    df = add_calendar_features(sales_df)
    df = add_holiday_feature(df, holidays_df)

    if stores_df is not None and not stores_df.empty:
        df = df.merge(
            stores_df[["store_nbr", "city", "state", "type", "cluster"]],
            on="store_nbr",
            how="left",
        )

    df = add_lag_and_rolling_features(df)

    if drop_na_lags:
        before = len(df)
        df = df.dropna(subset=["sales_lag_7", "sales_lag_14", "sales_lag_30"]).reset_index(drop=True)
        logger.info("Dropped %d initial rows with NaN lag values.", before - len(df))

    return df


def run_feature_engineering(processed_dir: Path = PROCESSED_DATA_DIR) -> Path:
    """Load cleaned CSVs, build features, and save `data/processed/features.csv`."""
    sales_path = processed_dir / "sales_cleaned.csv"
    if not sales_path.exists():
        raise FileNotFoundError(
            f"{sales_path} not found. Run Stage 2/5 ETL first."
        )

    sales_df = pd.read_csv(sales_path, parse_dates=["date"])
    stores_path = processed_dir / "stores_cleaned.csv"
    holidays_path = processed_dir / "holidays_cleaned.csv"

    stores_df = pd.read_csv(stores_path) if stores_path.exists() else None
    holidays_df = pd.read_csv(holidays_path, parse_dates=["date"]) if holidays_path.exists() else None

    features_df = build_features(sales_df, stores_df=stores_df, holidays_df=holidays_df)
    output_path = processed_dir / "features.csv"
    features_df.to_csv(output_path, index=False)
    logger.info("Saved engineered features to %s (%d rows, %d cols)",
                output_path, len(features_df), features_df.shape[1])
    return output_path


if __name__ == "__main__":
    run_feature_engineering()
