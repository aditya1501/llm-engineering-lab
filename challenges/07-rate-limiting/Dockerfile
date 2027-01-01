# Runs Challenge 07 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/07-rate-limiting/Dockerfile -t llm-lab-07 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/07-rate-limiting && python challenges/07-rate-limiting/experiments/run_benchmark.py --out /tmp/results"]
