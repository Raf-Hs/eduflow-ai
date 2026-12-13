# Responsible AI and Student Data

EduFlow AI is a demonstration platform built on historical, anonymized data.
Its design encodes several responsible-AI commitments.

## Decision support, not decisions

Risk scores are statistical signals at a point in time. They are not
judgments about a student's ability, worth or intent. The platform never
automatically penalizes, excludes or deregisters a student. Advisors make
decisions, and drafts require explicit human approval.

## Protected attributes

Gender, disability, age band, IMD band and region are excluded from model
features. They are retained only to measure subgroup performance (recall,
precision, predicted-positive rate) so disparities can be inspected. Any use
of demographic data for punitive decisions is prohibited.

## Transparency

- Model metadata includes the cutoff, feature list, validation design,
  metrics, calibration decision and dataset hash.
- Every ML prediction exposes the model version and its top SHAP factors.
- Historical outcomes are labelled as historical, separate from prospective
  risk estimates.
- The LLM never invents risk probabilities; it only narrates evidence
  produced by the ML service and Gold layer.

## Privacy and security

- OULAD identifiers are pseudonymous; no re-identification is attempted.
- JWT authentication and role-based authorization protect every data route.
- Secrets are environment variables; no credentials are committed.
- Sensitive actions are recorded in an audit log.

## Limitations and open questions

Risk models trained on historical data can encode historical inequities.
Subgroup evaluation is a check, not a guarantee of fairness. Causation cannot
be inferred from these correlations. Deployment at a real institution would
require local validation, governance review, student consent processes, and
monitoring for feedback loops.
