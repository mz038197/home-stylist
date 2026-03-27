"""Project 資料庫模型。"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


class ProjectStatus(str, Enum):
    """Project 任務狀態。"""

    QUEUED = "queued"
    GENERATING = "generating"
    READY = "ready"
    FAILED = "failed"


class Project(SQLModel, table=True):
    """使用者一次生成任務。"""

    __tablename__ = "projects"

    id: str = Field(default_factory=lambda: f"proj_{uuid4().hex}", primary_key=True)
    status: ProjectStatus = Field(default=ProjectStatus.QUEUED)
    input_image_key: str
    questionnaire_json: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    primary_style_tag: str | None = Field(default=None)
    error_code: str | None = Field(default=None)
    variants_json: list[dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=False)
