from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.database import TaskDatabase
from app.demos import router
from app.models import Task, TaskCreate, TaskStatus, TaskUpdate

app = FastAPI(
    title="Task Manager", description="Local, single-user demo. Tasks live in memory."
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
task_db = TaskDatabase()
app.state.tasks = task_db
app.include_router(router, tags=["Simulated examples"], deprecated=True)


@app.get("/")
async def root():
    return {"message": "Local Task Manager API", "docs": "/docs"}


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now(),
        "storage": "memory",
        "authenticated": False,
    }


@app.post("/tasks/", status_code=201)
async def create_task(task: TaskCreate) -> Task:
    return task_db.create_task(task)


@app.get("/tasks/")
async def get_tasks(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: TaskStatus | None = None,
    priority: int | None = Query(None, ge=1, le=5),
    tags: list[str] | None = Query(None),
    sort_by: Literal[
        "created_at", "title", "status", "priority", "due_date"
    ] = "created_at",
    order: Literal["asc", "desc"] = "desc",
) -> list[Task]:
    return task_db.get_tasks(skip, limit, sort_by, order, status, priority, tags)


@app.get("/analytics/summary")
@app.get("/analytics/stats")
@app.get("/tasks/stats")
async def get_task_stats():
    return task_db.get_task_stats()


@app.get("/analytics/tasks")
async def get_task_analytics():
    stats = task_db.get_task_stats()
    return {
        "total_created": stats["total"],
        "total_completed": stats["completed"],
        "total_overdue": stats["overdue"],
        "priority_distribution": stats["priority_distribution"],
    }


@app.get("/analytics/productivity")
async def productivity():
    return {"completion_rate": task_db.get_task_stats()["completion_rate"]}


@app.get("/tasks/search")
async def search_tasks(
    query: str = Query(min_length=1, max_length=1000),
    limit: int = Query(50, ge=1, le=1000),
) -> list[Task]:
    if not query.strip():
        raise HTTPException(422, "Enter a search term")
    return task_db.search_tasks(query.strip(), limit)


@app.get("/tasks/status/{status}")
async def by_status(status: TaskStatus) -> list[Task]:
    return task_db.get_tasks(status=status, limit=None)


@app.get("/tasks/priority/{priority}")
async def by_priority(priority: int) -> list[Task]:
    if not 1 <= priority <= 5:
        raise HTTPException(422, "Priority must be between 1 and 5")
    return task_db.get_tasks(priority=priority, limit=None)


@app.get("/tasks/{task_id}")
async def get_task(task_id: UUID) -> Task:
    task = task_db.get_task(task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


@app.put("/tasks/{task_id}")
async def update_task(task_id: UUID, task_update: TaskUpdate) -> Task:
    task = task_db.update_task(task_id, task_update)
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


@app.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task_id: UUID):
    if not task_db.delete_task(task_id):
        raise HTTPException(404, "Task not found")
