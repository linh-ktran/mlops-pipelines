# Local benchmark results

Generated 2026-12-16 10:35 UTC by `benchmarks/run_benchmark.py`.

| Pipeline | MAE (EUR/MW) | RMSE (EUR/MW) | Wall time (s) | What was measured |
|---|---|---|---|---|
| aws-sagemaker | 6.44 | 8.00 | 3.4 | feature engineering + XGBoost + MLflow tracking and model logging |
| ibm-code-engine | 6.39 | 7.94 | 0.7 | shared features + shared trainer; COS reads/writes are not exercised (needs credentials) |
| ibm-watsonx | 6.39 | 7.94 | 0.5 | full training DAG (load, features, train, evaluate, save, register) on local storage and the mock watsonx client |

## Caveats

- Same synthetic dataset, same target (`afrr_capacity_price_up`), same exogenous columns, chronological 80/20 split.
- **Not a like-for-like model comparison.** The AWS pipeline uses day-horizon lags, 7-day rolling stats, and its
  own hyperparameters (200 trees, lr 0.02). The IBM pipelines share `mlops-core` (hourly lags, 24/72/168h rolling
  stats, calendar features, 500 trees, lr 0.05). Validation windows therefore differ slightly.
- Synthetic data is mostly noise around a daily pattern, so MAE/RMSE mainly show each pipeline works end to end.
- Wall time covers the pipeline run only (not interpreter start-up or imports) on a single local run. It reflects
  orchestration overhead (MLflow logging, DAG bookkeeping), not cloud latency, queueing or cost.

