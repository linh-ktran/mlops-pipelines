PROJECTS := shared aws-sagemaker-pipeline ibm-code-engine-pipeline ibm-watsonx-pipeline

.PHONY: lint format format-check test test-shared test-aws test-code-engine test-watsonx sync ci dashboard clean

sync:
	@for p in $(PROJECTS); do \
		echo "syncing $$p..."; \
		cd $$p && uv sync --extra dev && cd ..; \
	done

lint:
	@for p in $(PROJECTS); do \
		echo "linting $$p..."; \
		cd $$p && uv run ruff check src/ tests/ && cd .. || exit 1; \
	done

format:
	@for p in $(PROJECTS); do \
		cd $$p && uv run ruff format src/ tests/ && cd ..; \
	done

format-check:
	@for p in $(PROJECTS); do \
		cd $$p && uv run ruff format --check src/ tests/ && cd .. || exit 1; \
	done

test: test-shared test-aws test-code-engine test-watsonx

test-shared:
	cd shared && uv run pytest tests/ -v --tb=short

test-aws:
	cd aws-sagemaker-pipeline && uv run pytest tests/ -v --tb=short -k "not sagemaker_deploy and not sagemaker_pipeline"

test-code-engine:
	cd ibm-code-engine-pipeline && uv run pytest tests/ -v --tb=short

test-watsonx:
	cd ibm-watsonx-pipeline && uv run pytest tests/ -v --tb=short

ci: lint format-check test

dashboard:
	cd dashboard && uv sync && uv run streamlit run app.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true

