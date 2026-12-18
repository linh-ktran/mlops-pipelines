# MLOps Pipelines

[![CI](https://github.com/linh-ktran/mlops-pipelines/actions/workflows/ci.yml/badge.svg)](https://github.com/linh-ktran/mlops-pipelines/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.12-blue)

Testing different MLOps techniques and platforms by building the same forecasting pipeline on each one.
The point is to compare how they handle deployment, orchestration and monitoring once you're past the notebook.

Short version of what I found is in [`docs/COMPARISON.md`](docs/COMPARISON.md). If you want to try it without
a cloud account, [`benchmarks/`](benchmarks/README.md) runs all three locally.

## The problem

Forecasting French aFRR capacity prices (EUR/MW), up to 4 days ahead. It's based on a real production system
I worked on, but the data here is synthetic.

XGBoost regression, one model per horizon (4 in total). Features are lags, rolling stats, exogenous inputs
(FCR prices, consumption/gas/spot/solar/wind forecasts) and calendar stuff (French holidays, weekends).
Chronological split. Nothing fancy on the ML side, the interesting part is the infra around it.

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

Worth knowing: the AWS pipeline has its own feature and training code. It lists `mlops-core` as a dependency
but never imports it. Only the two IBM pipelines use the shared lib, so don't read too much into metric
differences between them (more in [`benchmarks/README.md`](benchmarks/README.md)).

## Structure

- `aws-sagemaker-pipeline/`: SageMaker + MLflow, Terraform, FastAPI serving, promotion with a quality gate and rollback.
- `ibm-code-engine-pipeline/`: Code Engine + COS. Plain Python orchestrator, no managed ML service.
- `ibm-watsonx-pipeline/`: watsonx.ai + COS. DAG executor, model registry, online deployment.
- `shared/`: the common lib (`mlops-core`) so I don't copy-paste feature engineering. Features, training, storage, retrain trigger, test fixtures.
- `benchmarks/`: runs all pipelines locally on the same synthetic data.
- `dashboard/`: Streamlit app for predictions vs actuals, drift heatmap and alerts.

## Quick start

You need Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
make lint                # ruff in every project
make test                # pytest in every project
make benchmark-dry-run   # print what the benchmark would run
make benchmark           # run all three pipelines, write benchmarks/RESULTS.md
make ci                  # same checks as CI
```

Setup and deploy steps are in each pipeline's own README. The AWS Makefile has the train, promote, rollback,
quality-gate and serve targets.

## Shared library

The IBM pipelines pull in `shared/` as an editable dependency:

```toml
dependencies = ["mlops-core[cos]"]

[tool.uv.sources]
mlops-core = { path = "../shared", editable = true }
```

The rolling stats are shifted so a row's own target never ends up in its features.

## Model lifecycle (AWS)

From `aws-sagemaker-pipeline/`:

```bash
make quality-gate MAX_MAE=8          # exit 1 if the latest run is worse than that
make promote VERSION=4 ALIAS=production
make rollback ALIAS=production       # run it again to flip back
```

Promoting remembers which version the alias had before, that's what rollback uses.

## CI and tooling

- GitHub Actions: lint, tests, a benchmark dry run, and Docker builds on `main`
- Dependabot for Actions, uv, Docker and Terraform
- Pre-commit with Ruff, the usual hygiene hooks and gitleaks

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
