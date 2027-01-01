# Runs Challenge 05 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/05-prompt-injection/Dockerfile -t llm-lab-05 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
COPY datasets/injection ./datasets/injection
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/05-prompt-injection && python challenges/05-prompt-injection/experiments/run_benchmark.py --out /tmp/results"]
