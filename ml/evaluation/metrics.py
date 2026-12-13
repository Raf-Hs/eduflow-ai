"""Evaluation metrics shared by training and reporting."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def classification_metrics(
    y_true: pd.Series, y_prob: np.ndarray, threshold: float = 0.5
) -> dict[str, float | int]:
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "n": int(len(y_true)),
        "positive_rate": round(float(np.mean(y_true)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "brier": round(float(brier_score_loss(y_true, y_prob)), 4),
        "threshold": threshold,
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "true_positives": int(tp),
    }


def best_f1_threshold(y_true: pd.Series, y_prob: np.ndarray) -> float:
    thresholds = np.linspace(0.05, 0.95, 91)
    scores = [f1_score(y_true, (y_prob >= t).astype(int), zero_division=0) for t in thresholds]
    return float(thresholds[int(np.argmax(scores))])


def calibration_table(
    y_true: pd.Series, y_prob: np.ndarray, bins: int = 10
) -> list[dict[str, float]]:
    frame = pd.DataFrame({"y": np.asarray(y_true), "p": y_prob})
    frame["bin"] = pd.cut(frame["p"], bins=np.linspace(0, 1, bins + 1), include_lowest=True)
    grouped = frame.groupby("bin", observed=True).agg(
        count=("y", "size"), mean_predicted=("p", "mean"), observed_rate=("y", "mean")
    )
    return [
        {
            "bin": str(idx),
            "count": int(row["count"]),
            "mean_predicted": round(float(row["mean_predicted"]), 4),
            "observed_rate": round(float(row["observed_rate"]), 4),
        }
        for idx, row in grouped.iterrows()
    ]


def subgroup_report(
    frame: pd.DataFrame,
    y_true: pd.Series,
    y_prob: np.ndarray,
    group_column: str,
    threshold: float = 0.5,
    min_group: int = 30,
) -> list[dict[str, object]]:
    data = frame.copy()
    data["_y"] = np.asarray(y_true)
    data["_p"] = y_prob
    data["_pred"] = (y_prob >= threshold).astype(int)
    results: list[dict[str, object]] = []
    for group, subset in data.groupby(group_column, dropna=False, observed=True):
        if len(subset) < min_group:
            continue
        metrics = classification_metrics(subset["_y"], subset["_p"].to_numpy(), threshold)
        results.append(
            {
                "group_column": group_column,
                "group": str(group),
                "n": metrics["n"],
                "positive_rate": metrics["positive_rate"],
                "predicted_positive_rate": round(float(subset["_pred"].mean()), 4),
                "recall": metrics["recall"],
                "precision": metrics["precision"],
                "roc_auc": metrics["roc_auc"],
                "pr_auc": metrics["pr_auc"],
            }
        )
    return results
