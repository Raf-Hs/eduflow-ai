# Contributing to EduFlow AI

Thanks for your interest. This project is a portfolio-grade reference
implementation, and contributions that improve correctness, accessibility or
documentation are welcome.

## Development setup

1. Fork and clone the repository.
2. Create a virtual environment and install dev dependencies:
   `pip install -r backend/requirements/dev.txt`
3. Download and process the dataset:
   `python -m pipelines.run_pipeline`
4. Build features and train the model:
   `python -m ml.features.build_features && python -m ml.training.train`
5. Install frontend dependencies: `cd frontend && npm install`

## Before opening a pull request

Run the same checks CI runs:

```bash
ruff check .
mypy backend/app
pytest
cd frontend && npm run test && npm run build
```

## Guidelines

- Keep changes focused and add tests for new behavior.
- Never commit `.env`, API keys, raw OULAD data or model binaries.
- Do not use protected demographic attributes as model features. They may be
  used only for fairness evaluation.
- Any agent change must preserve the rule that the LLM never invents risk
  probabilities.
- New tools must declare a permission and whether they mutate state.
- Update documentation when behavior changes.

## Commit style

Conventional prefixes are appreciated: `feat:`, `fix:`, `docs:`, `test:`,
`chore:`, `refactor:`.

## Reporting issues

Use GitHub issues for bugs and feature requests. For security issues follow
[SECURITY.md](SECURITY.md) instead of opening a public issue.
