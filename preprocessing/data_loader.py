"""Data loading, inspection, cleaning, and saving utilities for Stage 2.

Handles the Kaggle 'Store Sales - Time Series Forecasting' dataset:
- train.csv
- test.csv
- stores.csv
- oil.csv
- holidays_events.csv
- transactions.csv
"""

import logging
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

from config import PROCESSED_DATA_DIR, RAW_DATA_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

EXPECTED_FILES = [
    "train.csv",
    "test.csv",
    "stores.csv",
    "oil.csv",
    "holidays_events.csv",
    "transactions.csv",
]


def load_raw_datasets(raw_dir: Path = RAW_DATA_DIR) -> Dict[str, pd.DataFrame]:
    """Load all available Kaggle Store Sales CSV files from raw_dir."""
    datasets: Dict[str, pd.DataFrame] = {}

    for filename in EXPECTED_FILES:
        file_path = raw_dir / filename
        if not file_path.exists():
            logger.warning("Missing file: %s (expected at %s)", filename, file_path)
            continue

        key = filename.replace(".csv", "")
        df = pd.read_csv(file_path)
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
        datasets[key] = df
        logger.info("Loaded %-16s | shape: %s", filename, df.shape)

    if not datasets:
        raise FileNotFoundError(
            f"No dataset CSV files found in {raw_dir}. "
            "Please download the Kaggle Store Sales dataset into data/raw/."
        )

    return datasets


def inspect_dataset(name: str, df: pd.DataFrame) -> None:
    """Log basic health checks: shape, dtypes, missing values, duplicates."""
    missing = df.isna().sum()
    missing_cols = missing[missing > 0].to_dict()
    duplicates = int(df.duplicated().sum())

    logger.info("--- Inspecting: %s ---", name)
    logger.info("Rows: %d | Columns: %d", df.shape[0], df.shape[1])
    logger.info("Duplicates: %d", duplicates)
    logger.info("Missing values: %s", missing_cols if missing_cols else "None")

    if "date" in df.columns:
        logger.info(
            "Date range: %s to %s",
            df["date"].min().date(),
            df["date"].max().date(),
        )


def clean_oil_data(oil_df: pd.DataFrame) -> pd.DataFrame:
    """Sort oil prices chronologically and fill missing values via interpolation.

    Oil prices are missing on weekends/holidays. Using forward-fill after linear
    interpolation avoids future leakage while keeping the daily series continuous.
    """
    df = oil_df.copy().sort_values("date").reset_index(drop=True)
    df["dcoilwtico"] = df["dcoilwtico"].interpolate(method="linear", limit_direction="forward")
    df["dcoilwtico"] = df["dcoilwtico"].bfill()
    df["dcoilwtico"] = df["dcoilwtico"].astype(np.float64)
    return df


def clean_holidays_data(holidays_df: pd.DataFrame) -> pd.DataFrame:
    """Remove transferred holidays (they were moved to another date)."""
    df = holidays_df.copy().drop_duplicates().reset_index(drop=True)
    df = df[df["transferred"] == False].copy()  # noqa: E712
    return df


def clean_sales_data(train_df: pd.DataFrame) -> pd.DataFrame:
    """Standardize types, drop exact duplicates, and clip negative sales."""
    df = train_df.copy().drop_duplicates().sort_values(["date", "store_nbr", "family"])
    df["store_nbr"] = df["store_nbr"].astype(np.int32)
    df["onpromotion"] = df["onpromotion"].fillna(0).astype(np.int32)
    df["sales"] = df["sales"].clip(lower=0.0).astype(np.float64)
    return df.reset_index(drop=True)


def clean_transactions_data(tx_df: pd.DataFrame) -> pd.DataFrame:
    """Deduplicate and enforce integer transaction counts."""
    df = tx_df.copy().drop_duplicates().sort_values(["date", "store_nbr"])
    df["store_nbr"] = df["store_nbr"].astype(np.int32)
    df["transactions"] = df["transactions"].fillna(0).astype(np.int32)
    return df.reset_index(drop=True)


def run_stage2_cleaning(
    raw_dir: Path = RAW_DATA_DIR,
    processed_dir: Path = PROCESSED_DATA_DIR,
) -> Dict[str, pd.DataFrame]:
    """Load, inspect, clean, and save processed CSV files."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    datasets = load_raw_datasets(raw_dir)

    for name, df in datasets.items():
        inspect_dataset(name, df)

    cleaned: Dict[str, pd.DataFrame] = {}

    if "train" in datasets:
        cleaned["sales_cleaned"] = clean_sales_data(datasets["train"])
    if "test" in datasets:
        cleaned["test_cleaned"] = datasets["test"].copy().sort_values(["date", "store_nbr", "family"])
    if "stores" in datasets:
        cleaned["stores_cleaned"] = datasets["stores"].copy().drop_duplicates()
    if "oil" in datasets:
        cleaned["oil_cleaned"] = clean_oil_data(datasets["oil"])
    if "holidays_events" in datasets:
        cleaned["holidays_cleaned"] = clean_holidays_data(datasets["holidays_events"])
    if "transactions" in datasets:
        cleaned["transactions_cleaned"] = clean_transactions_data(datasets["transactions"])

    for name, df in cleaned.items():
        output_path = processed_dir / f"{name}.csv"
        df.to_csv(output_path, index=False)
        logger.info("Saved %s (%d rows)", output_path, len(df))

    return cleaned


if __name__ == "__main__":
    run_stage2_cleaning()
