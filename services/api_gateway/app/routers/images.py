import os
import uuid
import aiofiles
from pathlib import Path
from datetime import datetime

from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from PIL import Image as PILImage
import io

from app.database import get_db
from app.models.db import User, ImageTask, TaskStatus
from app.models.schemas import TaskCreateResponse, TaskStatusResponse
from app.auth import get_current_user

router = APIRouter()

MEDIA_DIR      = Path(os.getenv("MEDIA_DIR", "/media"))
MAX_IMAGES     = int(os.getenv("MAX_IMAGES_PER_REQUEST", "3"))
MAX_SIZE_BYTES = int(os.getenv("MAX_FILE_SIZE_MB", "10")) * 1024 * 1024
ALLOWED_TYPES  = {"image/jpeg", "image/png", "image/webp"}


def _validate_image(file: UploadFile, raw: bytes):
    """Проверяем тип, размер и что файл действительно является картинкой."""
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, f"Недопустимый тип: {file.content_type}. Разрешены: JPEG, PNG, WebP")
    if len(raw) > MAX_SIZE_BYTES:
        raise HTTPException(400, f"Файл {file.filename} превышает {MAX_SIZE_BYTES // 1024 // 1024} МБ")
    try:
        PILImage.open(io.BytesIO(raw)).verify()
    except Exception:
        raise HTTPException(400, f"Файл {file.filename} повреждён или не является изображением")


@router.post("/upload", response_model=TaskCreateResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_images(
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not files:
        raise HTTPException(400, "Нужно загрузить хотя бы одно фото")
    if len(files) > MAX_IMAGES:
        raise HTTPException(400, f"Максимум {MAX_IMAGES} фото за раз")

    task_id   = uuid.uuid4()
    input_dir = MEDIA_DIR / "inputs" / str(task_id)
    input_dir.mkdir(parents=True, exist_ok=True)

    saved_paths = []
    for file in files:
        raw = await file.read()
        _validate_image(file, raw)

        ext  = Path(file.filename).suffix.lower() or ".jpg"
        dest = input_dir / f"{uuid.uuid4().hex}{ext}"
        async with aiofiles.open(dest, "wb") as f:
            await f.write(raw)
        saved_paths.append(str(dest))

    # Создаём запись в БД
    task = ImageTask(
        id=task_id,
        user_id=current_user.id,
        status=TaskStatus.PENDING,
        input_paths=",".join(saved_paths),
        image_count=len(saved_paths),
    )
    db.add(task)
    await db.commit()

    # Отправляем задачу в Celery
    from app.celery_client import send_restore_task
    celery_id = send_restore_task(str(task_id), saved_paths)

    task.celery_task_id = celery_id
    task.status = TaskStatus.PROCESSING
    await db.commit()

    return TaskCreateResponse(
        task_id=task_id,
        status=TaskStatus.PROCESSING,
        image_count=len(saved_paths),
        message="Фото приняты в обработку",
    )


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
async def get_status(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ImageTask).where(
            ImageTask.id == task_id,
            ImageTask.user_id == current_user.id,
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Задача не найдена")

    outputs = task.output_paths.split(",") if task.output_paths else None

    return TaskStatusResponse(
        task_id=task.id,
        status=task.status,
        image_count=task.image_count,
        output_paths=outputs,
        error_message=task.error_message,
        created_at=task.created_at,
        finished_at=task.finished_at,
    )


@router.get("/download/{task_id}/{file_index}")
async def download_result(
    task_id: uuid.UUID,
    file_index: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(ImageTask).where(
            ImageTask.id == task_id,
            ImageTask.user_id == current_user.id,
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Задача не найдена")
    if task.status != TaskStatus.DONE:
        raise HTTPException(400, f"Задача ещё не завершена (статус: {task.status})")

    paths = task.output_paths.split(",") if task.output_paths else []
    if file_index >= len(paths):
        raise HTTPException(404, "Файл с таким индексом не существует")

    file_path = Path(paths[file_index])
    if not file_path.exists():
        raise HTTPException(404, "Файл не найден на диске")

    return FileResponse(
        path=file_path,
        filename=f"restored_{file_index + 1}{file_path.suffix}",
        media_type="image/jpeg",
    )


@router.get("/history")
async def get_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Возвращает все задачи текущего пользователя, свежие сначала."""
    from sqlalchemy import desc
    result = await db.execute(
        select(ImageTask)
        .where(ImageTask.user_id == current_user.id)
        .order_by(desc(ImageTask.created_at))
        .limit(50)
    )
    tasks = result.scalars().all()

    return {
        "tasks": [
            {
                "task_id":     str(t.id),
                "status":      t.status.value,
                "image_count": t.image_count,
                "created_at":  t.created_at.isoformat(),
                "finished_at": t.finished_at.isoformat() if t.finished_at else None,
            }
            for t in tasks
        ]
    }
