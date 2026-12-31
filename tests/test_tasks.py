import unittest
from datetime import date, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app, task_db
from app.models import TaskCreate, TaskStatus


class Tasks(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        task_db.tasks.clear()
        self.addCleanup(task_db.tasks.clear)

    def create(self, **fields):
        response = self.client.post("/tasks/", json={"title": "Draft", **fields})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def test_deadlines(self):
        today = date(2026, 12, 31)
        for offset, status in [
            (-1, TaskStatus.CREATED),
            (-1, TaskStatus.COMPLETED),
            (0, TaskStatus.IN_PROGRESS),
            (1, TaskStatus.OVERDUE),
            (None, TaskStatus.CREATED),
        ]:
            due = today + timedelta(days=offset) if offset is not None else None
            task_db.create_task(TaskCreate(title="Task", status=status, due_date=due))
        stats = task_db.get_task_stats(today)
        self.assertEqual(
            [
                stats[k]
                for k in (
                    "total",
                    "completed",
                    "overdue",
                    "due_today",
                    "completion_rate",
                )
            ],
            [5, 1, 1, 1, 20],
        )
        self.assertEqual(
            len(task_db.get_tasks(status=TaskStatus.OVERDUE, today=today)), 1
        )

    def test_all_rows_before_pagination(self):
        self.create(title="First", priority=5, tags=[" Testing "])
        for _ in range(105):
            task_db.create_task(TaskCreate(title="Other"))
        self.assertEqual(self.client.get("/tasks/stats").json()["total"], 106)
        response = self.client.get("/tasks/?tags=Testing&limit=1")
        self.assertEqual([t["title"] for t in response.json()], ["First"])
        self.assertEqual(len(self.client.get("/tasks/priority/2").json()), 105)
        self.assertEqual(
            self.client.get("/analytics/tasks").json()["priority_distribution"][
                "critical"
            ],
            1,
        )

    def test_search_without_description(self):
        self.create(tags=["Release"])
        self.assertEqual(len(self.client.get("/tasks/search?query=release").json()), 1)
        self.assertEqual(self.client.get("/tasks/search?query=none").json(), [])

    def test_update_and_close(self):
        path = "/tasks/" + self.create(due_date="2000-01-01")["id"]
        self.assertEqual(self.client.get("/tasks/stats").json()["overdue"], 1)
        self.assertEqual(
            self.client.put(path, json={"status": TaskStatus.COMPLETED}).status_code,
            200,
        )
        self.assertEqual(self.client.get("/analytics/summary").json()["overdue"], 0)
        self.assertIsNone(
            self.client.put(path, json={"due_date": None}).json()["due_date"]
        )
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(
            self.client.get("/analytics/stats").json()["completion_rate"], 0
        )

    def test_missing(self):
        path = f"/tasks/{uuid4()}"
        for r in (
            self.client.get(path),
            self.client.put(path, json={}),
            self.client.delete(path),
        ):
            self.assertEqual(r.status_code, 404)
        self.assertEqual(self.client.get("/tasks/not-an-id").status_code, 422)

    def test_validation_is_atomic(self):
        path = "/tasks/" + self.create()["id"]
        for change in (
            {"tags": [" "]},
            {"title": None},
            {"priority": 6},
            {"title": " "},
        ):
            self.assertEqual(self.client.put(path, json=change).status_code, 422)
        self.assertEqual(self.client.get(path).json()["title"], "Draft")
        self.assertEqual(self.client.get("/tasks/?skip=-1").status_code, 422)

    def test_local_only(self):
        self.assertFalse(self.client.get("/health").json()["authenticated"])
        self.assertEqual(
            self.client.get("/", headers={"Host": "example.org"}).status_code, 400
        )
        self.assertNotIn(
            "access-control-allow-origin",
            self.client.get("/", headers={"Origin": "https://example.org"}).headers,
        )

    def test_demo_uses_same_store(self):
        self.assertEqual(
            self.client.post("/ai/create-task", json={"title": "Example"}).status_code,
            200,
        )
        self.assertEqual(self.client.get("/tasks/stats").json()["total"], 1)
