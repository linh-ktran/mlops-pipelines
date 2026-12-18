.PHONY: help lint test benchmark benchmark-dry-run ci

PROJECTS := shared aws-sagemaker-pipeline ibm-code-engine-pipeline ibm-watsonx-pipeline

help:
	@echo "lint               ruff check + format check in every project"
	@echo "test               pytest in every project"
	@echo "benchmark          run the local benchmark and write benchmarks/RESULTS.md"
	@echo "benchmark-dry-run  print the benchmark commands without running them"
	@echo "ci                 full local CI (scripts/ci_local.sh)"

lint:
	@for p in $(PROJECTS); do \
		echo "== $$p"; \
		(cd $$p && unset VIRTUAL_ENV && uv sync --extra dev -q && uv run ruff check src/ tests/ && uv run ruff format --check src/ tests/) || exit 1; \
	done
	uvx ruff check benchmarks && uvx ruff format --check benchmarks

test:
	@for p in $(PROJECTS); do \
		echo "== $$p"; \
		extra=""; [ "$$p" = "aws-sagemaker-pipeline" ] && extra='-k "not sagemaker_deploy and not sagemaker_pipeline"'; \
		(cd $$p && unset VIRTUAL_ENV && uv sync --extra dev -q && eval uv run python -m pytest tests/ -q -W ignore $$extra) || exit 1; \
	done

benchmark:
	python3 benchmarks/run_benchmark.py --output benchmarks/RESULTS.md

benchmark-dry-run:
	python3 benchmarks/run_benchmark.py --dry-run

ci:
	bash scripts/ci_local.sh
