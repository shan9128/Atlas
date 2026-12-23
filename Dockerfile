
FROM python:3.14-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV ATLAS_TRACING_ENABLED=false

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY atlas/ ./atlas/
COPY data/ ./data/

RUN mkdir -p database logs

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "atlas.api:app", "--host", "0.0.0.0", "--port", "8000"]
