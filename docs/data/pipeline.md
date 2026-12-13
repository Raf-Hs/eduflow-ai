# Data Pipeline

Code: `pipelines/`. Run everything with:

```bash
python -m pipelines.run_pipeline            # Bronze -> Silver -> Gold
python -m pipelines.run_pipeline --stage gold
```

The OULAD archive is downloaded from the UCI repository on first run. Raw and
derived data are git-ignored.

## Bronze

- Reads the seven CSVs as strings (`?` becomes null, nothing is coerced).
- Validates expected columns.
- Writes Parquet plus `manifest.json` with SHA-256 checksums, row and column
  counts, and ingestion timestamp.
- Fails loudly if any table is missing or malformed.

## Silver

Normalization rules:

| Table | Rules |
|---|---|
| courses | string module/presentation, integer length |
| students | integer student id and credits, nullable registration dates, `?`/empty → null |
| assessments | nullable due date (exams can lack one), float weight |
| student_assessments | nullable score preserved; duplicate (assessment, student) resolved by keeping the latest submission |
| vle_resources | nullable week range |
| vle_daily | clicks aggregated to student × site × day; lossless sum verified in the quality report |

Referential integrity checks: students→courses, assessments→courses,
submissions→assessments and students, VLE→sites and students. The run aborts if
any check fails. Reports: `data/silver/quality_report.json` and
`data/silver/missing_values.json`.

## Gold

Eight analytical tables (one row per enrollment unless noted):

| Table | Purpose |
|---|---|
| student_academic_profile | Demographics, performance, engagement, risk and success indicators |
| student_performance | Assessment aggregates including early-window scores |
| assessment_performance | Per-assessment statistics (206 rows) |
| engagement_metrics | 60-day VLE features, slopes and diversity |
| dropout_indicators | Historical withdrawal labels, early-engagement deciles and reasons |
| academic_risk | Rule-based risk score/band plus success band |
| course_performance | Module-presentation metrics (22 rows) |
| student_success | Composite success score and band |

### Outcome handling

`final_result` is OULAD's recorded historical outcome. Gold stores it as
`historical_final_result`, and `dropout_indicators.historical_withdrawn` is used
for retrospective validation only. It is never a feature in the early-warning
model.

### Rule-based risk

Transparent additive rules (max 100): early engagement below the course's
lowest quartile (+25), no assessments by day 60 (+20), early mean score below
50 (+20), any failed early assessment (+10), no activity after day 30 (+15), no
VLE activity (+10), ≥120 studied credits (+5). Bands: high ≥60, medium ≥35.

## Reproducibility

- Deterministic transformations; no random sampling.
- Quality reports and manifests are written next to each layer.
- The ML feature contract is stored in `data/gold/feature_dictionary.json`.
- A full local run takes roughly 5 minutes on a laptop.
