import os
import logging
import shutil
from pathlib import Path
from datetime import datetime

from app.worker import app
from app.model_loader import get_model

logger = logging.getLogger(__name__)

MEDIA_DIR = Path(os.getenv("MEDIA_DIR", "/media"))
DATABASE_URL = os.getenv("DATABASE_URL", "")


@app.task(name="ml_worker.tasks.restore_images", bind=True, max_retries=3)
def restore_images(self, task_id: str, input_paths: list[str]):
    logger.info(f"[{task_id}] Начинаем обработку {len(input_paths)} фото")

    output_dir = MEDIA_DIR / "results" / task_id
    output_dir.mkdir(parents=True, exist_ok=True)

    output_paths = []

    try:
        model = get_model()

        for idx, src_path in enumerate(input_paths):
            src = Path(src_path)
            if not src.exists():
                raise FileNotFoundError(f"Входной файл не найден: {src_path}")

            dest = output_dir / f"result_{idx + 1}{src.suffix}"

            if model is None:
                shutil.copy2(src, dest)
                logger.info(f"[{task_id}] Заглушка: скопирован файл {src.name}")
            else:
                # ── РЕАЛЬНЫЙ ИНФЕРЕНС ────────────────────────────────────────
                # import torch
                # from PIL import Image
                # import torchvision.transforms as T
                #
                # img = Image.open(src).convert("RGB")
                # transform = T.Compose([T.ToTensor()])
                # tensor = transform(img).unsqueeze(0)
                #
                # with torch.no_grad():
                #     output = model(tensor)
                #
                # result_img = T.ToPILImage()(output.squeeze(0).clamp(0, 1))
                # result_img.save(dest, quality=95)
                pass

            output_paths.append(str(dest))

        _update_task_db(task_id, status="done", output_paths=output_paths)
        logger.info(f"[{task_id}] Готово. Результаты: {output_paths}")

    except Exception as exc:
        logger.error(f"[{task_id}] Ошибка: {exc}")
        _update_task_db(task_id, status="failed", error=str(exc))
        raise self.retry(exc=exc, countdown=10)

    return output_paths


def _update_task_db(task_id: str, status: str, output_paths=None, error=None):
    """Синхронное обновление статуса задачи в PostgreSQL."""
    try:
        import psycopg2

        # Маппинг строк в значения enum которые понимает PostgreSQL
        status_map = {
            "done":       "DONE",
            "failed":     "FAILED",
            "processing": "PROCESSING",
            "pending":    "PENDING",
        }
        pg_status = status_map.get(status, status)

        conn = psycopg2.connect(DATABASE_URL.replace("+asyncpg", ""))
        cur  = conn.cursor()

        if status == "done":
            cur.execute(
                """UPDATE image_tasks
                   SET status = %s::taskstatus, output_paths = %s, finished_at = %s
                   WHERE id = %s::uuid""",
                (pg_status, ",".join(output_paths or []), datetime.utcnow(), task_id),
            )
        else:
            cur.execute(
                """UPDATE image_tasks
                   SET status = %s::taskstatus, error_message = %s, finished_at = %s
                   WHERE id = %s::uuid""",
                (pg_status, error, datetime.utcnow(), task_id),
            )

        conn.commit()
        cur.close()
        conn.close()
        logger.info(f"[{task_id}] Статус в БД обновлён: {pg_status}")

    except Exception as e:
        logger.error(f"Не удалось обновить БД для задачи {task_id}: {e}")