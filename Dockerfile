FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install pinned dependencies first for layer caching
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install .

# Copy source and test suite
COPY src ./src
COPY tests ./tests
COPY README.md SUBMISSION.md ./

EXPOSE 8000

# Default command runs the invariant/e2e test suite and starts the FastAPI server
CMD ["sh", "-c", "pytest -q && uvicorn src.main:app --host 0.0.0.0 --port 8000"]