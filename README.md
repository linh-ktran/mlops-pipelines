# MLOps Pipelines

Testing different MLOps techniques and platforms by building the same forecasting pipeline on each one. The point is to compare how they handle deployment, orchestration, and monitoring when you go beyond notebooks.

## The problem

Forecasting French aFRR capacity prices (EUR/MW), up to 4 days ahead. Based on a real production system I worked on.

XGBoost regression, one model per horizon (4 total). Features are lags (1–28 days), rolling stats, exogenous inputs (FCR prices, consumption/gas/spot/solar/wind forecasts), and calendar stuff (French holidays, weekends). Chronological split so there's no leakage. Nothing fancy ML-wise — the interesting part is the infra around it.

## Structure

- **`aws-sagemaker-pipeline/`** — SageMaker + MLflow. Endpoints, Terraform, the whole AWS dance.
- **`ibm-code-engine-pipeline/`** — Code Engine + COS. Plain Python orchestrator, no managed ML service.
- **`ibm-watsonx-pipeline/`** — watsonx.ai + COS. DAG-based, model registry, monitoring.
- **`shared/`** — Common library (`mlops-core`) so I don't copy-paste feature engineering everywhere.

## Shared library

All projects pull from `shared/` as an editable dep:

```toml
dependencies = ["mlops-core[cos]"]

[tool.uv.sources]
mlops-core = { path = "../shared", editable = true }
```

It covers features (cyclical encoding, holidays, lags, rolling stats), training (XGBoost + bias correction), storage (IBM COS), inference, and shared test fixtures.

## Development

There's a Makefile at the root so you don't have to `cd` into each project:

```bash
make sync          # install deps everywhere
make lint          # ruff check
make format        # ruff format (auto-fix)
make test          # all tests
make ci            # lint + format-check + test (same as CI)
make dashboard     # start streamlit
make clean         # nuke __pycache__ etc
```

`bash scripts/ci_local.sh` does roughly the same thing if you prefer that.

## CI & tooling

- GitHub Actions: lint → test → Docker build on push/PR
- Pre-commit: Ruff, gitleaks, no-commit-to-main guard
- Streamlit dashboard for predictions vs actuals, drift heatmap, alerts
- Automated retrain trigger with cooldown logic

## Dashboard

`make dashboard` or:

```bash
cd dashboard && uv sync && uv run streamlit run app.py
```

![Dashboard screenshot](docs/dashboard_screenshot_1.png)
![Dashboard screenshot](docs/dashboard_screenshot_2.png)


