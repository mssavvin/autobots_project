from pydantic import BaseModel, EmailStr
from uuid import UUID
from datetime import datetime
from app.models.db import TaskStatus


# ── Users ───────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ── Image Tasks ─────────────────────────────────────────────────

class TaskCreateResponse(BaseModel):
    task_id: UUID
    status: TaskStatus
    image_count: int
    message: str


class TaskStatusResponse(BaseModel):
    task_id: UUID
    status: TaskStatus
    image_count: int
    output_paths: list[str] | None = None
    error_message: str | None = None
    created_at: datetime
    finished_at: datetime | None = None
