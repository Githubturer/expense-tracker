# AGENTS.md

## Cursor Cloud specific instructions

### What this is
Single product: **Expense Tracker**, a FastAPI + SQLModel + PostgreSQL REST API (no frontend). Clients use the Swagger UI at `http://localhost:8000/docs`. Standard commands live in `README.md`, `docker-compose.yml`, and `dockerfile`.

### Services
| Service | Port | Required? | Notes |
| --- | --- | --- | --- |
| backend (FastAPI/Uvicorn) | 8000 | Yes | Runs `alembic upgrade head` then `uvicorn --reload` on startup |
| db (PostgreSQL 17) | 5432 | Yes | Migrations seed 10 verified users `admin1@email.com`..`admin10@email.com` (pwd `admin1`..`admin10`) |
| mailhog | 8025 (UI), 1025 (SMTP) | Optional | Needed only for email flows (verification, password reset). UI: `http://localhost:8025` |
| pgadmin | 8080 | Optional | DB UI only; login `admin@example.com` / `admin` |

### Running (Docker is the canonical path)
The app is designed to run via Docker Compose (`docker compose up`, per `README.md`). Caveats specific to this VM:
- **Docker daemon is not auto-started.** Start it once per session (userspace/legacy iptables already configured): `sudo dockerd > /tmp/dockerd.log 2>&1 &` then wait for `sudo docker info` to succeed. Always invoke docker with `sudo`.
- Bring the stack up from the repo root: `sudo docker compose up -d` (first run also builds the image). The backend container mounts the repo (`.:/usr/src/app`) so source edits hot-reload.
- The built image and the `postgres_data` volume persist in the VM snapshot, so subsequent `up` is fast and the DB keeps prior data. Use `sudo docker compose down -v` to reset the DB and re-run seed migrations from scratch.
- `.env` is committed and uses Docker network hostnames (`db`, `mailhog`); it works as-is under Docker Compose only.

### Non-obvious gotchas
- **`bcrypt` must stay pinned.** `requirements.txt` was unpinned and the latest `bcrypt` (5.x) breaks `passlib==1.7.4` (`ValueError: password cannot be longer than 72 bytes`), which crashes the seed migration. It is pinned to `bcrypt==4.0.1`; do not unpin without also upgrading the password-hashing layer.
- **`tests/` directory must exist.** `dockerfile` does `COPY tests/ ./tests/`, so the build fails if `tests/` is missing. An empty `tests/` (with `.gitkeep`) is committed to satisfy this. There are no actual tests yet.
- The `.venv` created by the update script is a host-side convenience env for tooling/imports; the application itself runs inside Docker (its deps are baked into the image at build time). Editing `requirements.txt` requires `sudo docker compose build backend` to take effect in the container.

### Lint / Test / Build
- **No linter, type-checker, or test suite is configured** (the `README.md` "TODO" list flags linting, testing, and typechecking as not-yet-done). There is no lint/test command to run.
- "Build" = `sudo docker compose build` (builds the backend image and installs Python deps).
