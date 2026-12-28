# Smart Retail Intelligence & Demand Forecasting System

An end-to-end, industry-style retail analytics and demand forecasting platform that analyzes historical sales data, predicts future product demand (7, 30, and 90 days), and converts forecasts into inventory planning recommendations.

## 1. Business Problem & Objectives

Retailers face two costly risks:
- **Stockouts**: Running out of popular products → lost sales & unhappy customers.
- **Overstock**: Holding too much slow-moving inventory → tied-up capital & waste.

This platform answers:
1. What is the forecasted demand for a product over the next **7, 30, and 90 days**?
2. Which products are selling the most / declining?
3. Which products need reordering (**LOW_STOCK**) or have excess stock (**OVERSTOCK**)?
4. What are the **monthly and yearly sales trends** and **store performance rankings**?
5. Which ML or Deep Learning model forecasts demand most accurately?

## 2. Technology Stack

| Layer | Technologies |
|---|---|
| **Data Processing & EDA** | Python, NumPy, Pandas, Matplotlib, Seaborn, Jupyter |
| **Operational DB (OLTP)** | PostgreSQL, SQL, SQLAlchemy |
| **Cloud Data Warehouse (OLAP)** | Snowflake, Snowflake Python Connector, `COPY INTO` |
| **ETL Pipeline** | Python CLI (`--postgres`, `--snowflake`), logging, validation |
| **Machine Learning** | Scikit-learn (Linear Regression, Random Forest), XGBoost |
| **Deep Learning** | TensorFlow / Keras (LSTM) |
| **Backend API** | FastAPI, Pydantic, Uvicorn |
| **Frontend Dashboard** | Streamlit, Plotly |
| **Testing & DevOps** | Pytest, Flake8, Git, GitHub Actions CI/CD, Docker, Docker Compose |

## 3. System Architecture

```text
Kaggle CSVs (data/raw)
        │
        ▼
Pandas + NumPy Cleaning & Validation (scripts/etl_pipeline.py)
        ├──► PostgreSQL (Operational OLTP DB)
        └──► Snowflake  (Analytical Cloud DW — RAW + ANALYTICS)
        │
        ▼
Leak-Free Feature Engineering (preprocessing/feature_engineering.py)
        │
        ├──► ML Models: Linear Regression, Random Forest, XGBoost (ml/train_models.py)
        └──► Deep Learning: LSTM (deep_learning/lstm_model.py)
        │
        ▼
Chronological Model Evaluation & Selection (ml/evaluate_and_select.py)
        │
        ▼
Inventory Optimization (ml/inventory_optimizer.py)
        │
        ▼
FastAPI Backend (backend/main.py :8000) ◄──► Streamlit Dashboard (frontend/app.py :8501)
```

## 4. API Endpoints (Swagger at `/docs`)

- `GET /health` — Health check
- `GET /products` — List product families
- `GET /sales?limit=100` — Sample historical sales records
- `GET /analytics` — High-level sales KPIs
- `POST /predict` — Predict demand from custom feature payload
- `GET /forecast/{product_id}?store_nbr=1&horizon_days=30` — 7 / 30 / 90-day demand forecast
- `GET /inventory?limit=10` — Reorder points, safety stock & stock alerts
- `GET /model-performance` — Comparison metrics (`MAE`, `RMSE`, `MAPE`) of trained models

## 5. Inventory Optimization Logic

- **Reorder Point (ROP)** = `(Forecasted Daily Demand × Lead Time Days) + Safety Stock`
- **Inventory Position** = `Current Stock + Incoming Purchase Orders`
- **Status Alerts**: `LOW_STOCK` (reorder now), `OVERSTOCK` (>60 days cover), `HEALTHY`.

## 6. Running the Project

### Local (Docker Compose — Recommended)
```powershell
copy .env.example .env
docker compose up --build
```
- **API Docs**: `http://localhost:8000/docs`
- **Dashboard**: `http://localhost:8501`

### Running Tests
```powershell
pytest -v
```

## 7. Progress Checklist

- [x] Stage 1: Project Initialization
- [x] Stage 2: Data Collection & EDA
- [x] Stage 3: SQL & PostgreSQL
- [x] Stage 4: Snowflake Data Warehouse
- [x] Stage 5: ETL Pipeline
- [x] Stage 6: Feature Engineering
- [x] Stage 7: Machine Learning
- [x] Stage 8: Deep Learning (LSTM)
- [x] Stage 9: Model Evaluation & Selection
- [x] Stage 10: Inventory Optimization
- [x] Stage 11: FastAPI Backend
- [x] Stage 12: Streamlit Frontend
- [x] Stage 13: Git & GitHub
- [x] Stage 14: Testing & CI/CD
- [x] Stage 15: Docker & Deployment
- [x] Stage 16: Final Documentation & Interview Prep

## 8. Future Enhancements

- Add automated **hyperparameter tuning** (Optuna / GridSearchCV) and **MLflow** experiment tracking.
- Add **scheduled Airflow / Prefect** orchestration for daily ETL retraining.
- Add **user authentication** (JWT/OAuth2) to the FastAPI backend.
- Add **unit price data** so dollar revenue and profit margin can be tracked alongside unit sales.
