# Agent Orchestration

Code: `backend/app/agents/`, `backend/app/orchestration/`,
`backend/app/tools/`.

## Graph

```mermaid
stateDiagram-v2
    [*] --> plan
    plan --> dispatch
    dispatch --> dispatch: route not empty
    dispatch --> validate: route empty
    validate --> human_review: pending action + approval required
    validate --> finalize: no approval needed
    human_review --> finalize: interrupt resumes with decision
    finalize --> [*]
```

The graph is a LangGraph `StateGraph` compiled with an `InMemorySaver`
checkpointer. Human review uses LangGraph `interrupt()`: the run pauses with a
pending action, the API creates a support case, and case review resumes the
same thread with `Command(resume=...)`.

## Typed state

`AgentState` (backend/app/orchestration/state.py) carries the request, mode,
intent, student id, planned route, current agent, evidence, per-agent outputs,
citations, errors, retry counter, approval requirement, pending action,
approval payload and thread id. Nodes return partial updates; the dispatcher
merges nested evidence and outputs explicitly.

## Routing

The Orchestrator classifies by intent keywords (with an optional LLM structured
classification hook) and builds an ordered route:

- with a student id: Student Success, plus Dropout Risk and/or Academic
  Performance when the request mentions risk or grades;
- workflow mode always adds the Academic Advisor;
- without a student id: Dropout Risk, Reporting and/or Knowledge as relevant;
- knowledge questions append the RAG node.

`/agents/execute` can force an agent; forced routes are prepended and
de-duplicated.

## Agents and tools

| Agent | Tools | Outputs |
|---|---|---|
| Student Success | student profile, at-risk list | concerns, risk band, summary |
| Academic Performance | performance + course stats | course gaps, failed assessments, findings |
| Dropout Risk | prediction service | model probability, band, SHAP factors, version |
| Academic Advisor | prior agent evidence | prioritized interventions, draft, escalation |
| Reporting | institutional overview | executive summary, course comparison |
| Orchestrator | none | intent and route |

Tools are declared in `AcademicTools` with a permission and a mutating flag.
Read-only tools require `students:read`, `analytics:read` or `dashboard:read`.
An unauthorized tool call raises `ToolPermissionError`.

## Grounding rules

- Probability values exist only in the prediction service output and are
  copied verbatim by the Dropout Risk Agent.
- The validator checks that any reported probability is within [0, 1] and that
  pending actions require approval.
- The LLM never computes metrics. With no `OPENAI_API_KEY`, agents use
  deterministic evidence-based templates and the API reports
  `llm_provider: local-deterministic`.

## Human-in-the-loop

The Academic Advisor sets `pending_action` with a communication draft and
`requires_approval: true`. In workflow mode this triggers the interrupt. The
review endpoint records the decision, writes an audit entry, and resumes the
graph. The platform has no send capability; approval only authorizes a human
follow-up.

## Error handling

A failing agent is recorded in `errors` and the workflow continues with the
remaining route. There is one retry counter in state for future retry policies;
the validator surfaces unresolved issues in the final response rather than
inventing success.

## Prompt-injection defenses

User input is length-bounded and rejected if it matches instruction-override
patterns. Retrieved content is wrapped as `<untrusted_content>` with an
explicit instruction to treat it as data. Agent system prompts forbid invented
numbers or policies.
