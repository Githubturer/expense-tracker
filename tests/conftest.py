import os

import pytest
from httpx import ASGITransport, AsyncClient

if "DATABASE_URL" not in os.environ:
    from dotenv import dotenv_values

    _env = dotenv_values(".env")
    database_url = _env.get("DATABASE_URL", "")
    os.environ["DATABASE_URL"] = database_url.replace("@db:", "@localhost:")

from app.main import app  # noqa: E402


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def login(client: AsyncClient, email: str, password: str) -> str:
    response = await client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
async def admin_headers(client):
    token = await login(client, "admin1@email.com", "admin1")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def household2_admin_headers(client):
    token = await login(client, "admin2@email.com", "admin2")
    return {"Authorization": f"Bearer {token}"}
