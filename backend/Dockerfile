FROM python:3.14.3-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Compose uses this default for the API service.
# The RQ worker intentionally overrides CMD with its own process.
CMD ["sh", "./start.sh"]
