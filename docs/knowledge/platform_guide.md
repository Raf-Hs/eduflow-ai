# EduFlow AI Platform Guide

EduFlow AI is an academic operations and student-success platform built on
OULAD. It has four layers: data engineering, machine learning, an agentic
backend, and a Next.js dashboard.

## Data layers

- **Bronze** preserves the seven raw CSVs as Parquet with checksums and a
  manifest.
- **Silver** normalizes types, validates primary and foreign keys, preserves
  missing values, and aggregates VLE clicks to a student/site/day grain.
- **Gold** contains eight analytical tables: student academic profile,
  student performance, assessment performance, engagement metrics, dropout
  indicators, academic risk, course performance, and student success.

Run the whole pipeline with `python -m pipelines.run_pipeline`.

## Agents

Six specialized agents coordinate through a LangGraph `StateGraph`:

1. **Orchestrator** classifies intent and plans the route.
2. **Student Success** analyzes profiles and detects concerning patterns.
3. **Academic Performance** analyzes assessments against course statistics.
4. **Dropout Risk** quotes the ML model's predictions and SHAP factors.
5. **Academic Advisor** prepares evidence-based interventions and a
   communication draft for human approval.
6. **Reporting** summarizes institutional and module indicators.

A validator node checks agent outputs, and a human-review checkpoint uses a
LangGraph `interrupt` whenever an action requires approval. The compiled graph
uses an in-process checkpointer, so a case review can resume the interrupted
thread.

## Human oversight

The Academic Advisor never penalizes or excludes a student. External
communication is only a draft; an authorized advisor or administrator must
approve it through the case review endpoint. Every review is written to the
audit log, and no message is sent automatically.

## Roles

- `viewer`: dashboard, students, analytics.
- `analyst`: viewer permissions plus reports and agent chat.
- `advisor`: analyst permissions plus workflow execution and case review.
- `admin`: everything, including audit logs and user management.

## Knowledge assistant (RAG)

Documentation is chunked, embedded and stored in the database. On PostgreSQL
the embedding column is a native pgvector vector and retrieval uses cosine
distance in SQL; on SQLite vectors are JSON and cosine similarity is computed in
NumPy. Without an OpenAI key, a deterministic TF-IDF hashing embedding is used.
Retrieved documentation is always attributed, and the assistant distinguishes
documentation from analytical results.

## Risk interpretation

Rule-based risk bands are transparent thresholds over early engagement and
scores. ML probabilities come from the trained model. They are separate
decision-support signals. Historical OULAD outcomes describe past cohorts and
must never be presented as live predictions.
