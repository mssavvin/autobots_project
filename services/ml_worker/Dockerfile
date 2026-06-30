FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libsm6 libxext6 libxrender-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Устанавливаем PyTorch CPU-версию через официальное зеркало PyTorch
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

RUN mkdir -p /weights

CMD ["celery", "-A", "app.worker", "worker", "--loglevel=info", "-Q", "ml_queue", "--concurrency=1"]