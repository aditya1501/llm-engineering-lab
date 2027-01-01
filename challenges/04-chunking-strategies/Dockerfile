# Runs Challenge 04 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/04-chunking-strategies/Dockerfile -t llm-lab-04 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
COPY datasets/policies ./datasets/policies
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/04-chunking-strategies && python challenges/04-chunking-strategies/experiments/run_benchmark.py --out /tmp/results"]
