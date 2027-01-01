# Runs Challenge 11 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/11-fault-tolerance/Dockerfile -t llm-lab-11 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/11-fault-tolerance && python challenges/11-fault-tolerance/experiments/run_benchmark.py --out /tmp/results"]
