"""Dropout-risk prediction service.

Loads the trained, calibrated model artifact and computes probabilities from
pre-cutoff features. Probabilities are always produced by the model, never by
an LLM. SHAP-based factor explanations are precomputed at training time and
joined by enrollment id; if missing, the model probability is still returned.
"""

from __future__ import annotations

from functools import lru_cache
import json
from typing import Any

import joblib
import pandas as pd

from app.core.config import settings
from app.core.serialization import records, scalar


class ModelUnavailable(RuntimeError):
    pass


@lru_cache(maxsize=4)
def _load_bundle() -> dict[str, Any]:
    path = settings.model_dir / "dropout_risk_model.joblib"
    if not path.exists():
        raise ModelUnavailable(
            "Dropout-risk model not found. Run: python -m ml.training.train"
        )
    return joblib.load(path)


@lru_cache(maxsize=4)
def _load_explanations() -> pd.DataFrame:
    path = settings.gold_dir / "student_risk_explanations.parquet"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_parquet(path)


@lru_cache(maxsize=4)
def _load_features() -> pd.DataFrame:
    path = settings.gold_dir / "student_early_features.parquet"
    if not path.exists():
        raise ModelUnavailable(
            "Feature table not found. Run: python -m ml.features.build_features"
        )
    return pd.read_parquet(path)


class PredictionService:
    """Serves model predictions with explanations and version metadata."""

    @property
    def available(self) -> bool:
        try:
            _load_bundle()
            _load_features()
            return True
        except Exception:
            return False

    def metadata(self) -> dict[str, Any]:
        return _load_bundle()["metadata"]

    def predict_enrollment(self, enrollment_id: str) -> dict[str, Any] | None:
        features = _load_features()
        row = features[features["enrollment_id"] == enrollment_id]
        if row.empty:
            return None
        bundle = _load_bundle()
        model = bundle["model"]
        columns = bundle["feature_columns"]
        probability = float(model.predict_proba(row[columns])[0, 1])
        threshold = float(bundle["threshold"])
        result: dict[str, Any] = {
            "enrollment_id": enrollment_id,
            "student_id": int(row.iloc[0]["id_student"]),
            "module": row.iloc[0]["code_module"],
            "presentation": row.iloc[0]["code_presentation"],
            "probability_withdrawn": round(probability, 4),
            "risk_band": "high" if probability >= 0.6 else "medium" if probability >= 0.35 else "low",
            "decision_threshold": round(threshold, 4),
            "prediction": "withdrawn_risk" if probability >= threshold else "not_withdrawn_risk",
            "model_version": bundle["metadata"]["model_version"],
            "model_type": bundle["metadata"]["selected_model"],
            "cutoff_day": bundle["metadata"]["cutoff_day"],
            "source": "trained_ml_model",
            "caveat": (
                "Statistical risk estimate for decision support only; not a "
                "judgment about an individual student."
            ),
        }
        explanations = _load_explanations()
        if not explanations.empty:
            match = explanations[explanations["enrollment_id"] == enrollment_id]
            if not match.empty:
                result["top_factors"] = json.loads(match.iloc[0]["top_factors"])
                result["explanation_source"] = "shap"
        return result

    def predict_student(self, student_id: int) -> list[dict[str, Any]]:
        features = _load_features()
        ids = features[features["id_student"] == student_id]["enrollment_id"].tolist()
        return [p for p in (self.predict_enrollment(i) for i in ids) if p]

    def highest_risk(self, limit: int = 10) -> list[dict[str, Any]]:
        explanations = _load_explanations()
        if explanations.empty:
            features = _load_features().sort_values(
                "early_clicks_total", ascending=True
            ).head(limit)
            return [
                {
                    "enrollment_id": row.enrollment_id,
                    "student_id": int(row.id_student),
                    "probability_withdrawn": None,
                    "risk_band": "unknown",
                    "note": "Explanation table missing; ranked by lowest early engagement.",
                }
                for row in features.itertuples()
            ]
        top = explanations.sort_values("predicted_probability", ascending=False).head(limit)
        return [
            {
                "enrollment_id": row.enrollment_id,
                "student_id": int(row.id_student),
                "module": row.code_module,
                "presentation": row.code_presentation,
                "probability_withdrawn": round(float(row.predicted_probability), 4),
                "risk_band": row.risk_band,
                "top_factors": json.loads(row.top_factors),
            }
            for row in top.itertuples()
        ]

    def summary(self) -> dict[str, Any]:
        explanations = _load_explanations()
        metadata = self.metadata()
        holdout = metadata.get("holdout_metrics", {})
        result: dict[str, Any] = {
            "model_version": metadata["model_version"],
            "model_type": metadata["selected_model"],
            "cutoff_day": metadata["cutoff_day"],
            "trained_at": metadata["trained_at"],
            "holdout": {
                key: holdout.get(key)
                for key in ["roc_auc", "pr_auc", "precision", "recall", "f1", "brier"]
            },
            "calibration": metadata.get("calibration"),
            "risk_bands": metadata.get("risk_bands"),
            "feature_count": len(metadata["feature_columns"]),
            "validation": "5-fold GroupKFold by student + temporal holdout (2014J)",
        }
        if not explanations.empty:
            result["risk_distribution"] = {
                str(k): int(v)
                for k, v in explanations["risk_band"].value_counts().items()
            }
            result["scored_enrollments"] = int(len(explanations))
        return result

    def scored_students(self, limit: int = 20, risk_band: str | None = None) -> list[dict[str, Any]]:
        explanations = _load_explanations()
        if explanations.empty:
            return []
        frame = explanations
        if risk_band:
            frame = frame[frame["risk_band"] == risk_band]
        frame = frame.sort_values("predicted_probability", ascending=False).head(limit)
        return records(frame)
