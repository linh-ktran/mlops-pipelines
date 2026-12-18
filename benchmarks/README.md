# Local benchmark

Runs the same synthetic dataset through all three pipelines on your machine, no cloud account needed,
and prints one table.

```bash
python benchmarks/run_benchmark.py --dry-run                       # just print the commands
python benchmarks/run_benchmark.py --output benchmarks/RESULTS.md  # run everything
python benchmarks/run_benchmark.py --pipelines aws watsonx         # only some of them
python benchmarks/run_benchmark.py --data my.csv                   # your own data, same columns
```

The runner only needs the standard library. Each pipeline runs in its own `uv` env through a small
adapter in `adapters/`:

- `aws.py` calls `train_and_log_model` with a temporary MLflow file store. No SageMaker, no S3.
- `code_engine.py` runs the shared feature code and trainer. The orchestrator has no local mode and needs
  COS, so I skip it.
- `watsonx.py` runs the real DAG executor in local mode, with a mock watsonx client.

## Reading the numbers

Don't use them to rank the pipelines on accuracy. The AWS pipeline has its own features and
hyperparameters, the IBM ones share `mlops-core`, the data is synthetic, and the validation split also
drives early stopping (see the [model card](../aws-sagemaker-pipeline/docs/MODEL_CARD.md)). Wall time is one
local run, so it says nothing about cloud latency or cost.

What it does tell you: each pipeline runs end to end, and roughly how much overhead the orchestration adds.

Last run is in [`RESULTS.md`](RESULTS.md). For the non-numeric comparison see
[`../docs/COMPARISON.md`](../docs/COMPARISON.md).
