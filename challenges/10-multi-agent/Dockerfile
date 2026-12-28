# Runs Challenge 10 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/10-multi-agent/Dockerfile -t llm-lab-10 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
COPY datasets/support_tasks ./datasets/support_tasks
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/10-multi-agent && python challenges/10-multi-agent/experiments/run_benchmark.py --out /tmp/results"]
