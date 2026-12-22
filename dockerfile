FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DATA_DIR=/app/data
ENV OUTPUT_DIR=/app/output
ENV LOG_FILE=/app/output/application.log

COPY main.py .
COPY inventory.py .
COPY config.py .
COPY models.py .
COPY validation.py .
COPY reporting.py .

RUN mkdir -p /app/data /app/output

COPY opening_stock.csv transactions.csv physical_stock.csv /app/data/

CMD ["python", "main.py"]
