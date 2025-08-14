FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt ./

RUN pip install --no-cache-dir -U pip && \
    pip install --no-cache-dir -r requirements.txt && \
    python -m playwright install --with-deps

COPY . .

ENV PYTHONUNBUFFERED=1

CMD ["python","-c","from app.main import run; run()"]
