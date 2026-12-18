# MLOps Pipelines

[![CI](https://github.com/linh-ktran/mlops-pipelines/actions/workflows/ci.yml/badge.svg)](https://github.com/linh-ktran/mlops-pipelines/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.12-blue)

The same forecasting problem built on three ML platforms, to compare how each handles deployment,
orchestration and monitoring once you leave the notebook.

| I want to... | Go to |
|---|---|
| Decide which approach fits my case | [`docs/COMPARISON.md`](docs/COMPARISON.md) |
| Run all three pipelines locally, no cloud account | [`benchmarks/`](benchmarks/README.md) |
| Deploy on AWS | [`aws-sagemaker-pipeline/`](aws-sagemaker-pipeline/README.md) |
| See the model's limits | [`aws-sagemaker-pipeline/docs/MODEL_CARD.md`](aws-sagemaker-pipeline/docs/MODEL_CARD.md) |

## The problem

Forecasting French aFRR capacity prices (EUR/MW), up to 4 days ahead. Based on a real production system I
worked on. The data in this repo is **synthetic**.

XGBoost regression, one model per horizon (4 total). Features are lags, rolling statistics, exogenous inputs
(FCR prices, consumption/gas/spot/solar/wind forecasts) and calendar features (French holidays, weekends).
Chronological split. Nothing fancy ML-wise: the interesting part is the infrastructure around it.

## Architecture

```mermaid
flowchart LR
    data[(Raw data)] --> shared
    subgraph shared["shared/ (mlops-core)"]
        feat[Features] --> train[XGBoost training]
        mon[Retrain trigger]
    end
    shared --> ce["IBM Code Engine: cron jobs + COS"]
    shared --> wx["IBM watsonx.ai: DAG executor + registry"]
    data --> aws["AWS: SageMaker Pipelines + MLflow<br/>EventBridge, Terraform, CloudWatch"]
    aws --> dash[Streamlit dashboard]
    ce --> dash
    wx --> dash
```

The AWS pipeline has its own feature engineering and training code (it declares `mlops-core` as a dependency
but does not import it). The two IBM pipelines use `mlops-core`.
This matters when reading any metric comparison; see [`benchmarks/README.md`](benchmarks/README.md).

## Structure

- **`aws-sagemaker-pipeline/`**: SageMaker + MLflow, Terraform, FastAPI serving, model promotion with
  quality gate and rollback.
- **`ibm-code-engine-pipeline/`**: Code Engine + COS. Plain Python orchestrator, no managed ML service.
- **`ibm-watsonx-pipeline/`**: watsonx.ai + COS. DAG executor, model registry, online deployment.
- **`shared/`**: common library (`mlops-core`): features, training, storage, retrain trigger, test fixtures.
- **`benchmarks/`**: local runner that executes all pipelines on the same synthetic dataset.
- **`dashboard/`**: Streamlit app for predictions vs actuals, drift heatmap and alerts.

## Quick start

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
make lint                # ruff in every project
make test                # pytest in every project
make benchmark-dry-run   # show what the benchmark would run
make benchmark           # run all three pipelines locally, write benchmarks/RESULTS.md
make ci                  # same checks as CI
```

Each pipeline has its own README with setup and deploy steps. For the AWS one, `make help` in
`aws-sagemaker-pipeline/` lists the train, promote, rollback, quality-gate and serve targets.

## Shared library

The IBM pipelines use `shared/` as an editable dependency:

```toml
dependencies = ["mlops-core[cos]"]

[tool.uv.sources]
mlops-core = { path = "../shared", editable = true }
```

Rolling statistics in `mlops-core` are shifted so the current target never leaks into its own features.

## Model lifecycle (AWS)

```bash
make quality-gate   # fail unless the latest run meets --max-mae / --max-rmse
make promote        # point the alias at the new version (the previous one is recorded)
make rollback       # restore the previous version; run again to toggle
```

## CI and tooling

- GitHub Actions: lint, tests, benchmark dry run, Docker build on `main`.
- Dependabot for GitHub Actions, uv, Docker and Terraform.
- Pre-commit: Ruff, hygiene hooks, gitleaks.

## Dashboard

```bash
cd dashboard
uv sync
uv run streamlit run app.py
```

![Dashboard screenshot](docs/dashboard_screenshot_1.png)
![Dashboard screenshot](docs/dashboard_screenshot_2.png)

## License

[MIT](LICENSE)
