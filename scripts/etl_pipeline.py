"""Reusable Stage 5 ETL Pipeline: Extract -> Transform -> Load.

Supports:
- Extracting raw CSVs from `data/raw/`
- Transforming & validating records (duplicate prevention, missing value handling)
- Saving cleaned datasets to `data/processed/`
- Optional loading into PostgreSQL and/or Snowflake via CLI flags
"""

import argparse
import logging
from pathlib import Path
from typing import Dict

import pandas as pd

from config import PROCESSED_DATA_DIR, RAW_DATA_DIR
from preprocessing.data_loader import run_stage2_cleaning

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("etl_pipeline")


def validate_cleaned_datasets(datasets: Dict[str, pd.DataFrame]) -> None:
    """Run basic data quality checks before loading into databases."""
    if "sales_cleaned" in datasets:
        sales = datasets["sales_cleaned"]
        if sales.empty:
            raise ValueError("Validation failed: sales_cleaned is empty.")
        if (sales["sales"] < 0).any():
            raise ValueError("Validation failed: negative sales values found.")
        if sales[["date", "store_nbr", "family", "sales"]].isna().any().any():
            raise ValueError("Validation failed: NULLs in critical sales columns.")
        logger.info("Validation passed for sales_cleaned (%d rows).", len(sales))

    if "stores_cleaned" in datasets:
        stores = datasets["stores_cleaned"]
        if stores["store_nbr"].duplicated().any():
            raise ValueError("Validation failed: duplicate store_nbr in stores_cleaned.")
        logger.info("Validation passed for stores_cleaned (%d rows).", len(stores))


def run_etl(
    raw_dir: Path = RAW_DATA_DIR,
    processed_dir: Path = PROCESSED_DATA_DIR,
    load_postgres: bool = False,
    load_snowflake: bool = False,
) -> None:
    """Execute the full ETL pipeline with logging and exception handling."""
    logger.info("Starting ETL Pipeline...")

    # EXTRACT + TRANSFORM + SAVE PROCESSED CSVs
    try:
        cleaned = run_stage2_cleaning(raw_dir=raw_dir, processed_dir=processed_dir)
        validate_cleaned_datasets(cleaned)
    except Exception as exc:
        logger.exception("ETL Extract/Transform/Validate failed: %s", exc)
        raise

    # LOAD -> PostgreSQL (operational DB)
    if load_postgres:
        try:
            from database.load_data import run_load

            logger.info("Loading transformed datasets into PostgreSQL...")
            run_load(processed_dir=processed_dir)
        except Exception as exc:
            logger.exception("PostgreSQL load failed: %s", exc)
            raise

    # LOAD -> Snowflake (analytical cloud warehouse)
    if load_snowflake:
        try:
            from snowflake_integration.snowflake_client import load_csv_via_copy_into

            logger.info("Loading transformed datasets into Snowflake...")
            targets = [
                ("stores_cleaned.csv", "RAW.STORES"),
                ("sales_cleaned.csv", "RAW.SALES"),
                ("transactions_cleaned.csv", "RAW.TRANSACTIONS"),
                ("oil_cleaned.csv", "RAW.OIL"),
            ]
            for filename, table in targets:
                csv_path = processed_dir / filename
                if csv_path.exists():
                    load_csv_via_copy_into(csv_path, table)
                else:
                    logger.warning("Skipping %s (file not found).", filename)
        except Exception as exc:
            logger.exception("Snowflake load failed: %s", exc)
            raise

    logger.info("ETL Pipeline completed successfully.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Smart Retail ETL Pipeline.")
    parser.add_argument(
        "--postgres",
        action="store_true",
        help="Also load cleaned data into PostgreSQL.",
    )
    parser.add_argument(
        "--snowflake",
        action="store_true",
        help="Also load cleaned data into Snowflake.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_etl(load_postgres=args.postgres, load_snowflake=args.snowflake)
