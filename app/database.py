from collections import Counter
from datetime import date, datetime
from uuid import UUID

from app.models import Task, TaskCreate, TaskPriority, TaskStatus, TaskUpdate


class TaskDatabase:
    """Single-process store. Access only from the API event loop."""

    def __init__(self):
        self.tasks: dict[UUID, Task] = {}

    def get_tasks(
        self,
        skip=0,
        limit=100,
        sort_by="created_at",
        order="desc",
        status=None,
        priority=None,
        tags=None,
        today=None,
    ) -> list[Task]:
        today = today or date.today()
        tasks = list(self.tasks.values())
        if status == TaskStatus.OVERDUE:
            tasks = [t for t in tasks if t.is_overdue(today)]
        elif status is not None:
            tasks = [t for t in tasks if t.status == status]
        if priority is not None:
            tasks = [t for t in tasks if t.priority == priority]
        if tags:
            wanted = set(tags)
            tasks = [t for t in tasks if not wanted.isdisjoint(t.tags)]
        keys = {
            "title": lambda t: t.title.casefold(),
            "priority": lambda t: t.priority,
            "status": lambda t: t.status.value,
            "due_date": lambda t: t.due_date or date.max,
            "created_at": lambda t: t.created_at,
        }
        tasks.sort(key=keys[sort_by], reverse=order == "desc")
        return tasks[skip : skip + limit] if limit is not None else tasks[skip:]

    def get_task(self, task_id: UUID) -> Task | None:
        return self.tasks.get(task_id)

    def create_task(self, data: TaskCreate) -> Task:
        task = Task(**data.model_dump(), updated_at=datetime.now())
        self.tasks[task.id] = task
        return task

    def update_task(self, task_id: UUID, changes: TaskUpdate) -> Task | None:
        task = self.get_task(task_id)
        if task is None:
            return None
        fields = changes.model_dump(exclude_unset=True)
        if fields:
            task = Task.model_validate(
                task.model_dump() | fields | {"updated_at": datetime.now()}
            )
            self.tasks[task_id] = task
        return task

    def delete_task(self, task_id: UUID) -> bool:
        return self.tasks.pop(task_id, None) is not None

    def get_task_stats(self, today: date | None = None) -> dict:
        today = today or date.today()
        tasks = self.tasks.values()
        total = len(tasks)
        completed = sum(t.status == TaskStatus.COMPLETED for t in tasks)
        priorities = Counter(t.priority for t in tasks)
        return {
            "total": total,
            "completed": completed,
            "in_progress": sum(t.status == TaskStatus.IN_PROGRESS for t in tasks),
            "overdue": sum(t.is_overdue(today) for t in tasks),
            "due_today": sum(
                t.status != TaskStatus.COMPLETED and t.due_date == today for t in tasks
            ),
            "completion_rate": 100 * completed / total if total else 0,
            "priority_distribution": {
                p.name.lower(): priorities[p] for p in TaskPriority
            },
        }

    def search_tasks(self, query: str, limit=50) -> list[Task]:
        key = query.casefold()
        matches = []
        for task in self.tasks.values():
            if any(
                key in value.casefold()
                for value in (task.title, task.description or "", *task.tags)
            ):
                matches.append(task)
                if len(matches) == limit:
                    break
        return matches
