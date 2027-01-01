# Runs Challenge 08 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/08-cost-optimization/Dockerfile -t llm-lab-08 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
COPY datasets/shop_questions ./datasets/shop_questions
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/08-cost-optimization && python challenges/08-cost-optimization/experiments/run_benchmark.py --out /tmp/results"]
