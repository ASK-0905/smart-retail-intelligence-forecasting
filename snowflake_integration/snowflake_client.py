"""Snowflake Python Connector helper for loading data into Snowflake."""

import logging
from pathlib import Path

import snowflake_integration.connector

from config import PROCESSED_DATA_DIR, settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def get_connection():
    """Create and return a Snowflake connection using .env settings."""
    return snowflake_integration.connector.connect(
        account=settings.SNOWFLAKE_ACCOUNT,
        user=settings.SNOWFLAKE_USER,
        password=settings.SNOWFLAKE_PASSWORD,
        warehouse=settings.SNOWFLAKE_WAREHOUSE,
        database=settings.SNOWFLAKE_DATABASE,
        schema=settings.SNOWFLAKE_SCHEMA,
        role=settings.SNOWFLAKE_ROLE,
    )


def test_connection() -> bool:
    """Verify Snowflake connectivity and log active context."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_DATABASE()"
                )
                row = cur.fetchone()
                logger.info("Connected to Snowflake: %s", row)
        return True
    except Exception as exc:
        logger.error("Snowflake connection failed: %s", exc)
        return False


def load_csv_via_copy_into(csv_path: Path, target_table: str) -> None:
    """Upload a local CSV to RETAIL_STAGE using PUT, then COPY INTO target_table."""
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    stage_file_uri = f"file://{csv_path.resolve().as_posix()}"

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("USE SCHEMA RETAIL_DW.RAW")
            logger.info("Uploading %s to @RETAIL_STAGE ...", csv_path.name)
            cur.execute(f"PUT '{stage_file_uri}' @RETAIL_STAGE AUTO_COMPRESS=TRUE OVERWRITE=TRUE")

            logger.info("Running COPY INTO %s ...", target_table)
            cur.execute(
                f"""
                COPY INTO {target_table}
                FROM @RETAIL_STAGE/{csv_path.name}.gz
                FILE_FORMAT = (FORMAT_NAME = 'RETAIL_CSV_FORMAT')
                ON_ERROR = 'CONTINUE'
                """
            )
            logger.info("COPY INTO result: %s", cur.fetchall())


if __name__ == "__main__":
    if test_connection():
        stores_csv = PROCESSED_DATA_DIR / "stores_cleaned.csv"
        if stores_csv.exists():
            load_csv_via_copy_into(stores_csv, "RAW.STORES")
