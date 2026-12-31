from datetime import date, datetime
from enum import Enum, IntEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, StringConstraints, field_validator


class TaskStatus(str, Enum):
    CREATED = "создано"
    IN_PROGRESS = "в работе"
    COMPLETED = "завершено"
    OVERDUE = "просрочено"


class TaskPriority(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4
    CRITICAL = 5


Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Tag = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
Tags = Annotated[list[Tag], Field(max_length=10)]
Description = Annotated[str, Field(max_length=1000)]


class TaskBase(BaseModel):
    title: Title
    description: Description | None = None
    status: TaskStatus = TaskStatus.CREATED
    tags: Tags = Field(default_factory=list)
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: date | None = None


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Title | None = None
    description: Description | None = None
    status: TaskStatus | None = None
    tags: Tags | None = None
    priority: TaskPriority | None = None
    due_date: date | None = None

    @field_validator("title", "status", "tags", "priority")
    @classmethod
    def reject_explicit_null(cls, value):
        if value is None:
            raise ValueError("This field cannot be cleared")
        return value


class Task(TaskBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime | None = None

    def is_overdue(self, today: date) -> bool:
        return (
            self.status != TaskStatus.COMPLETED
            and self.due_date is not None
            and self.due_date < today
        )
