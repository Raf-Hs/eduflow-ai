"""ML artifact, leakage and prediction-schema tests."""

from __future__ import annotations

import joblib
import pandas as pd
from ml.features.build_features import feature_columns_from

from app.core.config import settings
from app.services.prediction import PredictionService
from tests.conftest import requires_data, requires_model

FORBIDDEN = {"final_result", "withdrawn", "date_unregistration", "score"}
PROTECTED = {"gender", "disability", "imd_band", "age_band", "region", "highest_education"}


@requires_data
def test_feature_table_has_no_leakage():
    frame = pd.read_parquet(settings.gold_dir / "student_early_features.parquet")
    columns = set(feature_columns_from(frame))
    assert not columns & FORBIDDEN
    assert not columns & PROTECTED
    assert frame["cutoff_day"].eq(60).all()
    assert frame["withdrawn"].isin([0, 1]).all()
    assert 0.25 < frame["withdrawn"].mean() < 0.35
    assert frame["enrollment_id"].is_unique
    assert frame["split"].isin(["train", "test"]).all()
    assert set(frame.loc[frame["split"] == "test", "code_presentation"]) == {"2014J"}


@requires_data
@requires_model
def test_model_artifact_contract():
    bundle = joblib.load(settings.model_dir / "dropout_risk_model.joblib")
    for key in ("model", "base_model", "feature_columns", "threshold", "metadata"):
        assert key in bundle
    assert 0 < bundle["threshold"] < 1
    metadata = bundle["metadata"]
    assert metadata["cutoff_day"] == 60
    assert metadata["target"] == "withdrawn"
    assert metadata["holdout_metrics"]["roc_auc"] > 0.7
    assert metadata["holdout_metrics"]["pr_auc"] > 0.5
    assert metadata["dataset_sha256"]


@requires_data
@requires_model
def test_prediction_service_schema():
    service = PredictionService()
    assert service.available
    prediction = service.predict_enrollment("AAA-2013J-11391")
    assert prediction is not None
    assert 0.0 <= prediction["probability_withdrawn"] <= 1.0
    assert prediction["risk_band"] in {"low", "medium", "high"}
    assert prediction["source"] == "trained_ml_model"
    assert prediction["model_version"]
    assert prediction.get("top_factors")
    for factor in prediction["top_factors"]:
        assert factor["direction"] in {"increases_risk", "decreases_risk"}
    assert service.predict_enrollment("does-not-exist") is None


@requires_data
@requires_model
def test_explanations_table():
    frame = pd.read_parquet(settings.gold_dir / "student_risk_explanations.parquet")
    assert len(frame) == 32593
    assert frame["predicted_probability"].between(0, 1).all()
    assert frame["enrollment_id"].is_unique
    assert set(frame["risk_band"]) <= {"low", "medium", "high"}
