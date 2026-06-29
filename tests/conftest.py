import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock

import psycopg2
import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if "DATABASE_URL" not in os.environ:
    _env = dotenv_values(".env")
    database_url = _env.get("DATABASE_URL", "")
    os.environ["DATABASE_URL"] = database_url.replace("@db:", "@localhost:")

from app.main import app  # noqa: E402
from app.services import mail_service  # noqa: E402

mail_service.send_verification_email = AsyncMock()
mail_service.send_password_reset_email = AsyncMock()


def _db_connection():
    from urllib.parse import urlparse

    parsed = urlparse(os.environ["DATABASE_URL"].replace("+asyncpg", ""))
    return psycopg2.connect(
        host=parsed.hostname or "localhost",
        port=parsed.port or 5432,
        dbname=parsed.path.lstrip("/"),
        user=parsed.username,
        password=parsed.password,
    )


def verify_user_email(email: str) -> None:
    with _db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE "user" SET is_verified = true WHERE email = %s',
                (email,),
            )
        conn.commit()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def login(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="module")
def admin_headers(client):
    token = login(client, "admin1@email.com", "admin1")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def household2_admin_headers(client):
    token = login(client, "admin2@email.com", "admin2")
    return {"Authorization": f"Bearer {token}"}
