# API Reference

Base path: `/api/v1` · Interactive docs: `/docs` · OpenAPI: `/openapi.json`

All endpoints except `/health` require `Authorization: Bearer <JWT>`.
Tokens are issued by `POST /auth/login` and expire after 60 minutes by default.

## Error format

```json
{
  "error": {
    "code": "forbidden",
    "message": "Role 'viewer' lacks permission 'cases:read'",
    "details": null
  }
}
```

Codes: `unauthorized`, `forbidden`, `not_found`, `conflict`, `validation_error`,
`rate_limited`, `data_unavailable`, `model_unavailable`, `database_error`.

## Authentication

| Method | Path | Role | Description |
|---|---|---|---|
| POST | `/auth/login` | public | Email + password → JWT |
| GET | `/auth/me` | any | Current identity |

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"advisor@eduflow.demo","password":"Advisor123!"}'
```

## Health

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Database, Gold data, model and LLM provider status |

## Dashboard

| Method | Path | Permission |
|---|---|---|
| GET | `/dashboard/overview` | dashboard:read |

Returns totals, attention count, risk/success distributions, averages,
historical withdrawal rate, per-presentation metrics and course rows.

## Students

| Method | Path | Permission | Notes |
|---|---|---|---|
| GET | `/students` | students:read | `search`, `module`, `presentation`, `risk_band`, `page`, `page_size` |
| GET | `/students/at-risk` | students:read | `limit`; rule-based and ML lists |
| GET | `/students/{student_id}` | students:read | Profile, performance, engagement, dropout indicators |
| GET | `/students/{student_id}/performance` | students:read | Per-enrollment and assessment-level |
| GET | `/students/{student_id}/risk` | students:read | ML predictions + rule-based indicators |

Paginated response:

```json
{
  "items": [],
  "page": 1,
  "page_size": 25,
  "total": 32593,
  "pages": 1304,
  "filters": {"modules": ["AAA"], "presentations": ["2013J"], "risk_bands": ["low", "medium", "high"]}
}
```

## Analytics

| Method | Path | Permission |
|---|---|---|
| GET | `/analytics/academic-performance` | analytics:read |
| GET | `/analytics/engagement` | analytics:read |
| GET | `/analytics/dropout-risk` | analytics:read |

Every value is computed from the Gold layer; the dropout endpoint includes
historical validation statistics (clearly labelled) rather than live predictions.

## Agents

| Method | Path | Permission |
|---|---|---|
| POST | `/agents/chat` | agents:use |
| POST | `/agents/execute` | agents:execute (advisor/admin) |

```json
// POST /agents/chat
{
  "message": "Analyze student 11391 performance and withdrawal risk",
  "student_id": 11391,
  "session_id": "optional-existing-session"
}
```

Response fields: `thread_id`, `status` (`completed` or `pending_approval`),
`intent`, `final_answer`, `agent_outputs`, `citations`, `errors`,
`requires_human_review`, `pending_action`, `approval`, `llm_provider`,
`session_id`.

`POST /agents/execute` accepts `agent` (student_success, academic_performance,
dropout_risk, academic_advisor, reporting, knowledge), `request`, `student_id`.

Prompt-injection patterns are rejected with 422.

## Workflows

All require `workflows:run` (advisor/admin).

| Method | Path | Body |
|---|---|---|
| POST | `/workflows/early-warning` | `student_id?`, `module?`, `limit`, `idempotency_key?` |
| POST | `/workflows/performance-analysis` | `student_id`, `focus`, `idempotency_key?` |
| POST | `/workflows/student-support` | `student_id`, `reason`, `idempotency_key?` |
| POST | `/workflows/institutional-reporting` | `report_type`, `format`, `title?`, `idempotency_key?` |

Early warning selects the highest ML-risk student when no id is given, runs
Student Success + Dropout Risk + Advisor, creates a support case and pauses for
approval. Repeating the same idempotency key returns the original run.

## Cases

| Method | Path | Permission |
|---|---|---|
| GET | `/cases?status=&page=&page_size=` | cases:read |
| GET | `/cases/{case_id}` | cases:read |
| POST | `/cases/{case_id}/review` | cases:review (advisor/admin) |

```json
// POST /cases/{case_id}/review
{"decision": "approved", "notes": "Reviewed evidence; schedule a meeting."}
```

A second review of the same case returns 409. Approval records
`draft_approved: true` and `communication_sent: false` in evidence and writes
an audit entry. The interrupted LangGraph thread is resumed when possible.

## Reports

| Method | Path | Permission |
|---|---|---|
| GET | `/reports` | reports:read |
| POST | `/reports/generate` | reports:generate |
| GET | `/reports/{id}` | reports:read |
| GET | `/reports/{id}/preview` | reports:read |
| GET | `/reports/{id}/download` | reports:read |

Generate body: `{"report_type": "institutional|academic_performance|dropout_risk|student", "format": "csv|pdf", "parameters": {"student_id": 11391}, "title": "..."}`.

## Audit

| Method | Path | Permission |
|---|---|---|
| GET | `/audit/logs?limit=&action=` | audit:read (admin) |

## Rate limiting

A sliding window per client IP (120 requests/minute by default) returns 429
with a structured error. Redis is used when reachable; otherwise the limiter is
per process.
