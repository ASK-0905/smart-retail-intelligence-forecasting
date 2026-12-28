"""Unit tests for inventory logic, metrics, and FastAPI endpoints."""

from fastapi.testclient import TestClient

from backend.main import app
from ml.inventory_optimizer import calculate_inventory_recommendation
from ml.metrics import safe_mape

client = TestClient(app)


def test_safe_mape_ignores_zeros():
    mape = safe_mape([0.0, 100.0, 50.0], [10.0, 90.0, 50.0])
    assert round(mape, 2) == 5.0


def test_inventory_low_stock_alert():
    rec = calculate_inventory_recommendation(
        store_nbr=1,
        product_id=1,
        current_stock=50,
        forecasted_daily_demand=20.0,
        lead_time_days=7,
        incoming_po_qty=0,
    )
    assert rec.status == "LOW_STOCK"
    assert rec.recommended_order_qty > 0


def test_inventory_overstock_alert():
    rec = calculate_inventory_recommendation(
        store_nbr=1,
        product_id=2,
        current_stock=2000,
        forecasted_daily_demand=10.0,
        lead_time_days=7,
    )
    assert rec.status == "OVERSTOCK"
    assert rec.recommended_order_qty == 0.0


def test_api_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_api_predict():
    payload = {
        "store_nbr": 1,
        "onpromotion": 2,
        "sales_lag_7": 30.0,
        "sales_rolling_mean_7": 28.0,
    }
    resp = client.post("/predict", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert "predicted_sales" in body
    assert body["predicted_sales"] >= 0


def test_api_forecast_horizon():
    resp = client.get("/forecast/1", params={"store_nbr": 1, "horizon_days": 30})
    assert resp.status_code == 200
    assert resp.json()["horizon_days"] == 30


def test_api_inventory():
    resp = client.get("/inventory", params={"limit": 5})
    assert resp.status_code == 200
    assert len(resp.json()["recommendations"]) == 5
