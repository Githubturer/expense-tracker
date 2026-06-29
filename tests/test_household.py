import uuid

from fastapi.testclient import TestClient

from tests.conftest import login, verify_user_email


def test_household_registration_creates_household_and_admin(client: TestClient):
    email = f"household-{uuid.uuid4().hex[:8]}@email.com"
    payload = {
        "name": "Test Household",
        "country": "Croatia",
        "city": "Zagreb",
        "address": "Test Street 1",
        "zip_code": "10000",
        "email": email,
        "first_name": "House",
        "last_name": "Admin",
        "password": "securepass1",
        "age": 30,
    }
    response = client.post("/auth/household", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Household"
    assert len(data["users"]) == 1
    assert data["users"][0]["email"] == email
    assert data["users"][0]["role"] == "admin"


def test_admin_can_add_user(client: TestClient, admin_headers):
    email = f"member-{uuid.uuid4().hex[:8]}@email.com"
    response = client.post(
        "/auth/user",
        headers=admin_headers,
        json={
            "email": email,
            "first_name": "Member",
            "last_name": "User",
            "password": "memberpass1",
            "age": 25,
        },
    )
    assert response.status_code == 201
    assert response.json()["email"] == email
    assert response.json()["role"] == "user"


def test_non_admin_cannot_add_user(client: TestClient, admin_headers):
    email = f"member-{uuid.uuid4().hex[:8]}@email.com"
    create_response = client.post(
        "/auth/user",
        headers=admin_headers,
        json={
            "email": email,
            "first_name": "Member",
            "last_name": "User",
            "password": "memberpass1",
            "age": 25,
        },
    )
    assert create_response.status_code == 201
    verify_user_email(email)

    member_headers = {"Authorization": f"Bearer {login(client, email, 'memberpass1')}"}

    response = client.post(
        "/auth/user",
        headers=member_headers,
        json={
            "email": f"other-{uuid.uuid4().hex[:8]}@email.com",
            "first_name": "Other",
            "last_name": "User",
            "password": "otherpass1",
            "age": 22,
        },
    )
    assert response.status_code == 403


def test_category_listing_scoped_to_household(
    client: TestClient, admin_headers, household2_admin_headers
):
    unique_name = f"Household Cat {uuid.uuid4().hex[:8]}"
    create_response = client.post(
        "/categories/",
        headers=admin_headers,
        json={
            "name": unique_name,
            "description": "Household specific category",
            "category_type": "expense",
        },
    )
    assert create_response.status_code == 201
    created_id = create_response.json()["id"]

    household1_response = client.get("/categories/", headers=admin_headers)
    household2_response = client.get("/categories/", headers=household2_admin_headers)

    assert household1_response.status_code == 200
    assert household2_response.status_code == 200

    household1_ids = {category["id"] for category in household1_response.json()}
    household2_ids = {category["id"] for category in household2_response.json()}

    assert created_id in household1_ids
    assert created_id not in household2_ids


def test_household_update_restricted_to_admin(client: TestClient, admin_headers):
    member_email = f"member-{uuid.uuid4().hex[:8]}@email.com"
    client.post(
        "/auth/user",
        headers=admin_headers,
        json={
            "email": member_email,
            "first_name": "Member",
            "last_name": "User",
            "password": "memberpass1",
            "age": 25,
        },
    )
    verify_user_email(member_email)
    member_headers = {
        "Authorization": f"Bearer {login(client, member_email, 'memberpass1')}"
    }

    forbidden = client.put(
        "/household/",
        headers=member_headers,
        json={"name": "Unauthorized Update"},
    )
    assert forbidden.status_code == 403

    allowed = client.put(
        "/household/",
        headers=admin_headers,
        json={"name": "Updated Household Name"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["name"] == "Updated Household Name"


def test_household_delete_restricted_to_admin(client: TestClient, admin_headers):
    member_email = f"member-{uuid.uuid4().hex[:8]}@email.com"
    client.post(
        "/auth/user",
        headers=admin_headers,
        json={
            "email": member_email,
            "first_name": "Member",
            "last_name": "User",
            "password": "memberpass1",
            "age": 25,
        },
    )
    verify_user_email(member_email)
    member_headers = {
        "Authorization": f"Bearer {login(client, member_email, 'memberpass1')}"
    }

    response = client.delete("/household/", headers=member_headers)
    assert response.status_code == 403


def test_get_household_returns_members(client: TestClient, admin_headers):
    member_email = f"member-{uuid.uuid4().hex[:8]}@email.com"
    client.post(
        "/auth/user",
        headers=admin_headers,
        json={
            "email": member_email,
            "first_name": "Member",
            "last_name": "User",
            "password": "memberpass1",
            "age": 25,
        },
    )

    household_response = client.get("/household/", headers=admin_headers)
    users_response = client.get("/household/users", headers=admin_headers)

    assert household_response.status_code == 200
    assert users_response.status_code == 200
    assert len(household_response.json()["users"]) >= 2
    assert len(users_response.json()) >= 2
    emails = {user["email"] for user in users_response.json()}
    assert member_email in emails


def test_household_report_aggregates_all_members(client: TestClient, admin_headers):
    categories = client.get("/categories/", headers=admin_headers)
    category_id = categories.json()[0]["id"]

    client.post(
        "/profile/transactions/",
        headers=admin_headers,
        json={
            "amount": 100.0,
            "description": "Admin expense",
            "date": "2026-06-01T10:00:00",
            "transaction_type": "variable",
            "transaction_category": "expense",
            "category_id": category_id,
        },
    )

    member_email = f"member-{uuid.uuid4().hex[:8]}@email.com"
    client.post(
        "/auth/user",
        headers=admin_headers,
        json={
            "email": member_email,
            "first_name": "Member",
            "last_name": "User",
            "password": "memberpass1",
            "age": 25,
        },
    )
    verify_user_email(member_email)
    member_headers = {
        "Authorization": f"Bearer {login(client, member_email, 'memberpass1')}"
    }

    client.post(
        "/profile/transactions/",
        headers=member_headers,
        json={
            "amount": 50.0,
            "description": "Member expense",
            "date": "2026-06-02T10:00:00",
            "transaction_type": "variable",
            "transaction_category": "expense",
            "category_id": category_id,
        },
    )

    household_report = client.get(
        "/household/report?period=yearly",
        headers=admin_headers,
    )
    member_report = client.get(
        "/profile/transactions/report?period=yearly",
        headers=member_headers,
    )

    assert household_report.status_code == 200
    assert member_report.status_code == 200
    assert household_report.json()["total_expenses"] >= 150.0
    assert member_report.json()["total_expenses"] >= 50.0
    assert (
        household_report.json()["total_expenses"]
        > member_report.json()["total_expenses"]
    )


def test_admin_can_remove_household_member(client: TestClient, admin_headers):
    member_email = f"member-{uuid.uuid4().hex[:8]}@email.com"
    create_response = client.post(
        "/auth/user",
        headers=admin_headers,
        json={
            "email": member_email,
            "first_name": "Member",
            "last_name": "User",
            "password": "memberpass1",
            "age": 25,
        },
    )
    member_id = create_response.json()["id"]

    delete_response = client.delete(
        f"/household/users/{member_id}",
        headers=admin_headers,
    )
    assert delete_response.status_code == 204

    users_response = client.get("/household/users", headers=admin_headers)
    emails = {user["email"] for user in users_response.json()}
    assert member_email not in emails
