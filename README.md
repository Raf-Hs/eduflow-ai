# EduFlow AI

**An agentic AI platform for academic operations and student success.**

EduFlow AI combines specialized AI agents, a leakage-safe dropout-risk model,
educational analytics, a retrieval-augmented knowledge assistant and
human-in-the-loop support workflows on top of the
[Open University Learning Analytics Dataset (OULAD)](https://analyse.kmi.open.ac.uk/open_dataset).

> OULAD is a historical, anonymized research dataset. EduFlow AI is not an
> Open University product and The Open University does not endorse it.
> Risk scores are decision-support signals, never judgments about a student.

## Highlights

- **Real data, real numbers** - 32,593 enrollments, 28,785 students, 10.6M VLE
  interactions, seven OULAD tables processed through Bronze/Silver/Gold layers.
- **Six coordinated agents** on a LangGraph `StateGraph` with conditional
  routing, shared typed state, validation and human approval checkpoints.
- **Trained ML risk model** (XGBoost selected over Logistic Regression and
  Random Forest) using only information available by day 60, with
  student-group-aware CV, temporal holdout, probability calibration, SHAP
  explanations and subgroup fairness evaluation.
- **RAG assistant** over dataset and methodology documentation with pgvector
  (PostgreSQL) or a deterministic local embedding fallback.
- **Production-shaped backend** - FastAPI, JWT auth, RBAC, rate limiting,
  idempotent workflows, audit logs, CSV/PDF reports, OpenAPI docs.
- **Next.js dashboard** for students, cases, analytics, the AI assistant and
  reports, wired to the real API.
- **No paid API required**: without an OpenAI key the platform runs with a
  documented deterministic reasoning fallback.

## Architecture

```mermaid
flowchart LR
    subgraph Data["Data Engineering"]
        O[OULAD raw CSVs] --> B[Bronze<br/>Parquet + manifest]
        B --> S[Silver<br/>typed, validated, key-checked]
        S --> G[Gold<br/>8 analytical tables]
    end
    subgraph ML["Machine Learning"]
        G --> F[Early-warning features<br/>day-60 cutoff]
        F --> T[Train / compare / calibrate]
        T --> M[(Model artifact<br/>+ SHAP explanations)]
    end
    subgraph App["Application"]
        UI[Next.js dashboard] --> API[FastAPI /api/v1]
        API --> G
        API --> M
        API --> DB[(PostgreSQL + pgvector)]
        API --> O2[LangGraph orchestrator]
        O2 --> A1[Student Success]
        O2 --> A2[Academic Performance]
        O2 --> A3[Dropout Risk]
        O2 --> A4[Academic Advisor]
        O2 --> A5[Reporting]
        O2 --> RAG[RAG knowledge assistant]
    end
```

See [docs/architecture](docs/architecture) for details and trade-offs.

## Technology stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, Redis |
| Agents | LangGraph, LangChain, OpenAI (optional), structured outputs, tool calling |
| ML | pandas, NumPy, scikit-learn, XGBoost, SHAP, MLflow |
| Data | Pandas/PyArrow, Parquet, validation pipelines |
| RAG | pgvector, OpenAI embeddings or local TF-IDF hashing fallback |
| Frontend | Next.js, React, TypeScript, Tailwind CSS, shadcn-style components, Recharts |
| Infra | Docker, Docker Compose, GitHub Actions, pytest, Ruff, MyPy, Playwright |

## Quick start

```bash
# 1. Python environment
python -m venv .venv
.venv/Scripts/activate          # Windows (source .venv/bin/activate elsewhere)
pip install -r backend/requirements/dev.txt

# 2. Dataset + pipeline (downloads OULAD, builds Bronze/Silver/Gold)
python -m pipelines.run_pipeline

# 3. Features + model
python -m ml.features.build_features
python -m ml.training.train

# 4. Knowledge base for the RAG assistant
python scripts/ingest_knowledge.py --rebuild

# 5. Backend
cp .env.example .env
uvicorn app.main:app --app-dir backend --reload --port 8000
# API docs: http://localhost:8000/docs

# 6. Frontend
cd frontend && npm install && npm run dev
# http://localhost:3000
```

Demo accounts (synthetic, local only):

| Email | Password | Role |
|---|---|---|
| admin@eduflow.demo | `Admin123!` | admin |
| advisor@eduflow.demo | `Advisor123!` | advisor |
| analyst@eduflow.demo | `Analyst123!` | analyst |
| viewer@eduflow.demo | `Viewer123!` | viewer |

### Docker

```bash
docker compose up --build
```

This starts PostgreSQL with pgvector (host port `5436`), Redis, the API
(`http://localhost:8000`) and the frontend (`http://localhost:3000`). The API
container applies Alembic migrations and ingests the RAG knowledge base at
startup. `data/` and `ml/models/` are mounted from the host, so run the data
pipeline and model training first (steps 2–3 above).

## Dataset

OULAD is downloaded at runtime from the UCI ML repository; it is **never
committed**. Attribution and the CC BY 4.0 license are documented in
[DATA_LICENSE.md](DATA_LICENSE.md).

| Table | Rows |
|---|---|
| courses | 22 |
| studentInfo | 32,593 |
| studentRegistration | 32,593 |
| assessments | 206 |
| studentAssessment | 173,912 |
| studentVle | 10,655,280 |
| vle | 6,364 |

## Machine learning

- **Target:** withdrawal (`final_result == "Withdrawn"`) vs not withdrawn.
- **Cutoff:** day 60 of the presentation. Only pre-cutoff VLE activity,
  submissions, scores and static enrollment information are used.
- **Excluded:** final outcomes, unregistration dates, post-cutoff assessments,
  and all protected demographic attributes (used only for fairness analysis).
- **Validation:** 5-fold `GroupKFold` by student plus a temporal holdout on
  presentation 2014J.
- **Models compared:** Logistic Regression, Random Forest, XGBoost.
- **Explanation:** SHAP values per enrollment, surfaced as top risk factors.

Current holdout results (see `ml/evaluation/metrics.json`):

| Metric | Value |
|---|---|
| ROC-AUC | 0.871 |
| PR-AUC | 0.825 |
| F1 (tuned threshold) | 0.726 |
| Precision | 0.804 |
| Recall | 0.663 |

Methodology and limitations: [docs/ml/methodology.md](docs/ml/methodology.md).

## Agents

| Agent | Responsibility |
|---|---|
| Orchestrator | Classify intent, plan routes, validate outputs, consolidate the answer |
| Student Success | Profile students, detect concerning patterns, assemble evidence |
| Academic Performance | Analyze assessments, compare with course statistics, spot decline |
| Dropout Risk | Quote ML predictions and SHAP factors; never invent probabilities |
| Academic Advisor | Evidence-based interventions, communication drafts, escalation |
| Reporting | Institutional/module summaries and CSV/PDF report generation |

Human approval is required before any external communication. Agents never
penalize or exclude students.

## Screenshots

Captured from the running application with real OULAD-derived data.

| Dashboard | Students |
|---|---|
| ![Dashboard](docs/screenshots/02-dashboard.png) | ![Students](docs/screenshots/03-students.png) |

| Student Success | Analytics |
|---|---|
| ![Support cases](docs/screenshots/05-student-success.png) | ![Analytics](docs/screenshots/06-analytics.png) |

| AI Assistant | Reports |
|---|---|
| ![Assistant](docs/screenshots/07-assistant.png) | ![Reports](docs/screenshots/08-reports.png) |

Also available: [login](docs/screenshots/01-login.png) and
[student profile](docs/screenshots/04-student-profile.png).

## API

OpenAPI is served at `/docs`. Main routes under `/api/v1`:

```
GET  /health
POST /auth/login
GET  /dashboard/overview
GET  /students
GET  /students/{student_id}
GET  /students/{student_id}/performance
GET  /students/{student_id}/risk
GET  /analytics/academic-performance
GET  /analytics/engagement
GET  /analytics/dropout-risk
POST /agents/chat
POST /agents/execute
POST /workflows/early-warning
GET  /cases
POST /cases/{case_id}/review
GET  /reports
POST /reports/generate
```

## Testing

```bash
# Backend, ML, data and integration tests (63 tests)
pytest

# Static analysis
ruff check .
mypy backend/app

# Frontend unit tests (7 tests) and production build
cd frontend && npm run test && npm run build
```

End-to-end Playwright specs live in `frontend/e2e` and run against the live
stack (`npm run test:e2e`). CI runs lint, types, tests, the frontend build,
compose validation and dependency audits; the full data + ML integration job is
triggered manually from GitHub Actions.

## Responsible AI

- Protected attributes are excluded from risk features and used only to
  measure subgroup performance.
- The LLM never produces risk probabilities; they come from the trained model.
- Every sensitive action is audited and external communication needs human
  approval.
- Inputs are sanitized against prompt injection; retrieved text is treated as
  untrusted data.
- Predictions describe statistical risk at a point in time, not a student's
  potential or worth. Correlation is not causation.

See [SECURITY.md](SECURITY.md) and [docs/security](docs/security).

## Limitations

- OULAD is historical data from one institution; the model must be revalidated
  before any real deployment.
- The day-60 cutoff trades accuracy for intervention time.
- Local embeddings are lexical (TF-IDF hashing), not semantic, without an
  OpenAI key.
- The in-process LangGraph checkpointer is per-worker; a shared checkpointer is
  needed for multi-worker deployments.
- Risk scores can reflect historical inequities present in the data; they are
  decision-support only.

## License

Source code: MIT ([LICENSE](LICENSE)). OULAD-derived data: CC BY 4.0
([DATA_LICENSE.md](DATA_LICENSE.md)).
