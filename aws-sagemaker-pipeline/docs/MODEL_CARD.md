# Model Card: aFRR Capacity Price Forecast (XGBoost)

## Model details

| | |
|---|---|
| Registered model | `afrr-capacity-price-xgboost` (MLflow registry) |
| Experiment | `capacity-price-forecast` |
| Algorithm | XGBoost regressor (`reg:squarederror`, early stopping 20 rounds) |
| Target | `afrr_capacity_price_up` (EUR/MW) |
| Forecast horizons | 1-4 days ahead, one model per horizon (`make train-all`) |
| Optional split | One model per hour of day (`--hour 0..23`) |
| Config | `configs/train_config.json` |

## Intended use

Day-ahead style forecasting of aFRR capacity prices as a worked example of a production ML pipeline (training, registry, serving, monitoring). It is a **demo/benchmark model trained on synthetic data** (`make generate-data`). Do not use it for real bidding or trading decisions.

## Inputs

Each horizon `h` uses 18 features (see `training/feature_engineering.py`):

- Target lags of 1, 2, 3, 7, 14 and 28 days, shifted by `(lag + h - 1)` days so nothing from the forecast window leaks in
- 7-day rolling mean, min and max of the target
- Exogenous forecasts: `fcr_price_symmetric`, `consumption_forecast`, `gas_price_forecast`, `spot_price_forecast`, `solar_forecast`, `wind_onshore_forecast`, `wind_offshore_forecast`
- Calendar flags: `holiday_status`, `weekend_status`

## Training and evaluation

- Chronological split: the last 20% of rows (`test_size`) is the validation set, never shuffled.
- A bias correction (mean validation residual) is added to predictions, which are then clipped at 0.
- Logged to MLflow: `mae`, `rmse`, `bias_correction`, `best_iteration`, plus params.

Known limitation: the validation set is used for early stopping, for the bias correction **and** for the reported metrics, so `mae` / `rmse` are optimistic. For an unbiased estimate, hold out a separate test period.

## Lifecycle controls

| Step | Command |
|------|---------|
| Compare versions | `make compare` |
| Quality gate on latest run | `make quality-gate MAX_MAE=<eur_mw> [MAX_RMSE=<eur_mw>]` |
| Promote a version | `make promote VERSION=4 ALIAS=production` |
| Roll back an alias | `make rollback ALIAS=production` |
| Data drift report | `make drift-check` |

Choose the gate thresholds from your own baseline; none are hard-coded.

## Serving and monitoring

- FastAPI `/predict` (or the SageMaker container) returns `{"predictions": [...], "unit": "EUR/MW"}`; negative outputs are clipped to 0.
- `PredictionLoggingMiddleware` logs a JSON line per prediction request (correlation ID, latency, status, truncated input) and adds `X-Correlation-ID` / `X-Latency-Ms` headers. Set `LOG_PREDICTION_INPUTS=false` to redact inputs and `ENABLE_CLOUDWATCH_METRICS=true` to emit CloudWatch metrics (`MLOps/Predictions`).
- Drift is checked with Evidently against a reference dataset (`make drift-check`).

## Limitations

- Synthetic data: metrics say nothing about real market performance.
- Single target (`up`); `afrr_capacity_price_down` is generated but not modelled.
- Features and horizon logic are specific to this repo's AWS pipeline; the IBM pipelines use a different, shared feature set, so metrics are not directly comparable (see `docs/COMPARISON.md`).
