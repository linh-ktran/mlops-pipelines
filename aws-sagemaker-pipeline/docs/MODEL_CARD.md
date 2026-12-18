# Model card: aFRR capacity price forecast

## What it is

An XGBoost regressor (`reg:squarederror`, early stopping after 20 rounds) that predicts
`afrr_capacity_price_up` in EUR/MW, 1 to 4 days ahead. There's one model per horizon (`make train-all`),
and optionally one per hour of the day (`--hour 0..23`). It's registered in MLflow as
`afrr-capacity-price-xgboost`, experiment `capacity-price-forecast`, config in `configs/train_config.json`.

It exists as a worked example of a production ML pipeline: training, registry, serving, monitoring.
It's trained on synthetic data (`make generate-data`), so please don't use it for real bidding.

## Features

Each horizon `h` gets 18 features (`training/feature_engineering.py`):

- target lags of 1, 2, 3, 7, 14 and 28 days, shifted by `lag + h - 1` days so nothing from the forecast window leaks in
- 7-day rolling mean, min and max of the target
- exogenous forecasts: `fcr_price_symmetric`, `consumption_forecast`, `gas_price_forecast`,
  `spot_price_forecast`, `solar_forecast`, `wind_onshore_forecast`, `wind_offshore_forecast`
- `holiday_status` and `weekend_status`

## Training and evaluation

The last 20% of rows (`test_size`) is the validation set, split chronologically with no shuffling.
After training, the mean validation residual is added to the predictions as a bias correction, and
predictions are clipped at 0. MLflow gets `mae`, `rmse`, `bias_correction`, `best_iteration` and the params.

One thing to be aware of: that same validation set is used for early stopping, for the bias correction and
for the reported metrics. So `mae` and `rmse` are optimistic. For an honest number you'd need a separate
test period.

## Lifecycle

| Step | Command |
|------|---------|
| Compare versions | `make compare` |
| Quality gate on the latest run | `make quality-gate MAX_MAE=<eur_mw> [MAX_RMSE=<eur_mw>]` |
| Promote a version | `make promote VERSION=4 ALIAS=production` |
| Roll back an alias | `make rollback ALIAS=production` |
| Data drift report | `make drift-check` |

The gate thresholds aren't hard-coded. Pick them from your own baseline.

## Serving and monitoring

`/predict` (FastAPI or the SageMaker container) returns `{"predictions": [...], "unit": "EUR/MW"}`, negatives
clipped to 0. `PredictionLoggingMiddleware` writes one JSON log line per request (correlation ID, latency,
status, truncated input) and sets `X-Correlation-ID` and `X-Latency-Ms` headers. Set
`LOG_PREDICTION_INPUTS=false` to redact inputs, or `ENABLE_CLOUDWATCH_METRICS=true` to emit CloudWatch metrics
under `MLOps/Predictions`. Drift is checked with Evidently against a reference dataset (`make drift-check`).

## Limitations

- Synthetic data, so the metrics say nothing about real market performance.
- Only the `up` price is modelled. `afrr_capacity_price_down` is generated but unused.
- The features are specific to this AWS pipeline. The IBM pipelines use a different shared feature set, so
  their metrics aren't comparable (see [`../../docs/COMPARISON.md`](../../docs/COMPARISON.md)).
