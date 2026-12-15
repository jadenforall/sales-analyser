FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN mkdir -p /data

COPY sales_analyser/ ./sales_analyser/
COPY tests/ ./tests/
COPY acceptance/ ./acceptance/

ENTRYPOINT ["python", "-m", "sales_analyser"]
