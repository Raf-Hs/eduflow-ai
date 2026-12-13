# Engineering Decisions and Trade-offs

## ADR-001: PostgreSQL as the primary store, SQLite as a local fallback

**Decision:** SQLAlchemy models work on both. Docker uses PostgreSQL with
pgvector; local development and tests use SQLite.

**Why:** Reviewers should be able to run the project with zero infrastructure,
while the production-shaped deployment demonstrates real PostgreSQL and
pgvector usage.

**Trade-off:** Some features differ by dialect (vector search in SQL vs NumPy,
rate-limit sharing). Both paths are implemented and the difference is
documented rather than hidden.

## ADR-002: Parquet Gold layer as the analytical contract

**Decision:** Analytics are served from immutable Gold Parquet files, not from
a mutable operational database.

**Why:** It keeps the data pipeline reproducible and independent from the API,
makes every dashboard number traceable to a dataset-derived file, and avoids
loading 10.6M VLE rows into the transactional database.

**Trade-off:** Files must be mounted in Docker, and the API returns 503 with a
clear message until the pipeline has run.

## ADR-003: Day-60 cutoff with strict leakage exclusions

**Decision:** The dropout model uses only information observable by day 60 of a
presentation.

**Why:** It matches the early-warning use case and avoids the classic mistake of
training on end-of-course signals such as final results or unregistration
dates.

**Trade-off:** Lower accuracy than a hindsight model, but honest and useful.

## ADR-004: LLM optional, deterministic fallback always available

**Decision:** Agents are implemented with tools and deterministic reasoning
templates. An OpenAI client is used only when configured, for narrative and
draft polishing.

**Why:** The project must be testable and runnable without a paid API key, and
the LLM must never be the source of risk numbers.

**Trade-off:** Without a key, narratives are more templated. The provider is
reported in the API response.

## ADR-005: Precomputed SHAP explanations for serving

**Decision:** SHAP values are computed during training for every enrollment and
stored with the model. The API joins them by enrollment id.

**Why:** Request-time SHAP would add hundreds of milliseconds and heavy model
introspection to every call; precomputation is deterministic and auditable.

**Trade-off:** Explanations must be regenerated when the model is retrained.

## ADR-006: LangGraph with an in-process checkpointer

**Decision:** The six agents run in a typed `StateGraph`; human approval uses
LangGraph `interrupt` with `InMemorySaver`.

**Why:** It provides real conditional routing, shared state and resumable
human-in-the-loop checkpoints without extra infrastructure.

**Trade-off:** Checkpoints are per worker. A multi-worker deployment needs a
shared checkpointer (e.g., Postgres). Support cases themselves are persisted in
the database, so the human decision is never lost.

## ADR-007: Local TF-IDF hashing embeddings without an API key

**Decision:** RAG uses OpenAI embeddings when available and a deterministic
hashing + TF-IDF embedding (384 dimensions) otherwise.

**Why:** Both can share the same pgvector column dimension and the offline path
keeps the knowledge assistant functional and testable.

**Trade-off:** The local fallback is lexical rather than semantic; retrieval
quality is verified with explicit ranking tests.

## ADR-008: Human approval is a first-class workflow state

**Decision:** Advisor communication drafts are stored on support cases and
must be approved through a dedicated endpoint that writes an audit record. No
send capability exists.

**Why:** It guarantees the platform cannot take consequential action
automatically and makes the approval trail inspectable.

**Trade-off:** An extra manual step, by design.
