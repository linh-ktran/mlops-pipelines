# Local benchmark results

Generated 2026-12-18 10:50 UTC by `benchmarks/run_benchmark.py`.

| Pipeline | MAE (EUR/MW) | RMSE (EUR/MW) | Wall time (s) | What was measured |
|---|---|---|---|---|
| aws-sagemaker | 6.44 | 8.00 | 2.9 | features, XGBoost, MLflow tracking and model logging |
| ibm-code-engine | 6.39 | 7.94 | 0.3 | shared features and trainer only, no COS reads or writes |
| ibm-watsonx | 6.39 | 7.94 | 0.2 | whole training DAG (load to register) on local storage and the mock watsonx client |

## Caveats

Same data, same target (`afrr_capacity_price_up`), same exogenous columns, 80/20 chronological split.
That's where the similarity ends:

- This is not a fair model comparison. The AWS pipeline has its own features (daily lags, 7-day rolling stats)
  and its own hyperparameters (200 trees, lr 0.02). The two IBM pipelines use `mlops-core` (hourly lags,
  24/72/168h rolling stats, calendar features, 500 trees, lr 0.05). Warm-up rows differ, so the validation
  windows differ too.
- The data is synthetic and mostly noise on top of a daily pattern. MAE/RMSE only tell you each pipeline runs.
- Wall time is a single local run of the pipeline itself, without imports. It shows orchestration overhead
  (MLflow logging, DAG bookkeeping) and nothing about cloud latency, queueing or cost.

