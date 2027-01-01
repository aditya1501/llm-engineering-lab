# Runs Challenge 03 tests and the mock benchmark in a clean container.
# Build from the repo root:  docker build -f challenges/03-rag-retrieval/Dockerfile -t llm-lab-03 .
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY shared ./shared
COPY challenges ./challenges
COPY datasets/help_centre ./datasets/help_centre
RUN apt-get update && apt-get install -y --no-install-recommends git && pip install --no-cache-dir -e ".[dev]"
CMD ["sh", "-c", "pytest challenges/03-rag-retrieval && python challenges/03-rag-retrieval/experiments/run_benchmark.py --out /tmp/results"]
