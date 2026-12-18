# Comparing the three pipelines

One problem (aFRR capacity-price forecasting), three ways to run it in production.
Everything in the "Facts" column comes from the code in this repo. The "My assessment" rows are
opinions based on building these, not measurements. No prices are quoted: check each provider's
pricing page for your region and usage.

## Facts from the repo

| | AWS SageMaker + MLflow | IBM Code Engine | IBM watsonx.ai |
|---|---|---|---|
| Orchestration | SageMaker Pipelines (`sagemaker/pipeline.py`), triggered by an EventBridge Scheduler (`cron(0 2 * * ? *)` by default) | Code Engine jobs triggered by cron subscriptions (inference daily 08:00 UTC, training Sunday 06:00 UTC) | Own DAG executor (`pipeline/dag.py`, `orchestrator.py`) with topological order, per-step status and timing |
| Experiment tracking | MLflow (runs, metrics, model registry with aliases) | None, metrics are logged only | Metrics in DAG state JSON and in the watsonx.ai registry |
| Model registry / promotion | MLflow registry, `promote.py` (with rollback) and `quality_gate.py` | Pickle in COS (`model_latest.pkl` + dated copy) | COS pickle + watsonx.ai registry (mock client in local mode) |
| Serving | SageMaker endpoint (serverless or real-time, switch in Terraform) and a FastAPI app | Batch only, forecasts written to COS | Online REST endpoint through Watson Machine Learning |
| Infrastructure as code | Terraform (`infra/terraform`): endpoint, schedule, IAM, CloudWatch alarms | Shell script (`scripts/deploy.sh`) around the `ibmcloud ce` CLI | Shell scripts (`scripts/deploy*.sh`) |
| Monitoring | CloudWatch alarms (failed pipeline executions, endpoint 5xx), prediction-logging middleware, drift module | None implemented (forecast-vs-actuals is listed as a future step in its README) | Forecast-vs-actuals tracker with MAE/bias alerts (`src/monitoring/tracker.py`); OpenScale is listed as a future option |
| Failure handling | Pipeline execution marked failed, alarm | Job stops at the first error | Downstream steps skipped, DAG state saved. A re-run starts from scratch (no resume) |
| Works offline | Yes: local MLflow file store, tests skip the SageMaker calls | Partly: the orchestrator needs COS, the training code does not | Yes: `--local` mode with local storage and a mock watsonx client |
| Shared code | Own feature engineering and training (`mlops-core` declared but not imported) | `mlops-core` | `mlops-core` |

## My assessment (qualitative)

| | AWS SageMaker + MLflow | IBM Code Engine | IBM watsonx.ai |
|---|---|---|---|
| Setup effort | High: IAM, Terraform, MLflow hosting, SageMaker concepts | Low: one image, one job, two cron subscriptions | Medium: watsonx.ai project/space, WML deployment |
| Moving parts to operate | Many (but mostly managed) | Few | Medium |
| Reproducibility and audit trail | Strongest: tracked runs, registry, rollback | Weakest: a pickle and logs | Good: per-step state and registry entries |
| Vendor lock-in | Medium: the model and code are plain XGBoost/Python, the orchestration and infra are AWS-specific | Low: it is a container plus cron | Medium to high: registry and deployment APIs are IBM-specific |
| Fits when | A team needs governed promotion, online serving and alarms | A single model with a batch forecast and a small team | An organisation already standardised on IBM and wants governance features |

## Decision guide

- **One batch forecast per day, small team, no need for a registry** → Code Engine style. The least to run.
- **Several models, approvals, rollbacks, real-time API** → SageMaker + MLflow. Most setup, most control.
- **Already on IBM Cloud and need governance and an online endpoint** → watsonx.ai.
- **None of the above fits** (multi-cloud, existing Kubernetes) → see the open question below.

## What this repo does not tell you

- Real cost, latency under load, and cold-start behaviour: nothing here was load-tested.
  `benchmarks/` only measures local orchestration overhead on synthetic data.
- Model quality differences: the three pipelines do not share feature engineering and hyperparameters,
  so their metrics cannot be ranked. See [`benchmarks/README.md`](../benchmarks/README.md).
- Security and compliance review of each platform.

## Open question

A fourth option (an open-source orchestrator such as Prefect or Dagster, or a managed platform such as
Vertex AI or Databricks) would make the comparison more useful. It is planned for a separate branch.
