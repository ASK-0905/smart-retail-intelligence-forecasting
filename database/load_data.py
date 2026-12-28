"""Load cleaned CSV datasets from data/processed/ into PostgreSQL.

Creates the normalized schema from `database/schema.sql` if it does not
already exist, then populates stores, products, holidays, transactions,
sales, and starter inventory records.
"""

import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from config import BASE_DIR, PROCESSED_DATA_DIR
from database.db_connection import get_engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def apply_schema(engine: Engine, schema_path: Path | None = None) -> None:
    """Execute DDL statements in schema.sql."""
    path = schema_path or (BASE_DIR / "database" / "schema.sql")
    sql = path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(sql))
    logger.info("Applied PostgreSQL schema from %s", path)


def load_stores(engine: Engine, processed_dir: Path) -> None:
    path = processed_dir / "stores_cleaned.csv"
    if not path.exists():
        logger.warning("Skipping stores: %s not found.", path)
        return
    df = pd.read_csv(path).rename(columns={"type": "store_type"})
    df.to_sql("stores", engine, if_exists="append", index=False, method="multi")
    logger.info("Loaded %d stores.", len(df))


def load_products(engine: Engine, processed_dir: Path) -> pd.DataFrame:
    path = processed_dir / "sales_cleaned.csv"
    if not path.exists():
        logger.warning("Skipping products: %s not found.", path)
        return pd.DataFrame()
    families = pd.read_csv(path, usecols=["family"])["family"].drop_duplicates().sort_values()
    prod_df = pd.DataFrame({"family": families})
    prod_df.to_sql("products", engine, if_exists="append", index=False, method="multi")
    logger.info("Loaded %d products.", len(prod_df))
    return pd.read_sql("SELECT product_id, family FROM products", engine)


def load_holidays(engine: Engine, processed_dir: Path) -> None:
    path = processed_dir / "holidays_cleaned.csv"
    if not path.exists():
        logger.warning("Skipping holidays: %s not found.", path)
        return
    df = pd.read_csv(path).rename(columns={"type": "holiday_type"})
    df.to_sql("holidays", engine, if_exists="append", index=False, method="multi")
    logger.info("Loaded %d holidays.", len(df))


def load_transactions(engine: Engine, processed_dir: Path) -> None:
    path = processed_dir / "transactions_cleaned.csv"
    if not path.exists():
        logger.warning("Skipping transactions: %s not found.", path)
        return
    df = pd.read_csv(path)
    df.to_sql("transactions", engine, if_exists="append", index=False, chunksize=10000)
    logger.info("Loaded %d transactions.", len(df))


def load_sales_sample(
    engine: Engine,
    processed_dir: Path,
    products_map: pd.DataFrame,
    max_rows: int = 200_000,
) -> None:
    """Load sales records (capped by max_rows for fast local learning)."""
    path = processed_dir / "sales_cleaned.csv"
    if not path.exists() or products_map.empty:
        logger.warning("Skipping sales load (missing file or products map).")
        return

    df = pd.read_csv(path, nrows=max_rows)
    df = df.merge(products_map, on="family", how="left")
    df = df.rename(columns={"id": "sale_id"})
    df = df[["sale_id", "date", "store_nbr", "product_id", "sales", "onpromotion"]]
    df.to_sql("sales", engine, if_exists="append", index=False, chunksize=10000)
    logger.info("Loaded %d sales records.", len(df))


def run_load(processed_dir: Path = PROCESSED_DATA_DIR) -> None:
    engine = get_engine()
    apply_schema(engine)
    load_stores(engine, processed_dir)
    products_map = load_products(engine, processed_dir)
    load_holidays(engine, processed_dir)
    load_transactions(engine, processed_dir)
    load_sales_sample(engine, processed_dir, products_map)
    logger.info("Stage 3 PostgreSQL load complete.")


if __name__ == "__main__":
    run_load()
