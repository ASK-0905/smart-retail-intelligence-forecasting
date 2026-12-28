"""Stage 7: Train, evaluate, and save Linear Regression, Random Forest, and XGBoost.

Uses a chronological train/validation split (last 30 days as validation)
to mirror real-world future demand forecasting and prevent data leakage.
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from xgboost import XGBRegressor

from config import MODELS_DIR, PROCESSED_DATA_DIR
from ml.metrics import evaluate_predictions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

FEATURE_COLS = [
    "store_nbr",
    "onpromotion",
    "day",
    "week",
    "month",
    "year",
    "day_of_week",
    "is_weekend",
    "is_holiday",
    "sales_lag_7",
    "sales_lag_14",
    "sales_lag_30",
    "sales_rolling_mean_7",
    "sales_rolling_mean_30",
]
TARGET_COL = "sales"


def chronological_split(
    df: pd.DataFrame,
    val_days: int = 30,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split DataFrame chronologically using the last `val_days` as validation."""
    df = df.sort_values("date").copy()
    cutoff = df["date"].max() - pd.Timedelta(days=val_days)
    train_df = df[df["date"] <= cutoff].copy()
    val_df = df[df["date"] > cutoff].copy()
    logger.info(
        "Chronological split | cutoff=%s | train=%d rows | val=%d rows",
        cutoff.date(),
        len(train_df),
        len(val_df),
    )
    return train_df, val_df


def train_and_evaluate(
    features_path: Path = PROCESSED_DATA_DIR / "features.csv",
    models_dir: Path = MODELS_DIR,
    max_rows: Optional[int] = 250_000,
) -> dict[str, Any]:
    """Train all 3 ML models, evaluate on validation split, and save artifacts."""
    if not features_path.exists():
        raise FileNotFoundError(
            f"{features_path} not found. Run `python -m preprocessing.feature_engineering` first."
        )

    models_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(features_path, parse_dates=["date"])
    if max_rows and len(df) > max_rows:
        df = df.sort_values("date").tail(max_rows).reset_index(drop=True)

    available_features = [c for c in FEATURE_COLS if c in df.columns]
    train_df, val_df = chronological_split(df, val_days=30)

    X_train, y_train = train_df[available_features], train_df[TARGET_COL].to_numpy()
    X_val, y_val = val_df[available_features], val_df[TARGET_COL].to_numpy()

    candidates = {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(
            n_estimators=100,
            max_depth=12,
            random_state=42,
            n_jobs=-1,
        ),
        "xgboost": XGBRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            n_jobs=-1,
        ),
    }

    results: dict[str, Any] = {}

    for name, model in candidates.items():
        logger.info("Training %s ...", name)
        model.fit(X_train, y_train)
        preds = np.clip(model.predict(X_val), a_min=0.0, a_max=None)
        metrics = evaluate_predictions(y_val, preds)
        logger.info("%s metrics: %s", name, metrics)

        model_path = models_dir / f"{name}.joblib"
        joblib.dump(model, model_path)
        results[name] = {
            "metrics": metrics,
            "model_path": str(model_path),
            "features": available_features,
        }

    report_path = models_dir / "ml_comparison.json"
    report_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    logger.info("Saved ML comparison report to %s", report_path)
    return results


if __name__ == "__main__":
    train_and_evaluate()
