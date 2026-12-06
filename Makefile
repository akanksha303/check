.PHONY: run test serve docker-build docker-run

run:
	python -m src.Backend.simulation.cli --clients 50 --days 504 --seed 42

test:
	pytest

serve:
	uvicorn src.Backend.main:app --host 0.0.0.0 --port 8000 --reload

docker-build:
	docker build -t yubi-portfolio .

docker-run:
	docker build -t yubi-portfolio . && docker run --rm yubi-portfolio python -m src.Backend.simulation.cli --clients 50 --days 504 --seed 42
