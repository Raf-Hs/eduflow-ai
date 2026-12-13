"""Train, compare, calibrate and explain the early-warning dropout model.

Validation design
-----------------
* Cross-validation: 5-fold GroupKFold by ``id_student`` on the training
  presentations (2013J + 2014B) so the same student never appears in both a
  train and validation fold.
* Final holdout: the 2014J presentation, a purely temporal split.
* The cutoff is day 60; only pre-cutoff behaviour is used (see
  ``ml/features/build_features.py``).

Run: python -m ml.training.train [--no-mlflow]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
from datetime import UTC, datetime
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import shap  # noqa: E402
from pipelines.paths import GOLD_DIR, REPO_ROOT  # noqa: E402
from sklearn.calibration import CalibratedClassifierCV  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.model_selection import GroupKFold, cross_val_predict, cross_validate  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from xgboost import XGBClassifier  # noqa: E402

from ml.evaluation.metrics import (  # noqa: E402
    best_f1_threshold,
    calibration_table,
    classification_metrics,
    subgroup_report,
)
from ml.features.build_features import feature_columns_from  # noqa: E402

MODEL_DIR = REPO_ROOT / "ml" / "models"
EVAL_DIR = REPO_ROOT / "ml" / "evaluation"
FEATURES_PATH = GOLD_DIR / "student_early_features.parquet"
RANDOM_STATE = 42
MODEL_VERSION = "1.0.0"

SCORING = {
    "roc_auc": "roc_auc",
    "pr_auc": "average_precision",
    "f1": "f1",
    "precision": "precision",
    "recall": "recall",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _build_models() -> dict[str, Pipeline]:
    return {
        "logistic_regression": Pipeline(
            [
                ("impute", SimpleImputer(strategy="median")),
                ("scale", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=3000, class_weight="balanced", random_state=RANDOM_STATE
                    ),
                ),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("impute", SimpleImputer(strategy="median")),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=300,
                        min_samples_leaf=5,
                        max_features="sqrt",
                        class_weight="balanced_subsample",
                        n_jobs=-1,
                        random_state=RANDOM_STATE,
                    ),
                ),
            ]
        ),
        "xgboost": Pipeline(
            [
                ("impute", SimpleImputer(strategy="median")),
                (
                    "clf",
                    XGBClassifier(
                        n_estimators=400,
                        max_depth=4,
                        learning_rate=0.05,
                        subsample=0.9,
                        colsample_bytree=0.8,
                        eval_metric="aucpr",
                        n_jobs=-1,
                        random_state=RANDOM_STATE,
                    ),
                ),
            ]
        ),
    }


def _shap_values(estimator, matrix: np.ndarray) -> tuple[np.ndarray, float]:
    if hasattr(estimator, "get_booster") or estimator.__class__.__name__ == "RandomForestClassifier":
        explainer = shap.TreeExplainer(estimator)
    else:
        explainer = shap.LinearExplainer(estimator, matrix)
    values = explainer.shap_values(matrix)
    if isinstance(values, list):
        values = values[1] if len(values) > 1 else values[0]
    values = np.asarray(values)
    if values.ndim == 3:
        values = values[:, :, 1]
    expected = explainer.expected_value
    if isinstance(expected, (list, np.ndarray)):
        expected = float(np.ravel(expected)[-1])
    return values, float(expected)


def train(use_mlflow: bool = True) -> dict[str, object]:
    if not FEATURES_PATH.exists():
        raise SystemExit(
            "Feature table missing. Run: python -m ml.features.build_features"
        )
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    frame = pd.read_parquet(FEATURES_PATH)
    feature_columns = feature_columns_from(frame)
    X = frame[feature_columns]
    y = frame["withdrawn"].astype(int)
    groups = frame["id_student"]
    train_mask = frame["split"] == "train"
    test_mask = frame["split"] == "test"
    X_train, y_train, groups_train = X[train_mask], y[train_mask], groups[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]
    print(
        f"[train] train={len(X_train):,} test={len(X_test):,} "
        f"features={len(feature_columns)} holdout=2014J"
    )

    cv = GroupKFold(n_splits=5)
    comparison: list[dict[str, object]] = []
    fitted: dict[str, Pipeline] = {}
    oof_probabilities: dict[str, np.ndarray] = {}
    for name, model in _build_models().items():
        scores = cross_validate(
            model, X_train, y_train, groups=groups_train, cv=cv, scoring=SCORING, n_jobs=1
        )
        oof = cross_val_predict(
            model, X_train, y_train, groups=groups_train, cv=cv, method="predict_proba",
            n_jobs=1,
        )[:, 1]
        oof_probabilities[name] = oof
        model.fit(X_train, y_train)
        fitted[name] = model
        holdout_prob = model.predict_proba(X_test)[:, 1]
        holdout = classification_metrics(y_test, holdout_prob)
        row = {
            "model": name,
            "cv_pr_auc_mean": round(float(scores["test_pr_auc"].mean()), 4),
            "cv_pr_auc_std": round(float(scores["test_pr_auc"].std()), 4),
            "cv_roc_auc_mean": round(float(scores["test_roc_auc"].mean()), 4),
            "cv_f1_mean": round(float(scores["test_f1"].mean()), 4),
            "cv_precision_mean": round(float(scores["test_precision"].mean()), 4),
            "cv_recall_mean": round(float(scores["test_recall"].mean()), 4),
            "test_pr_auc": holdout["pr_auc"],
            "test_roc_auc": holdout["roc_auc"],
            "test_f1": holdout["f1"],
            "test_precision": holdout["precision"],
            "test_recall": holdout["recall"],
            "test_brier": holdout["brier"],
        }
        comparison.append(row)
        print(
            f"[train] {name:<20} cv_pr_auc={row['cv_pr_auc_mean']:.4f} "
            f"test_pr_auc={row['test_pr_auc']:.4f} test_roc_auc={row['test_roc_auc']:.4f}"
        )

    comparison_df = pd.DataFrame(comparison).sort_values("cv_pr_auc_mean", ascending=False)
    comparison_df.to_csv(EVAL_DIR / "model_comparison.csv", index=False)
    best_name = str(comparison_df.iloc[0]["model"])
    best_model = fitted[best_name]
    print(f"[train] selected model: {best_name}")

    threshold = best_f1_threshold(y_train, oof_probabilities[best_name])
    calibrated = CalibratedClassifierCV(best_model, method="sigmoid", cv=5)
    calibrated.fit(X_train, y_train)

    # Decide whether calibration helps using only training data (GroupKFold OOF),
    # never the holdout. XGBoost probabilities are sometimes already well
    # calibrated, in which case the uncalibrated model is served.
    calibrated_oof = cross_val_predict(
        calibrated, X_train, y_train, groups=groups_train, cv=cv,
        method="predict_proba", n_jobs=1,
    )[:, 1]
    brier_base_cv = float(np.mean((oof_probabilities[best_name] - y_train.to_numpy()) ** 2))
    brier_cal_cv = float(np.mean((calibrated_oof - y_train.to_numpy()) ** 2))
    use_calibrated = brier_cal_cv < brier_base_cv
    served_model = calibrated if use_calibrated else best_model
    print(
        f"[train] calibration Brier (CV): base={brier_base_cv:.4f} "
        f"calibrated={brier_cal_cv:.4f} -> using {'calibrated' if use_calibrated else 'uncalibrated'}"
    )

    uncalibrated_test = best_model.predict_proba(X_test)[:, 1]
    calibrated_test = served_model.predict_proba(X_test)[:, 1]
    holdout_metrics = classification_metrics(y_test, calibrated_test, threshold)
    holdout_metrics["pr_auc_at_0_5"] = classification_metrics(y_test, calibrated_test)["pr_auc"]
    holdout_metrics["brier_uncalibrated"] = round(
        float(np.mean((uncalibrated_test - y_test.to_numpy()) ** 2)), 4
    )
    holdout_metrics["brier_served"] = round(
        float(np.mean((calibrated_test - y_test.to_numpy()) ** 2)), 4
    )

    # ------------------------------------------------------------- SHAP values
    preprocessor = best_model[:-1]
    estimator = best_model[-1]
    matrix = np.asarray(preprocessor.transform(X))
    shap_matrix, expected_value = _shap_values(estimator, matrix)
    probabilities = served_model.predict_proba(X)[:, 1]

    explanations: list[dict[str, object]] = []
    for i, (_, row) in enumerate(frame.iterrows()):
        contributions = shap_matrix[i]
        order = np.argsort(-np.abs(contributions))[:5]
        factors = [
            {
                "feature": feature_columns[j],
                "value": None
                if pd.isna(row[feature_columns[j]])
                else round(float(row[feature_columns[j]]), 4),
                "shap_value": round(float(contributions[j]), 4),
                "direction": "increases_risk" if contributions[j] > 0 else "decreases_risk",
            }
            for j in order
        ]
        probability = float(probabilities[i])
        explanations.append(
            {
                "enrollment_id": row["enrollment_id"],
                "id_student": int(row["id_student"]),
                "code_module": row["code_module"],
                "code_presentation": row["code_presentation"],
                "predicted_probability": round(probability, 4),
                "risk_band": "high" if probability >= 0.6 else "medium" if probability >= 0.35 else "low",
                "expected_value": round(expected_value, 4),
                "top_factors": json.dumps(factors),
                "historical_withdrawn": int(row["withdrawn"]),
            }
        )
    explanations_df = pd.DataFrame(explanations)
    explanations_df.to_parquet(GOLD_DIR / "student_risk_explanations.parquet", index=False)

    importance = pd.DataFrame(
        {
            "feature": feature_columns,
            "mean_abs_shap": np.abs(shap_matrix).mean(axis=0),
        }
    ).sort_values("mean_abs_shap", ascending=False)
    importance.to_csv(EVAL_DIR / "shap_importance.csv", index=False)
    (EVAL_DIR / "shap_importance.json").write_text(
        json.dumps(importance.head(20).to_dict(orient="records"), indent=2), encoding="utf-8"
    )

    plt.figure(figsize=(10, 7))
    shap.summary_plot(shap_matrix, matrix, feature_names=feature_columns, show=False, max_display=15)
    plt.tight_layout()
    plt.savefig(EVAL_DIR / "shap_summary.png", dpi=140, bbox_inches="tight")
    plt.close()

    fairness: list[dict[str, object]] = []
    test_frame = frame[test_mask].reset_index(drop=True)
    for column in ["gender", "disability", "age_band", "imd_band", "highest_education"]:
        fairness.extend(
            subgroup_report(test_frame, y_test.reset_index(drop=True), calibrated_test, column)
        )
    (EVAL_DIR / "fairness.json").write_text(json.dumps(fairness, indent=2), encoding="utf-8")
    (EVAL_DIR / "calibration.json").write_text(
        json.dumps(calibration_table(y_test, calibrated_test), indent=2), encoding="utf-8"
    )

    metadata: dict[str, object] = {
        "model_version": MODEL_VERSION,
        "trained_at": datetime.now(UTC).isoformat(),
        "selected_model": best_name,
        "cutoff_day": 60,
        "target": "withdrawn",
        "feature_columns": feature_columns,
        "n_training_rows": int(len(X_train)),
        "n_test_rows": int(len(X_test)),
        "decision_threshold": round(threshold, 4),
        "risk_bands": {"high": 0.6, "medium": 0.35, "low": 0.0},
        "holdout_metrics": holdout_metrics,
        "calibration": {
            "method": "sigmoid",
            "selected": "calibrated" if use_calibrated else "uncalibrated",
            "brier_cv_base": round(brier_base_cv, 4),
            "brier_cv_calibrated": round(brier_cal_cv, 4),
        },
        "cv_results": comparison,
        "dataset_sha256": _sha256(FEATURES_PATH),
        "python": platform.python_version(),
        "notes": [
            "Probabilities come from a sigmoid-calibrated classifier; the LLM never generates them.",
            "Temporal holdout is the 2014J presentation; cross-validation groups by id_student.",
            "Protected demographic attributes are excluded from features and used only for fairness evaluation.",
            "Risk predictions are decision support, not definitive judgments about individuals.",
        ],
    }

    joblib.dump(
        {
            "model": served_model,
            "base_model": best_model,
            "calibrated_model": calibrated,
            "use_calibrated": use_calibrated,
            "feature_columns": feature_columns,
            "threshold": threshold,
            "metadata": metadata,
        },
        MODEL_DIR / "dropout_risk_model.joblib",
    )
    (MODEL_DIR / "dropout_risk_metadata.json").write_text(
        json.dumps({k: v for k, v in metadata.items() if k != "cv_results"}, indent=2),
        encoding="utf-8",
    )
    (EVAL_DIR / "metrics.json").write_text(
        json.dumps(
            {
                "holdout": holdout_metrics,
                "comparison": comparison,
                "confusion_matrix": {
                    "tn": holdout_metrics["true_negatives"],
                    "fp": holdout_metrics["false_positives"],
                    "fn": holdout_metrics["false_negatives"],
                    "tp": holdout_metrics["true_positives"],
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    if use_mlflow:
        _log_mlflow(metadata, holdout_metrics, comparison_df)

    print(
        f"[train] holdout pr_auc={holdout_metrics['pr_auc']:.4f} "
        f"roc_auc={holdout_metrics['roc_auc']:.4f} f1={holdout_metrics['f1']:.4f} "
        f"threshold={threshold:.2f}"
    )
    return metadata


def _log_mlflow(
    metadata: dict[str, object], metrics: dict[str, object], comparison: pd.DataFrame
) -> None:
    try:
        import mlflow

        mlflow.set_tracking_uri(
            f"sqlite:///{(REPO_ROOT / 'mlflow.db').as_posix()}"
        )
        mlflow.set_experiment("eduflow-dropout-risk")
        with mlflow.start_run(run_name=f"dropout-risk-{MODEL_VERSION}"):
            mlflow.log_params(
                {
                    "model": metadata["selected_model"],
                    "cutoff_day": metadata["cutoff_day"],
                    "threshold": metadata["decision_threshold"],
                    "features": len(metadata["feature_columns"]),  # type: ignore[arg-type]
                    "dataset_sha256": str(metadata["dataset_sha256"])[:16],
                }
            )
            for key in ["roc_auc", "pr_auc", "f1", "precision", "recall", "brier"]:
                mlflow.log_metric(f"holdout_{key}", float(metrics[key]))  # type: ignore[arg-type]
            mlflow.log_artifact(str(EVAL_DIR / "model_comparison.csv"))
            mlflow.log_artifact(str(EVAL_DIR / "shap_importance.csv"))
            mlflow.log_artifact(str(EVAL_DIR / "metrics.json"))
            mlflow.log_artifact(str(MODEL_DIR / "dropout_risk_metadata.json"))
            mlflow.log_dict(metadata, "model_metadata.json")
        print("[train] MLflow run logged (tracking backend: mlflow.db)")
    except Exception as exc:  # pragma: no cover - environment dependent
        print(f"[train] MLflow logging skipped: {exc}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-mlflow", action="store_true")
    args = parser.parse_args()
    train(use_mlflow=not args.no_mlflow)
