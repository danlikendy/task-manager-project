# Task Manager

[Interactive deadline report](https://danlikendy.github.io/task-manager-project/) · [API implementation](app/main.py) · [Tests](tests/test_tasks.py)

A local FastAPI task manager with a calendar-day report. Try the sample backlog on GitHub Pages or run the same interface against an in-memory API. The public page uses fictional tasks and sends no task data to a server.

## Run locally

Use Python 3.13 and a virtual environment. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python start.py
```

In a second terminal activate the same environment and run `python start_web.py`. Open [the task list](http://127.0.0.1:3000/) using that exact address. Other hostnames run the standalone example. [OpenAPI docs](http://127.0.0.1:8000/docs) let you edit fields such as priority, description and tags.

On Windows use `py -3.13 -m venv .venv`, then `.venv\Scripts\python.exe -m pip install -r requirements-dev.txt` and `start_app.bat`. Both launchers leave existing processes alone. If a port is busy, check which service owns it before opening the client.

## What counts as overdue?

| Current state | Due date relative to report date | Counted as |
| --- | --- | --- |
| Completed | Any or missing | Completed |
| Open | Earlier | Overdue |
| Open | Equal | Due today |
| Open | Later or missing | Neither |

The API uses the server's local date. The browser starts with the device's date and lets you change it without editing a task. Changing the report date does not reconstruct past completion events. The completion rate uses all currently stored tasks, including undated work. Deleted tasks leave the denominator.

## API examples

```sh
curl -X POST http://127.0.0.1:8000/tasks/ -H 'Content-Type: application/json' \
  -d '{"title":"Review the draft","priority":3,"tags":["release"],"due_date":"2026-12-31"}'
curl 'http://127.0.0.1:8000/tasks/?tags=release&limit=10'
curl 'http://127.0.0.1:8000/tasks/search?query=draft'
curl http://127.0.0.1:8000/tasks/stats
```

- `GET`, `PUT` and `DELETE /tasks/{uuid}` address a single task. PUT updates only supplied fields. Send `null` to clear a description or deadline.
- Priorities run from 1 to 5. Filters apply before pagination. Repeated `tags` match any listed tag. Summary counts cover the entire store.
- Existing clients use Russian status values. See [the enum](app/models.py). The overdue filter evaluates the deadline and completion state even if a client supplied a stale status. The stored status itself is unchanged.
- Missing records return 404. Malformed IDs and invalid fields return 422.

## Verification

```sh
python -m unittest discover -s tests -v
node tests/deadlines.cjs
```

The second command uses Node.js 20+ with no npm dependencies. It exercises the page script against a small DOM stub. It does not test browser layout.

## Scope and migration

One process, one shared task list, no authentication. Restarting clears the store. Use only disposable examples on a trusted computer. Keep both ports on loopback. Do not expose them through a tunnel or reverse proxy.

The old login returned a simulated token and has been removed. Health reports the actual storage and authentication mode. Task analytics use live records. Historical duration and productivity estimates are omitted because the store lacks event history. [Legacy demonstration routes](app/demos.py) are marked deprecated. They simulate integrations, including AI. The example task creation route writes to the same store.

The older mobile and web prototypes remain under `mobile-app/` for reference. The current launcher serves only `docs/`. No mobile build or external services are required.
