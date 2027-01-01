# Runs Challenge 02 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/02-llm-evaluation/Dockerfile -t llm-lab-02 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
COPY datasets/code_ranking ./datasets/code_ranking
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/02-llm-evaluation && python challenges/02-llm-evaluation/experiments/run_benchmark.py --out /tmp/results"]
