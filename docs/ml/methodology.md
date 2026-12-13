# ML Methodology and Results

Code: `ml/features/build_features.py`, `ml/training/train.py`,
`ml/evaluation/metrics.py`. Artifacts: `ml/models/`, `ml/evaluation/`.

## Problem framing

**Question:** by day 60 of a module presentation, which enrollments are at
elevated risk of ending in withdrawal?

**Target:** `withdrawn = 1` when OULAD's `final_result` is `Withdrawn`
(10,156 of 32,593 enrollments, 31.2%), else 0.

**Cutoff:** day 60 of a ~240-day presentation. Features only use data
observable by then.

## Feature set (42 features)

- **Engagement:** clicks and active days up to day 60, first 14/30 days,
  days 31–60, clicks per active day, weekly click slope, trend ratio, activity
  type entropy and shares, distinct sites/types, days since last activity,
  inactivity flag.
- **Assessments:** submissions by day 60, mean/min/std/weighted score, failed
  and late counts, mean days before due date, first/last score, score trend,
  submission ratio against assessments due.
- **Static:** studied credits, previous attempts, registration lead days,
  presentation length.

**Excluded:** final results, unregistration dates, post-cutoff activity, and
all protected attributes (gender, disability, age band, IMD band, region,
highest education). A leakage guard raises if a forbidden column enters the
feature list.

## Validation

1. **Grouped CV (model selection):** 5-fold `GroupKFold` by `id_student` on
   2013J + 2014B (21,333 enrollments).
2. **Temporal holdout:** 2014J (11,260 enrollments), untouched during training
   and selection.

## Model comparison (grouped CV mean PR-AUC)

| Model | CV PR-AUC | Holdout PR-AUC | Holdout ROC-AUC |
|---|---|---|---|
| XGBoost | 0.767 | 0.825 | 0.871 |
| Random Forest | 0.765 | 0.822 | 0.868 |
| Logistic Regression | 0.740 | 0.828 | 0.874 |

XGBoost was selected by cross-validated PR-AUC. The holdout gap between models
is small and logistic regression is competitive, which is documented rather
than hidden.

## Holdout results (2014J, threshold 0.37)

| Metric | Value |
|---|---|
| ROC-AUC | 0.871 |
| PR-AUC | 0.825 |
| Precision | 0.804 |
| Recall | 0.663 |
| F1 | 0.726 |
| Brier | 0.128 |
| Confusion | TN 6814 · FP 620 · FN 1291 · TP 2535 |

The threshold was chosen on training out-of-fold predictions to maximize F1,
not on the holdout.

## Calibration decision

Sigmoid calibration was fitted with 5-fold CV. Out-of-fold Brier scores were
0.1261 (uncalibrated) vs 0.1521 (calibrated), so the uncalibrated probabilities
are served and the decision is recorded in `dropout_risk_metadata.json`.
Calibration is still evaluated and reported.

## Explainability

SHAP values are computed for every enrollment. The most influential features
are days since last activity, early assessments submitted, submission ratio,
click trend ratio and studied credits. Top factors are stored per enrollment in
`data/gold/student_risk_explanations.parquet` and served by the Dropout Risk
Agent.

## Fairness evaluation

Subgroup metrics on the holdout (protected attributes are not features):

- Recall is similar by gender (F 0.581, M 0.583).
- Students with a declared disability have a higher positive rate (42.3% vs
  33.1%) and slightly lower recall (0.543 vs 0.587).
- Older age bands show lower recall (0.541 for 35–55, 0.519 for 55+ with n=97).
- IMD bands have comparable precision (~0.87–0.89); the most deprived bands
  have higher base rates and higher predicted-positive rates, reflecting the
  data rather than a protected feature.

These gaps are modest but not zero. Subgroup analysis is a diagnostic, not a
fairness guarantee.

## Limitations

- Single institution, historical cohorts; external validity is unknown.
- Withdrawal has causes the dataset cannot see (finance, health, caring
  duties); predictions are correlational.
- Day-60 cutoff misses late risk.
- Small subgroups (e.g., 55+, n=97) make metrics unstable.
- Risk signals can encode historical inequities; they must remain
  decision-support with human oversight, never punitive automation.

## Reproduce

```bash
python -m ml.features.build_features
python -m ml.training.train          # add --no-mlflow to skip MLflow logging
```

MLflow stores runs in the local SQLite backend (`mlflow.db`) with experiment
`eduflow-dropout-risk`.
