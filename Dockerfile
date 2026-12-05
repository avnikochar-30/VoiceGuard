
FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src

COPY pyproject.toml requirements.lock ./

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.lock

COPY src/ ./src/
COPY data/ ./data/
COPY dashboard/ ./dashboard/
COPY tests/ ./tests/
COPY benchmarks/ ./benchmarks/

EXPOSE 8000
EXPOSE 8501

CMD ["uvicorn", "voiceguard.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
