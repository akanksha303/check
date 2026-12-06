FROM python:3.12.8-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /app

COPY pyproject.toml ./
COPY src/Backend ./src/Backend
RUN pip install --no-cache-dir ".[dev]"

COPY tests ./tests
COPY README.md SUBMISSION.md ./

EXPOSE 8000

CMD ["python", "-m", "src.Backend.simulation.cli", "--clients", "50", "--days", "504", "--seed", "42"]
