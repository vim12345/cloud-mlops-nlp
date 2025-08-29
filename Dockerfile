# syntax=docker/dockerfile:1

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TOKENIZERS_PARALLELISM=false

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        git \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
        --index-url https://download.pytorch.org/whl/cpu

COPY app ./app
COPY web ./web

EXPOSE 80

ENV APP_HOME=/app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "80"]
