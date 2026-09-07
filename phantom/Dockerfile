FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt

COPY shared /app/shared
COPY phantom /app/phantom

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

RUN mkdir -p /app/models

EXPOSE 8001

CMD ["uvicorn", "phantom.api.main:app", "--host", "0.0.0.0", "--port", "8001"]
