# Architecture Overview

EduFlow AI separates four concerns: data engineering, machine learning,
agentic application services, and presentation.

```mermaid
flowchart TB
    subgraph Sources
        OULAD[(OULAD CSVs<br/>CC BY 4.0)]
    end

    subgraph Data["Data engineering (pipelines/)"]
        B[Bronze<br/>raw Parquet + manifest + checksums]
        S[Silver<br/>typed, deduplicated, key-checked]
        G[Gold<br/>8 analytical tables]
        OULAD --> B --> S --> G
    end

    subgraph ML["Machine learning (ml/)"]
        F[Day-60 feature builder]
        T[Training: LogReg / RF / XGBoost]
        E[Evaluation + calibration + SHAP]
        A[(dropout_risk_model.joblib<br/>metadata + explanations)]
        G --> F --> T --> E --> A
    end

    subgraph Backend["FastAPI backend (backend/app)"]
        API[REST API /api/v1]
        CAT[Data catalog<br/>Gold reader]
        PRED[Prediction service]
        RAG[RAG service<br/>pgvector / SQLite]
        WF[Workflows<br/>idempotent + audited]
        LG[LangGraph orchestrator]
        DB[(PostgreSQL + pgvector<br/>or SQLite dev)]
        API --> CAT --> G
        API --> PRED --> A
        API --> RAG --> DB
        API --> WF --> LG
        LG --> CAT
        LG --> PRED
        LG --> RAG
        API --> DB
    end

    subgraph Frontend["Next.js dashboard"]
        UI[Dashboard · Students · Success<br/>Analytics · Assistant · Reports]
    end
    UI -->|JWT| API
```

## Request lifecycle (agent chat)

```mermaid
sequenceDiagram
    actor U as Advisor
    participant API as FastAPI
    participant G as LangGraph StateGraph
    participant O as Orchestrator
    participant SA as Specialist agents
    participant V as Validator
    participant M as ML service / Gold

    U->>API: POST /agents/chat (JWT)
    API->>API: sanitize prompt-injection patterns
    API->>G: invoke typed AgentState
    G->>O: plan intent + route
    O-->>G: route = [student_success, dropout_risk, ...]
    loop until route empty
        G->>SA: dispatch next agent
        SA->>M: tool calls (read-only, permission-checked)
        M-->>SA: records / ML probability / SHAP factors
        SA-->>G: structured partial state
    end
    G->>V: validate outputs
    V-->>G: issues or pass
    alt pending action and human review required
        G-->>API: interrupt (checkpointed)
        API-->>U: pending approval + case
    else
        G-->>API: final answer with citations
        API-->>U: response
    end
```

## Deployment topology

```mermaid
flowchart LR
    Browser --> FE[Next.js :3000]
    FE --> API[FastAPI :8000]
    API --> PG[(PostgreSQL 16<br/>pgvector)]
    API --> R[(Redis)]
    API --> FS[data/ Gold + reports<br/>ml/models artifact]
```

`docker-compose.yml` provides PostgreSQL with pgvector, Redis, the API and the
frontend. SQLite plus in-process rate limiting is the zero-setup local fallback.

## Layering rules

- `pipelines/` has no dependency on the backend; it produces the Gold contract.
- `ml/` depends on Silver and writes model artifacts plus Gold feature and
  explanation tables.
- The backend reads the Gold contract and model artifacts; it never mutates
  them.
- Agents reach data only through `AcademicTools`, which enforces permissions
  and tool boundaries.
- The frontend talks only to `/api/v1`; it has no direct data access.
