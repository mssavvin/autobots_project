import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Integer, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.database import Base


class TaskStatus(str, enum.Enum):
    PENDING   = "pending"    # задача создана, ждёт воркера
    PROCESSING = "processing" # воркер взял в работу
    DONE      = "done"       # готово, файл доступен
    FAILED    = "failed"     # ошибка обработки


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str]    = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    tasks: Mapped[list["ImageTask"]] = relationship("ImageTask", back_populates="user")


class ImageTask(Base):
    """Одна задача = один батч из 1–3 фотографий."""
    __tablename__ = "image_tasks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[TaskStatus] = mapped_column(SAEnum(TaskStatus), default=TaskStatus.PENDING)

    # Пути к файлам (разделены запятой, до 3 штук)
    input_paths:  Mapped[str | None] = mapped_column(String(1024), nullable=True)
    output_paths: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    image_count: Mapped[int] = mapped_column(Integer, default=1)
    error_message: Mapped[str | None] = mapped_column(String(512), nullable=True)

    created_at: Mapped[datetime]  = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="tasks")
