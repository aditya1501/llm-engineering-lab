.PHONY: install test lint services bench-all api-01 api-09 docker-01

install:
	pip install -e ".[dev]"

# Redis and PostgreSQL tests are skipped unless REDIS_URL and POSTGRES_URL are set (see docker-compose.yml)
test:
	pytest

lint:
	ruff check .

services:
	docker compose up -d --wait

# make bench-03, make dataset-03, ...
bench-%:
	python challenges/$*-*/experiments/run_benchmark.py

dataset-%:
	python challenges/$*-*/experiments/build_dataset.py

bench-all: bench-01 bench-02 bench-03 bench-04 bench-05 bench-06 bench-07 bench-08 bench-09 bench-10 bench-11 bench-12

api-01:
	uvicorn halludetect.api:app --reload

api-09:
	uvicorn streaming.api:app --reload

docker-01:
	docker build -f challenges/01-hallucination-detection/Dockerfile -t llm-lab-01 .
	docker run --rm llm-lab-01
