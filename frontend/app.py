"""Stage 12: Streamlit Business Dashboard for Smart Retail Intelligence.

Uses the clean native Streamlit interface (works in both light & dark modes)
with interactive Plotly charts, connected to the FastAPI backend via HTTP.
Run locally with:
    streamlit run frontend/app.py
"""

import os
import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Smart Retail Intelligence & Demand Forecasting",
    page_icon="📊",
    layout="wide",
)


def api_get(path: str, params: dict | None = None):
    try:
        resp = requests.get(f"{API_BASE_URL}{path}", params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        st.error(f"Could not reach API `{path}`: {exc}")
        return None


st.sidebar.title("🛒 Smart Retail AI")
page = st.sidebar.radio(
    "Navigate",
    [
        "1. Executive Overview",
        "2. Sales Analytics",
        "3. Demand Forecasting",
        "4. Inventory Management",
        "5. Model Performance",
        "6. Business Insights",
    ],
)

if page == "1. Executive Overview":
    st.title("Executive Overview")
    data = api_get("/analytics")
    if data and "total_revenue" in data:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Total Revenue", f"${data['total_revenue']:,.2f}")
        c2.metric("Total Units Sold", f"{data['total_units_sold']:,.0f}")
        c3.metric("Products", data["total_products"])
        c4.metric("Stores", data["total_stores"])
        c5.metric("Avg Daily Sales", f"{data['avg_daily_sales']:,.2f}")
    elif data:
        st.info(data.get("message", "Run Stage 2/5 ETL to populate analytics."))

elif page == "2. Sales Analytics":
    st.title("Sales Analytics")
    limit = st.slider("Number of sales rows to load", 50, 1000, 200)
    data = api_get("/sales", params={"limit": limit})
    if data and data.get("sales"):
        df = pd.DataFrame(data["sales"])
        if "family" in df.columns and "sales" in df.columns:
            fam_df = (
                df.groupby("family", as_index=False)["sales"]
                .sum()
                .sort_values("sales", ascending=False)
            )
            fig = px.bar(
                fam_df.head(10),
                x="family",
                y="sales",
                color="sales",
                color_continuous_scale="Turbo",
                title="Top Product Families (Sample)",
            )
            st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df.head(50), use_container_width=True)
    else:
        st.info("No sales data available yet. Run Stage 2/5 ETL.")

elif page == "3. Demand Forecasting":
    st.title("Demand Forecasting")
    c1, c2, c3 = st.columns(3)
    product_id = c1.number_input("Product ID", min_value=1, value=1, step=1)
    store_nbr = c2.number_input("Store Number", min_value=1, value=1, step=1)
    horizon_days = c3.selectbox("Forecast Horizon (days)", [7, 30, 90], index=1)

    if st.button("Generate Forecast", type="primary"):
        res = api_get(
            f"/forecast/{product_id}",
            params={"store_nbr": store_nbr, "horizon_days": horizon_days},
        )
        if res:
            m1, m2, m3 = st.columns(3)
            m1.metric("Predicted Daily Demand", f"{res['predicted_daily_demand']:.2f}")
            m2.metric(f"{horizon_days}-Day Total Demand", f"{res['total_forecasted_demand']:.2f}")
            m3.metric("Model Used", res["model_used"])

            days = list(range(1, horizon_days + 1))
            forecast_df = pd.DataFrame(
                {"Day": days, "Forecasted Demand": [res["predicted_daily_demand"]] * horizon_days}
            )
            fig = px.line(
                forecast_df,
                x="Day",
                y="Forecasted Demand",
                title=f"{horizon_days}-Day Demand Forecast (Product {product_id}, Store {store_nbr})",
            )
            st.plotly_chart(fig, use_container_width=True)

elif page == "4. Inventory Management":
    st.title("Inventory Management")
    limit = st.slider("Number of products", 5, 30, 10)
    data = api_get("/inventory", params={"limit": limit})
    if data and data.get("recommendations"):
        df = pd.DataFrame(data["recommendations"])
        st.dataframe(df, use_container_width=True)
        status_counts = df["status"].value_counts().reset_index()
        status_counts.columns = ["status", "count"]
        fig = px.pie(
            status_counts,
            names="status",
            values="count",
            color="status",
            color_discrete_map={
                "LOW_STOCK": "#ef4444",
                "OVERSTOCK": "#f59e0b",
                "HEALTHY": "#10b981",
            },
            title="Inventory Alert Distribution",
        )
        st.plotly_chart(fig, use_container_width=True)

elif page == "5. Model Performance":
    st.title("Model Performance Comparison")
    meta = api_get("/model-performance")
    if meta and "all_models" in meta:
        st.success(f"Selected Best Model: **{meta['best_model_name']}** (lowest RMSE)")
        rows = [{"model": name, **metrics} for name, metrics in meta["all_models"].items()]
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True)
        fig = px.bar(
            df,
            x="model",
            y="RMSE",
            color="model",
            title="Model RMSE Comparison (Lower is Better)",
        )
        st.plotly_chart(fig, use_container_width=True)
    elif meta:
        st.info(meta.get("message", "Train models in Stages 7–9 to view comparison."))

elif page == "6. Business Insights":
    st.title("Business Insights")
    st.markdown(
        """
        - **Best-selling products**: Track high-volume families to prevent stockouts during promotions.
        - **Slow-moving / Overstock items**: Flagged automatically when inventory exceeds 60 days of cover.
        - **Seasonal planning**: Use monthly and holiday indicators from Feature Engineering to ramp stock early.
        - **Store prioritization**: Rank stores using Snowflake `V_STORE_PERFORMANCE` for targeted supply allocation.
        """
    )
    data = api_get("/products")
    if data and data.get("products"):
        st.subheader("Tracked Product Families")
        st.dataframe(pd.DataFrame(data["products"]), use_container_width=True)
