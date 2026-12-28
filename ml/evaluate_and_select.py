"""Stage 9: Compare ML & LSTM models and select the best one.

Reads real validation metrics produced by Stage 7 (`ml_comparison.json`)
and Stage 8 (`lstm_metrics.json`). Selects the model with the lowest RMSE
and writes `models/best_model_metadata.json`.
"""

import json
import logging
from pathlib import Path
from typing import Any

from config import MODELS_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def compare_and_select(models_dir: Path = MODELS_DIR) -> dict[str, Any]:
    """Load saved evaluation reports, compare by RMSE, and persist the winner."""
    comparison: dict[str, Any] = {}

    ml_report = models_dir / "ml_comparison.json"
    if ml_report.exists():
        comparison.update(json.loads(ml_report.read_text(encoding="utf-8")))
    else:
        logger.warning("Missing %s — run Stage 7 (`python -m ml.train_models`).", ml_report)

    lstm_report = models_dir / "lstm_metrics.json"
    if lstm_report.exists():
        comparison["lstm"] = json.loads(lstm_report.read_text(encoding="utf-8"))
    else:
        logger.warning("Missing %s — run Stage 8 (`python -m deep_learning.lstm_model`).", lstm_report)

    if not comparison:
        raise FileNotFoundError(
            f"No model evaluation reports found in {models_dir}. Train models first."
        )

    logger.info("=== Model Comparison (lower is better) ===")
    for name, info in comparison.items():
        m = info["metrics"]
        logger.info("  %-20s | MAE: %s | RMSE: %s | MAPE: %s%%", name, m["MAE"], m["RMSE"], m["MAPE"])

    best_name = min(comparison, key=lambda k: comparison[k]["metrics"]["RMSE"])
    best_metadata = {
        "best_model_name": best_name,
        "selection_metric": "RMSE",
        "metrics": comparison[best_name]["metrics"],
        "model_path": comparison[best_name]["model_path"],
        "all_models": {k: v["metrics"] for k, v in comparison.items()},
    }

    output_path = models_dir / "best_model_metadata.json"
    output_path.write_text(json.dumps(best_metadata, indent=2), encoding="utf-8")
    logger.info("Selected best model: %s (RMSE=%s)", best_name, best_metadata["metrics"]["RMSE"])
    logger.info("Saved selection metadata to %s", output_path)
    return best_metadata


if __name__ == "__main__":
    compare_and_select()
