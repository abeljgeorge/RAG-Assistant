# BAKA Policy Assistant — Project Documentation

The complete record of the BAKA Policy Assistant. It covers what the assistant
is, how each step works, what was built when and why, how it is evaluated,
which models it uses, and how to run and deploy it.

All times are India Standard Time (IST, UTC+5:30) unless marked UTC.

| # | Document | Read it for |
|---|---|---|
| 1 | [Project overview](01_project_overview.md) | Goal, documents covered, design rules, repository map, how to run |
| 2 | [Pipeline](02_pipeline.md) | Each step (load, chunk, embed, retrieve, generate, fallback): what, why, how, settings |
| 3 | [Timeline and decisions](03_timeline_and_decisions.md) | Chronological log of each step and decision, what changed, and problems hit |
| 4 | [Evals and models](04_evals_and_models.md) | How quality is measured, the 30-question set, scores so far, model choices and quotas |
| 5 | [Deployment and operations](05_deployment_and_operations.md) | Streamlit Community Cloud, API keys in TOML, re-indexing, quotas, troubleshooting |
| 6 | [Open items](06_open_items.md) | What is not done yet, known weaknesses, next steps |
| 7 | [**Decision log**](07_decision_log.md) | **Every decision (D-001…), who made it, alternatives, the reason, and its status** |

**Rule:** a new decision goes into the decision log, with its reason, in the
same change that implements it.

Related files at the repository root:

- `DESIGN.md`: the engineering design, the *how* (invariants, data model,
  contracts, failure policy, prompt).
- `README.md`: short project summary and quick start.
