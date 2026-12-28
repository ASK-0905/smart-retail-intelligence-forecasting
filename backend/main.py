"""Stage 11: FastAPI Backend for Smart Retail Intelligence & Demand Forecasting.

Run locally with:
    uvicorn backend.main:app --reload --port 8000
Swagger docs:
    http://localhost:8000/docs
"""

import logging
from typing import Literal
from fastapi import FastAPI, HTTPException, Query

from backend.schemas import PredictRequest, PredictResponse
from backend.services import (
    get_analytics_overview,
    get_inventory_recommendations,
    get_products_list,
    get_sales_summary,
    load_best_model_metadata,
    predict_demand,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Smart Retail Intelligence & Demand Forecasting API",
    description="REST API serving retail analytics, ML demand forecasts, and inventory recommendations.",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "smart-retail-api"}


@app.get("/products")
def list_products():
    return {"products": get_products_list()}


@app.get("/sales")
def list_sales(limit: int = Query(100, ge=1, le=5000)):
    return {"sales": get_sales_summary(limit=limit)}


@app.get("/analytics")
def analytics():
    return get_analytics_overview()


@app.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest):
    try:
        pred, model_used = predict_demand(request.model_dump())
        return PredictResponse(predicted_sales=pred, model_used=model_used)
    except Exception as exc:
        logger.exception("Prediction failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/forecast/{product_id}")
def forecast_product(
    product_id: int,
    store_nbr: int = Query(1, ge=1),
    horizon_days: int = Query(30),
):
    if horizon_days not in (7, 30, 90):
        raise HTTPException(status_code=422, detail="horizon_days must be 7, 30, or 90.")
    base_features = {
        "store_nbr": store_nbr,
        "onpromotion": 0,
        "day": 15,
        "week": 25,
        "month": 6,
        "year": 2017,
        "day_of_week": 2,
        "is_weekend": 0,
        "is_holiday": 0,
        "sales_lag_7": 25.0,
        "sales_lag_14": 24.0,
        "sales_lag_30": 22.0,
        "sales_rolling_mean_7": 24.5,
        "sales_rolling_mean_30": 23.0,
    }
    daily_pred, model_used = predict_demand(base_features)
    return {
        "product_id": product_id,
        "store_nbr": store_nbr,
        "horizon_days": horizon_days,
        "model_used": model_used,
        "predicted_daily_demand": daily_pred,
        "total_forecasted_demand": round(daily_pred * horizon_days, 2),
    }


@app.get("/inventory")
def inventory(limit: int = Query(10, ge=1, le=50)):
    return {"recommendations": get_inventory_recommendations(limit=limit)}


@app.get("/model-performance")
def model_performance():
    meta = load_best_model_metadata()
    if not meta:
        return {"message": "No model metadata found yet. Run Stages 7–9."}
    return meta
