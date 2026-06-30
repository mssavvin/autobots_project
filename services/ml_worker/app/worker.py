import os
from celery import Celery

BROKER  = os.getenv("CELERY_BROKER_URL",     "redis://redis:6379/0")
BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/1")

app = Celery("ml_worker", broker=BROKER, backend=BACKEND)

app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    worker_prefetch_multiplier=1,   # не брать следующую задачу, пока текущая не готова
)

# Регистрируем задачи
app.autodiscover_tasks(["app"])
