# Runs Challenge 09 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/09-streaming/Dockerfile -t llm-lab-09 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/09-streaming && python challenges/09-streaming/experiments/run_benchmark.py --out /tmp/results"]
