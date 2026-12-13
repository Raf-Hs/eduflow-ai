# Methodology: Early-Warning Dropout Model

## Prediction cutoff

The model predicts withdrawal using only information observable **on or before
day 60** of a module presentation. A presentation lasts roughly 240 days, so
day 60 is about a quarter into the course: early enough for support to matter,
late enough to include the first assessments.

At the cutoff the model may use: VLE clicks and active days up to day 60,
assessment submissions **submitted** by day 60 with their scores, registration
timing, studied credits, previous attempts, and course length.

Excluded by design: final results, unregistration dates, any assessment
submitted after day 60, and any VLE activity after day 60. Protected attributes
(gender, disability, age band, IMD band, region) are excluded from features and
used only for subgroup fairness evaluation.

## Target

Binary: `withdrawn = 1` when OULAD's `final_result` is `Withdrawn`, else 0.
The base rate is 31.2% across 32,593 enrollments.

## Validation

1. **Grouped cross-validation**: 5-fold GroupKFold by `id_student` on the
   training presentations (2013J + 2014B), so no student spans train and
   validation folds.
2. **Temporal holdout**: the entire `2014J` presentation (11,260 enrollments),
   never seen during training or model selection.

Three model families were compared: logistic regression, random forest and
XGBoost. Selection used mean cross-validated PR-AUC (average precision), which
is more informative than ROC-AUC under class imbalance.

## Probability calibration

Sigmoid calibration is fitted with cross-validation on the training data. The
calibrated and uncalibrated variants are compared by Brier score using
out-of-fold training predictions. If calibration does not improve the Brier
score, the uncalibrated probabilities are served and the decision is recorded
in the model metadata. Risk bands: high ≥ 0.60, medium ≥ 0.35, low below 0.35.

## Metrics

The temporal holdout is evaluated with ROC-AUC, PR-AUC, precision, recall, F1,
Brier score, a confusion matrix, calibration bins and subgroup breakdowns.
The 0.5 threshold is reported, and an F1-optimal threshold is selected on
training out-of-fold predictions only.

## Explanations

SHAP values are computed for every enrollment and stored as the top five
contributing features. The Dropout Risk Agent quotes these factors. The LLM
never generates probabilities: they always come from the trained model.

## Limitations

- OULAD comes from a single institution and historical cohorts; performance
  will not transfer automatically to other institutions.
- Withdrawal is influenced by factors absent from the dataset (finance, health,
  caring responsibilities). Correlation is not causation.
- A day-60 cutoff misses late-emerging risk and cannot see post-cutoff work.
- Subgroup metrics can be unstable for small groups.
- Risk scores may reflect historical inequities in the data. They are
  decision-support signals, not judgments about individuals, and must never be
  used punitively.
