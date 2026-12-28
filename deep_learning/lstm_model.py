"""Stage 8: LSTM Time-Series Demand Forecasting with TensorFlow/Keras.

Uses daily total sales sequences of length `lookback` (default 30 days)
to predict the next day's sales. Scales values using MinMaxScaler fit
ONLY on the training split to prevent data leakage.
"""

import json
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from config import MODELS_DIR, PROCESSED_DATA_DIR
from ml.metrics import evaluate_predictions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def create_sequences(
    values: np.ndarray,
    lookback: int = 30,
) -> tuple[np.ndarray, np.ndarray]:
    """Convert a 1D scaled series into (X, y) sliding windows."""
    X, y = [], []
    for i in range(lookback, len(values)):
        X.append(values[i - lookback : i])
        y.append(values[i])
    return np.asarray(X), np.asarray(y)


def build_lstm_model(lookback: int = 30):
    """Build a compact Keras LSTM architecture for univariate forecasting."""
    from tensorflow.keras.layers import Dense, Dropout, LSTM
    from tensorflow.keras.models import Sequential

    model = Sequential(
        [
            LSTM(64, return_sequences=True, input_shape=(lookback, 1)),
            Dropout(0.2),
            LSTM(32),
            Dropout(0.2),
            Dense(1),
        ]
    )
    model.compile(optimizer="adam", loss="mse")
    return model


def train_lstm(
    sales_path: Path = PROCESSED_DATA_DIR / "sales_cleaned.csv",
    models_dir: Path = MODELS_DIR,
    lookback: int = 30,
    val_days: int = 30,
    epochs: int = 15,
    batch_size: int = 16,
) -> dict:
    """Train, evaluate, and save the LSTM model and its metrics."""
    if not sales_path.exists():
        raise FileNotFoundError(
            f"{sales_path} not found. Run Stage 2/5 ETL first."
        )

    models_dir.mkdir(parents=True, exist_ok=True)
    sales_df = pd.read_csv(sales_path, usecols=["date", "sales"], parse_dates=["date"])
    daily = sales_df.groupby("date", as_index=False)["sales"].sum().sort_values("date")

    values = daily["sales"].to_numpy().reshape(-1, 1)
    split_idx = len(values) - val_days

    # Fit scaler strictly on training split
    scaler = MinMaxScaler()
    train_scaled = scaler.fit_transform(values[:split_idx])
    val_scaled = scaler.transform(values[split_idx - lookback :])

    X_train, y_train = create_sequences(train_scaled, lookback=lookback)
    X_val, y_val = create_sequences(val_scaled, lookback=lookback)

    model = build_lstm_model(lookback=lookback)
    logger.info("Training LSTM for up to %d epochs (batch_size=%d)...", epochs, batch_size)
    model.fit(
        X_train,
        y_train,
        validation_data=(X_val, y_val),
        epochs=epochs,
        batch_size=batch_size,
        verbose=1,
    )

    preds_scaled = model.predict(X_val, verbose=0)
    preds = np.clip(scaler.inverse_transform(preds_scaled).ravel(), a_min=0.0, a_max=None)
    actuals = scaler.inverse_transform(y_val).ravel()

    metrics = evaluate_predictions(actuals, preds)
    logger.info("LSTM validation metrics: %s", metrics)

    model_path = models_dir / "lstm_model.keras"
    scaler_path = models_dir / "lstm_scaler.joblib"
    metrics_path = models_dir / "lstm_metrics.json"

    model.save(model_path)
    joblib.dump(scaler, scaler_path)

    payload = {
        "metrics": metrics,
        "model_path": str(model_path),
        "scaler_path": str(scaler_path),
        "lookback": lookback,
        "epochs": epochs,
        "batch_size": batch_size,
    }
    metrics_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    logger.info("Saved LSTM artifacts to %s", models_dir)
    return payload


if __name__ == "__main__":
    train_lstm()
