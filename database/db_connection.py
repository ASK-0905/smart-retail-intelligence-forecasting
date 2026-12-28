"""SQLAlchemy connection manager for PostgreSQL."""

import logging
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from config import settings

logger = logging.getLogger(__name__)


def get_engine() -> Engine:
    """Create and return a SQLAlchemy Engine connected to PostgreSQL."""
    if not settings.POSTGRES_PASSWORD:
        logger.warning(
            "POSTGRES_PASSWORD is empty. Ensure your .env file is configured."
        )
    return create_engine(settings.postgres_url, pool_pre_ping=True)


def test_connection() -> bool:
    """Verify PostgreSQL connectivity with a simple SELECT 1."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("PostgreSQL connection successful.")
        return True
    except Exception as exc:
        logger.error("PostgreSQL connection failed: %s", exc)
        return False


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_connection()
