# Data Directory

Everything here except this README is git-ignored.

```
data/
├── raw/      original OULAD zip + extracted CSVs (never committed)
├── bronze/   raw tables as Parquet + manifest + quality report
├── silver/   normalized, validated tables + quality report
├── gold/     analytical tables, ML features and explanations
└── reports/  generated CSV/PDF report artifacts
```

Build everything from the repository root:

```bash
python -m pipelines.run_pipeline
```

Source: Open University Learning Analytics Dataset (OULAD), CC BY 4.0. See
[DATA_LICENSE.md](../DATA_LICENSE.md). Do not commit raw or derived student
data to version control.
