"""Business logic and data/model loading services for FastAPI."""

import json
import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from config import MODELS_DIR, PROCESSED_DATA_DIR
from ml.inventory_optimizer import calculate_inventory_recommendation

logger = logging.getLogger(__name__)


def load_best_model_metadata(models_dir: Path = MODELS_DIR) -> dict[str, Any]:
    meta_path = models_dir / "best_model_metadata.json"
    if not meta_path.exists():
        return {}
    return json.loads(meta_path.read_text(encoding="utf-8"))


def predict_demand(features: dict[str, Any], models_dir: Path = MODELS_DIR) -> tuple[float, str]:
    """Predict demand using the best saved joblib ML model."""
    meta = load_best_model_metadata(models_dir)
    if meta and meta.get("model_path", "").endswith(".joblib"):
        model_path = Path(meta["model_path"])
        if model_path.exists():
            model = joblib.load(model_path)
            cols = [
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
            X = pd.DataFrame([{c: features[c] for c in cols}])
            pred = float(np.clip(model.predict(X)[0], a_min=0.0, a_max=None))
            return round(pred, 2), meta["best_model_name"]

    # Fallback: try xgboost directly if metadata not yet generated
    xgb_path = models_dir / "xgboost.joblib"
    if xgb_path.exists():
        model = joblib.load(xgb_path)
        X = pd.DataFrame([features])
        pred = float(np.clip(model.predict(X)[0], a_min=0.0, a_max=None))
        return round(pred, 2), "xgboost"

    # Transparent rolling-mean baseline when no model artifact is present yet
    baseline = float(features.get("sales_rolling_mean_7") or features.get("sales_lag_7") or 0.0)
    return round(baseline, 2), "baseline_rolling_mean_7"


def get_products_list(processed_dir: Path = PROCESSED_DATA_DIR) -> list[dict[str, Any]]:
    sales_path = processed_dir / "sales_cleaned.csv"
    if not sales_path.exists():
        return []
    families = pd.read_csv(sales_path, usecols=["family"])["family"].drop_duplicates().sort_values()
    return [{"product_id": idx + 1, "family": fam} for idx, fam in enumerate(families)]


def get_sales_summary(limit: int = 100, processed_dir: Path = PROCESSED_DATA_DIR) -> list[dict[str, Any]]:
    sales_path = processed_dir / "sales_cleaned.csv"
    if not sales_path.exists():
        return []
    df = pd.read_csv(sales_path, nrows=limit)
    return df.to_dict(orient="records")


def get_analytics_overview(processed_dir: Path = PROCESSED_DATA_DIR) -> dict[str, Any]:
    sales_path = processed_dir / "sales_cleaned.csv"
    if not sales_path.exists():
        return {"message": "No processed sales data found yet. Run Stage 2/5 ETL."}
    df = pd.read_csv(sales_path, usecols=["date", "store_nbr", "family", "sales"])
    daily = df.groupby("date")["sales"].sum()
    return {
        "total_revenue": round(float(df["sales"].sum()), 2),
        "total_units_sold": round(float(df["sales"].sum()), 2),
        "total_products": int(df["family"].nunique()),
        "total_stores": int(df["store_nbr"].nunique()),
        "avg_daily_sales": round(float(daily.mean()), 2),
    }


def get_inventory_recommendations(limit: int = 10) -> list[dict[str, Any]]:
    """Return sample inventory recommendations using the Stage 10 optimizer."""
    items = []
    for pid in range(1, limit + 1):
        rec = calculate_inventory_recommendation(
            store_nbr=1,
            product_id=pid,
            current_stock=100 + pid * 15,
            forecasted_daily_demand=20.0 + pid * 2.5,
            lead_time_days=7,
            incoming_po_qty=20.0,
        )
        items.append(rec.to_dict())
    return items
