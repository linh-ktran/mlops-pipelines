# Which pipeline for what

I built the same aFRR forecasting job three times. This is what I'd say after doing it. The first table is
what the code in this repo actually does. The second one is my opinion, not a measurement, and I haven't put
prices anywhere because they depend on region and usage. Check the provider pricing pages.

## What each one does

| | AWS SageMaker + MLflow | IBM Code Engine | IBM watsonx.ai |
|---|---|---|---|
| Orchestration | SageMaker Pipelines, started by an EventBridge schedule (`cron(0 2 * * ? *)` by default) | Code Engine jobs on cron: inference daily at 08:00 UTC, training Sundays at 06:00 UTC | Own DAG executor (`pipeline/dag.py`) with per-step status and timing |
| Experiment tracking | MLflow | Nothing, just logs | Metrics end up in the DAG state JSON and the watsonx registry |
| Model registry | MLflow registry, `promote.py` with rollback, `quality_gate.py` | A pickle in COS (`model_latest.pkl` plus a dated copy) | COS pickle plus the watsonx.ai registry (mocked in local mode) |
| Serving | SageMaker endpoint (serverless or real-time, one Terraform variable) and a FastAPI app | Batch only, forecasts go to COS | Online endpoint through Watson Machine Learning |
| Infra as code | Terraform: endpoint, schedule, IAM, CloudWatch alarms | `deploy.sh` around the `ibmcloud ce` CLI | Shell scripts |
| Monitoring | CloudWatch alarms (failed pipeline runs, endpoint 5xx), prediction logging middleware, drift check | Nothing yet, forecast vs actuals is only in its "what's next" list | Forecast vs actuals tracker with MAE and bias alerts (`src/monitoring/tracker.py`) |
| When a step fails | Execution marked failed, alarm fires | Job stops at the first error | Downstream steps are skipped and the state is saved. Re-running starts from scratch, there's no resume |
| Runs offline | Yes, local MLflow store. Tests skip the SageMaker calls | Training code yes, the orchestrator needs COS | Yes, `--local` with local storage and a mock client |
| Shared code | Its own features and training. It lists `mlops-core` as a dependency but never imports it | `mlops-core` | `mlops-core` |

## My take

| | AWS | Code Engine | watsonx.ai |
|---|---|---|---|
| Setup | Heaviest: IAM, Terraform, hosting MLflow, SageMaker concepts | Lightest: one image, one job, two cron subscriptions | In between: watsonx project/space, WML deployment |
| Audit trail | Best: tracked runs, registry, rollback | Worst: a pickle and some logs | Decent: per-step state and registry entries |
| Lock-in | Medium. The model is plain XGBoost, the orchestration and infra are AWS-only | Low. It's a container and a cron | Medium to high. Registry and deployment APIs are IBM-specific |

## How I'd choose

- One batch forecast a day, small team, no need for a registry: Code Engine. There's almost nothing to run.
- Several models, approvals, rollbacks, a real-time API: SageMaker + MLflow. More setup, more control.
- Already on IBM Cloud and you need governance plus an online endpoint: watsonx.ai.
- None of those (multi-cloud, you already have Kubernetes): see the last section.

## What this doesn't tell you

I never load tested anything, so there's nothing here on real cost, latency under load or cold starts.
[`benchmarks/`](../benchmarks/README.md) only measures local overhead on synthetic data. The three pipelines
use different features and hyperparameters, so their metrics can't be ranked. And I haven't done a security
or compliance review of any of the platforms.

## Next

A fourth option would make this more useful: Prefect or Dagster for open source, Vertex AI or Databricks for
managed. I'll do that on its own branch.
