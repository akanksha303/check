FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_ROOT_USER_ACTION=ignore

WORKDIR /app

COPY pyproject.toml ./
COPY src ./src
RUN pip install --upgrade pip && pip install .

COPY tests ./tests
COPY README.md SUBMISSION.md ./

EXPOSE 8000

//Write

CMD ["sh", "-c", "uvicorn src.Backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]