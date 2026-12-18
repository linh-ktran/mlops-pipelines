"""Generate the shared benchmark dataset (runs in the aws-sagemaker-pipeline environment)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true", help="Print the target path without writing")
    args = parser.parse_args()

    if args.dry_run:
        print(f"[dry-run] would write synthetic dataset to {args.out}")
        return

    sys.path.insert(0, str(args.project_dir))
    from scripts.generate_sample_data import generate_sample_data

    args.out.parent.mkdir(parents=True, exist_ok=True)
    df = generate_sample_data()
    df.to_csv(args.out)
    print(f"Generated {len(df)} rows -> {args.out}")


if __name__ == "__main__":
    main()
