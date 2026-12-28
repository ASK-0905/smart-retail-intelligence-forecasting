"""Exploratory Data Analysis (EDA) script for Stage 2.

Generates summary statistics and saves Matplotlib/Seaborn charts to
`data/processed/charts/`.
"""

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from config import PROCESSED_DATA_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

sns.set_theme(style="whitegrid")


def generate_eda_charts(processed_dir: Path = PROCESSED_DATA_DIR) -> None:
    """Create and save core business EDA charts from cleaned datasets."""
    sales_path = processed_dir / "sales_cleaned.csv"
    stores_path = processed_dir / "stores_cleaned.csv"
    charts_dir = processed_dir / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    if not sales_path.exists():
        raise FileNotFoundError(
            f"{sales_path} not found. Run `python -m preprocessing.data_loader` first."
        )

    sales = pd.read_csv(sales_path, parse_dates=["date"])
    sales["year"] = sales["date"].dt.year
    sales["month"] = sales["date"].dt.month
    sales["day_of_week"] = sales["date"].dt.day_name()

    # NumPy statistical summary
    sales_values = sales["sales"].to_numpy()
    logger.info("Sales NumPy Summary:")
    logger.info("  Mean: %.2f | Median: %.2f | Std: %.2f | Min: %.2f | Max: %.2f",
                np.mean(sales_values), np.median(sales_values),
                np.std(sales_values), np.min(sales_values), np.max(sales_values))

    # 1. Daily total sales trend
    daily_sales = sales.groupby("date", as_index=False)["sales"].sum()
    plt.figure(figsize=(12, 4))
    plt.plot(daily_sales["date"], daily_sales["sales"], linewidth=0.8, color="#1f77b4")
    plt.title("Total Daily Sales Over Time")
    plt.xlabel("Date")
    plt.ylabel("Total Sales")
    plt.tight_layout()
    plt.savefig(charts_dir / "01_daily_sales_trend.png", dpi=150)
    plt.close()

    # 2. Top 10 product families by total sales
    top_families = (
        sales.groupby("family")["sales"].sum().sort_values(ascending=False).head(10)
    )
    plt.figure(figsize=(10, 5))
    sns.barplot(x=top_families.values, y=top_families.index, palette="viridis")
    plt.title("Top 10 Product Families by Total Sales")
    plt.xlabel("Total Sales")
    plt.ylabel("Product Family")
    plt.tight_layout()
    plt.savefig(charts_dir / "02_top10_product_families.png", dpi=150)
    plt.close()

    # 3. Top 10 stores by total sales
    top_stores = (
        sales.groupby("store_nbr")["sales"].sum().sort_values(ascending=False).head(10)
    )
    plt.figure(figsize=(10, 5))
    sns.barplot(x=top_stores.index.astype(str), y=top_stores.values, palette="Blues_d")
    plt.title("Top 10 Stores by Total Sales")
    plt.xlabel("Store Number")
    plt.ylabel("Total Sales")
    plt.tight_layout()
    plt.savefig(charts_dir / "03_top10_stores.png", dpi=150)
    plt.close()

    # 4. Monthly seasonality
    monthly_sales = sales.groupby(["year", "month"], as_index=False)["sales"].sum()
    plt.figure(figsize=(10, 5))
    sns.lineplot(data=monthly_sales, x="month", y="sales", hue="year", marker="o")
    plt.title("Monthly Sales Seasonality by Year")
    plt.xlabel("Month")
    plt.ylabel("Total Sales")
    plt.xticks(range(1, 13))
    plt.tight_layout()
    plt.savefig(charts_dir / "04_monthly_seasonality.png", dpi=150)
    plt.close()

    # 5. Correlation heatmap (if stores available)
    if stores_path.exists():
        stores = pd.read_csv(stores_path)
        merged = sales.merge(stores, on="store_nbr", how="left")
        numeric_cols = merged[["sales", "onpromotion", "store_nbr", "cluster", "year", "month"]]
        plt.figure(figsize=(7, 5))
        sns.heatmap(numeric_cols.corr(), annot=True, cmap="coolwarm", fmt=".2f")
        plt.title("Correlation Heatmap (Numeric Features)")
        plt.tight_layout()
        plt.savefig(charts_dir / "05_correlation_heatmap.png", dpi=150)
        plt.close()

    logger.info("All EDA charts saved to: %s", charts_dir)


if __name__ == "__main__":
    generate_eda_charts()
