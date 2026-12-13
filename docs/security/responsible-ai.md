# Security and Responsible AI

## Threat model

| Asset | Threat | Control |
|---|---|---|
| Student records | Unauthorized access | JWT auth, RBAC on every route, pseudonymous ids |
| Model outputs | Over-trust / misuse | Decision-support framing, human approval, explanations |
| LLM prompts | Prompt injection via user or retrieved text | Pattern rejection, length bounds, untrusted-content wrapping, tool permission boundaries |
| Credentials | Leakage | Env-only secrets, git-ignored `.env`, no keys in code or logs |
| Actions | Irreversible automated decisions | No send/penalty capability; approval + audit trail |
| Audit trail | Tampering | Append-only application log, admin-only read |

## RBAC

| Capability | viewer | analyst | advisor | admin |
|---|---|---|---|---|
| Dashboard/students/analytics read | ✓ | ✓ | ✓ | ✓ |
| Reports read/generate | | ✓ | ✓ | ✓ |
| Agent chat | | ✓ | ✓ | ✓ |
| Agent execute / workflows | | | ✓ | ✓ |
| Cases read/review | | | ✓ | ✓ |
| Audit logs | | | | ✓ |

Enforced in `require_permission` dependencies and in `AcademicTools` for agent
tool calls.

## PII minimization

- OULAD is already anonymized; no re-identification is attempted.
- API responses expose pseudonymous ids and academic fields only.
- Protected demographic attributes are returned for transparency in the
  student profile but are never model features.
- No raw student data is committed to the repository.

## Responsible AI commitments

1. Risk scores are decision support, never automated consequences.
2. Probabilities come from the trained model; the LLM cannot invent them.
3. Historical outcomes are labelled and separated from prospective estimates.
4. Communication drafts require authorized human approval and are never sent.
5. Fairness is measured by subgroup; limitations are documented.
6. Correlation is not presented as causation.

## Prompt-injection defenses

- `sanitize_user_input` rejects instruction-override patterns and bounds input.
- Retrieved documentation is wrapped in `<untrusted_content>` with a data-only
  instruction.
- Agent tools are fixed, permission-checked and read-only except through
  audited workflows.
- The LLM has no filesystem, shell or network tools.

## Secrets and deployment

- `.env` is ignored; `.env.example` contains placeholders only.
- The default development secret must be replaced (`SECRET_KEY`).
- Demo accounts must be disabled in production (`SEED_DEMO_USERS=false`) in
  favor of an institutional IdP.
- PostgreSQL should use TLS outside the compose network; Redis should be
  password-protected.
- Rate limiting is Redis-backed when Redis is available.

## Audit events

`agent.chat`, `agent.execute`, `workflow.*`, `case.created`, `case.approved`,
`case.rejected`, `report.generated`. Each entry stores actor, resource, details,
IP and timestamp.

## Known residual risks

- In-process checkpointer and rate limiter in multi-worker deployments.
- Statistical group disparities can persist despite excluding protected
  features.
- SQLite dev mode lacks production isolation and encryption.
- Reports are written to the local filesystem; object storage with per-user
  authorization would be required at scale.
