"""Run the same synthetic aFRR dataset through each pipeline locally and print one comparison table.

Each pipeline runs in its own uv environment via a small adapter (benchmarks/adapters/).
No cloud credentials are needed: AWS uses a local MLflow file store, Code Engine skips Cloud Object
Storage, and watsonx uses its built-in local mode.

Usage:
    python benchmarks/run_benchmark.py --dry-run
    python benchmarks/run_benchmark.py --output benchmarks/RESULTS.md
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTERS = ROOT / "benchmarks" / "adapters"

PIPELINES = {
    "aws": ("aws-sagemaker-pipeline", "aws.py"),
    "code-engine": ("ibm-code-engine-pipeline", "code_engine.py"),
    "watsonx": ("ibm-watsonx-pipeline", "watsonx.py"),
}

CAVEATS = """\
- Same synthetic dataset, same target (`afrr_capacity_price_up`), same exogenous columns, chronological 80/20 split.
- **Not a like-for-like model comparison.** The AWS pipeline uses day-horizon lags, 7-day rolling stats, and its
  own hyperparameters (200 trees, lr 0.02). The IBM pipelines share `mlops-core` (hourly lags, 24/72/168h rolling
  stats, calendar features, 500 trees, lr 0.05). Validation windows therefore differ slightly.
- Synthetic data is mostly noise around a daily pattern, so MAE/RMSE mainly show each pipeline works end to end.
- Wall time covers the pipeline run only (not interpreter start-up or imports) on a single local run. It reflects
  orchestration overhead (MLflow logging, DAG bookkeeping), not cloud latency, queueing or cost.
"""


def run(cmd: list[str], dry_run: bool) -> int:
    print("$", " ".join(cmd))
    if dry_run:
        return 0
    return subprocess.run(cmd, check=False).returncode


def adapter_cmd(project: str, adapter: str, data: Path, out: Path, extra: list[str]) -> list[str]:
    project_dir = ROOT / project
    return [
        "uv", "run", "--project", str(project_dir), "python", str(ADAPTERS / adapter),
        "--data", str(data), "--out", str(out), "--project-dir", str(project_dir), *extra,
    ]  # fmt: skip


def render_table(results: list[dict]) -> str:
    lines = [
        "| Pipeline | MAE (EUR/MW) | RMSE (EUR/MW) | Wall time (s) | What was measured |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['pipeline']} | {r['metrics']['mae']:.2f} | {r['metrics']['rmse']:.2f} "
            f"| {r['wall_seconds']:.1f} | {r['scope']} |"
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--pipelines", nargs="+", choices=sorted(PIPELINES), default=sorted(PIPELINES))
    parser.add_argument("--data", type=Path, help="CSV to use (default: generate the synthetic dataset)")
    parser.add_argument("--output", type=Path, help="Write the Markdown report to this file")
    parser.add_argument("--dry-run", action="store_true", help="Print the commands without running them")
    args = parser.parse_args()

    results: list[dict] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        data = args.data.resolve() if args.data else tmp_dir / "benchmark.csv"

        if not args.data:
            aws_dir = ROOT / PIPELINES["aws"][0]
            gen = [
                "uv", "run", "--project", str(aws_dir), "python", str(ADAPTERS / "generate_data.py"),
                "--project-dir", str(aws_dir), "--out", str(data),
                *(["--dry-run"] if args.dry_run else []),
            ]  # fmt: skip
            if run(gen, dry_run=False) != 0:
                return 1

        for name in args.pipelines:
            project, adapter = PIPELINES[name]
            out = tmp_dir / f"{name}.json"
            extra = ["--dry-run"] if args.dry_run else []
            if run(adapter_cmd(project, adapter, data, out, extra), dry_run=False) != 0:
                print(f"!! {name} failed", file=sys.stderr)
                return 1
            if not args.dry_run:
                results.append(json.loads(out.read_text()))

    if args.dry_run:
        print("\n[dry-run] nothing was trained or written")
        return 0

    report = (
        f"# Local benchmark results\n\nGenerated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by "
        f"`benchmarks/run_benchmark.py`.\n\n{render_table(results)}\n\n## Caveats\n\n{CAVEATS}"
    )
    print("\n" + report)
    if args.output:
        args.output.write_text(report + "\n")
        print(f"\nWritten to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
