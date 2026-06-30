import os
from celery import Celery

BROKER = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/1")

# Создаём клиент только для отправки задач (не для их выполнения)
celery_app = Celery("ir_tasks", broker=BROKER, backend=BACKEND)


def send_restore_task(task_id: str, image_paths: list[str]) -> str:
    """Отправляет задачу в очередь воркера и возвращает Celery task id."""
    result = celery_app.send_task(
        "ml_worker.tasks.restore_images",
        args=[task_id, image_paths],
        queue="ml_queue",
    )
    return result.id
