# Runs Challenge 06 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/06-semantic-caching/Dockerfile -t llm-lab-06 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
COPY datasets/cache_stream ./datasets/cache_stream
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/06-semantic-caching && python challenges/06-semantic-caching/experiments/run_benchmark.py --out /tmp/results"]
