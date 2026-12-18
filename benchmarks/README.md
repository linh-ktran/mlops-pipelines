# Local benchmark

Runs the same synthetic aFRR dataset through each pipeline on your machine and prints one table.
No cloud credentials are needed.

```bash
python benchmarks/run_benchmark.py --dry-run                      # show what would run
python benchmarks/run_benchmark.py --output benchmarks/RESULTS.md # run all pipelines
python benchmarks/run_benchmark.py --pipelines aws watsonx        # run a subset
python benchmarks/run_benchmark.py --data my.csv                  # your own data (same columns)
```

The runner only uses the standard library. Each pipeline runs in its own `uv` environment through a small
adapter in `adapters/`:

| Adapter | What it runs | What it skips |
|---|---|---|
| `aws.py` | `train_and_log_model` with a temporary MLflow file store | SageMaker, S3 |
| `code_engine.py` | shared feature engineering + shared trainer | Cloud Object Storage (the orchestrator has no local mode) |
| `watsonx.py` | the real DAG executor in local mode (6 steps) | IBM COS, watsonx.ai (mock client) |

## How to read the results

These numbers show that each pipeline works end to end and what its orchestration overhead is.
They are **not** a model-quality ranking:

- the AWS pipeline has its own feature engineering and hyperparameters; the IBM pipelines share `mlops-core`;
- the dataset is synthetic;
- metrics are measured on the validation split that is also used for early stopping (see
  `aws-sagemaker-pipeline/docs/MODEL_CARD.md`);
- wall time is one local run, so it excludes cloud latency, queueing and cost.

See `RESULTS.md` for the last committed run and [`../docs/COMPARISON.md`](../docs/COMPARISON.md) for the
qualitative comparison.
