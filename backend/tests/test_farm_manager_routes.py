
import pytest

from app import create_app, db
from app.models import User, Farm, FarmManagerAssignment


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret-for-route-tests-2026"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


@pytest.fixture
def app():
    app = create_app(TestConfig)

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def records(app):
    """Create users and a farm for route tests."""

    users = {
        "admin": User(
            first_name="System",
            last_name="Admin",
            email="route-admin@test.com",
            phone_number="0720000001",
            role="admin",
        ),
        "owner": User(
            first_name="Farm",
            last_name="Owner",
            email="route-owner@test.com",
            phone_number="0720000002",
            role="farmer",
        ),
        "other_farmer": User(
            first_name="Other",
            last_name="Farmer",
            email="route-other@test.com",
            phone_number="0720000003",
            role="farmer",
        ),
        "manager": User(
            first_name="Farm",
            last_name="Manager",
            email="route-manager@test.com",
            phone_number="0720000004",
            role="farm_manager",
        ),
        "manager_two": User(
            first_name="Second",
            last_name="Manager",
            email="route-manager-two@test.com",
            phone_number="0720000005",
            role="farm_manager",
        ),
    }

    for user in users.values():
        user.set_password("SecureTestPassword123!")

    db.session.add_all(users.values())
    db.session.flush()

    farm = Farm(
        owner_id=users["owner"].id,
        name="Route Test Farm",
        county="Meru",
        capacity=100,
        available_capacity=80,
    )

    db.session.add(farm)
    db.session.commit()

    return {
        **users,
        "farm": farm,
    }


def login_and_get_token(client, email):
    """Log in a test user and return their JWT."""

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "SecureTestPassword123!",
        },
    )

    assert response.status_code == 200

    return response.json["access_token"]


def auth_headers(token):
    """Build the Authorization header."""

    return {
        "Authorization": f"Bearer {token}",
    }

def test_farm_owner_can_assign_manager(client, records):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": records["manager"].id,
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 201
    assert response.json["message"] == (
        "Farm manager assigned successfully."
    )

    assignment = response.json["assignment"]

    assert assignment["farm_id"] == records["farm"].id
    assert assignment["manager"]["id"] == records["manager"].id
    assert assignment["status"] == "active"
    assert assignment["assigned_by_id"] == records["owner"].id
    assert assignment["revoked_at"] is None

def test_admin_can_assign_manager(client, records):
    token = login_and_get_token(
        client,
        records["admin"].email,
    )

    response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": records["manager"].id,
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 201
    assert response.json["assignment"]["status"] == "active"
    assert response.json["assignment"]["assigned_by_id"] == records["admin"].id


def test_unrelated_farmer_cannot_assign_manager(client, records):
    token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": records["manager"].id,
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 403
    assert response.json["error"] == (
        "You are not authorized to manage this farm."
    )

def test_farmer_cannot_be_assigned_as_manager(client, records):
    token = login_and_get_token(
        client,
        records["admin"].email,
    )

    response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": records["other_farmer"].id,
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 400
    assert response.json["error"] == (
        "The selected user does not have the farm_manager role."
    )

def test_duplicate_manager_assignment_returns_conflict(
    client, records
):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    endpoint = (
        f"/api/v1/farms/{records['farm'].id}/managers"
    )

    payload = {
        "manager_id": records["manager"].id,
    }

    headers = auth_headers(token)

    first_response = client.post(
        endpoint,
        json=payload,
        headers=headers,
    )

    assert first_response.status_code == 201

    second_response = client.post(
        endpoint,
        json=payload,
        headers=headers,
    )

    assert second_response.status_code == 409
    assert second_response.json["error"] == (
        "This manager is already assigned to this farm."
    )

def test_assign_manager_requires_authentication(client, records):
    response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": records["manager"].id,
        },
    )

    assert response.status_code == 401

def test_farm_owner_can_revoke_manager_assignment(client, records):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    headers = auth_headers(token)

    # First, assign the manager.
    assignment_response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": records["manager"].id,
        },
        headers=headers,
    )

    assert assignment_response.status_code == 201

    assignment_id = assignment_response.json["assignment"]["id"]

    # Then revoke the assignment.
    revoke_response = client.delete(
        f"/api/v1/farm-manager-assignments/{assignment_id}",
        headers=headers,
    )

    assert revoke_response.status_code == 200
    assert revoke_response.json["message"] == (
        "Farm manager assignment revoked successfully."
    )

    assignment = revoke_response.json["assignment"]

    assert assignment["id"] == assignment_id
    assert assignment["status"] == "revoked"
    assert assignment["revoked_at"] is not None

def test_unrelated_farmer_cannot_revoke_manager_assignment(
    client, records
):
    # The owner creates the assignment.
    owner_token = login_and_get_token(
        client,
        records["owner"].email,
    )

    assignment_response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": records["manager"].id,
        },
        headers=auth_headers(owner_token),
    )

    assert assignment_response.status_code == 201

    assignment_id = assignment_response.json["assignment"]["id"]

    # An unrelated farmer attempts to revoke it.
    other_farmer_token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.delete(
        f"/api/v1/farm-manager-assignments/{assignment_id}",
        headers=auth_headers(other_farmer_token),
    )

    assert response.status_code == 403
    assert response.json["error"] == (
        "You are not authorized to manage this farm."
    )

def test_already_revoked_assignment_returns_conflict(
    client, records
):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    headers = auth_headers(token)

    # Create an assignment.
    assignment_response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": records["manager"].id,
        },
        headers=headers,
    )

    assert assignment_response.status_code == 201

    assignment_id = assignment_response.json["assignment"]["id"]

    # Revoke it once.
    first_revoke = client.delete(
        f"/api/v1/farm-manager-assignments/{assignment_id}",
        headers=headers,
    )

    assert first_revoke.status_code == 200

    # Attempt to revoke it again.
    second_revoke = client.delete(
        f"/api/v1/farm-manager-assignments/{assignment_id}",
        headers=headers,
    )

    assert second_revoke.status_code == 409
    assert second_revoke.json["error"] == (
        "This farm manager assignment is already revoked."
    )

def test_assign_manager_rejects_missing_manager_id(
    client, records
):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={},
        headers=auth_headers(token),
    )

    assert response.status_code == 400
    assert response.json["error"] == (
        "manager_id must be a positive integer."
    )


def test_assign_manager_rejects_invalid_manager_id(
    client, records
):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    response = client.post(
        f"/api/v1/farms/{records['farm'].id}/managers",
        json={
            "manager_id": "not-a-number",
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 400
    assert response.json["error"] == (
        "manager_id must be a positive integer."
    )
def test_farm_owner_can_view_all_active_managers(client, records, app):
    with app.app_context():
        assignments = [
            FarmManagerAssignment(
                user_id=records["manager"].id,
                farm_id=records["farm"].id,
                assigned_by_id=records["owner"].id,
                status="active",
            ),
            FarmManagerAssignment(
                user_id=records["manager_two"].id,
                farm_id=records["farm"].id,
                assigned_by_id=records["owner"].id,
                status="active",
            ),
        ]

        db.session.add_all(assignments)
        db.session.commit()

    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/managers",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["farm_id"] == records["farm"].id

    managers = response.json["managers"]

    assert len(managers) == 2

    manager_ids = {
        assignment["manager"]["id"]
        for assignment in managers
    }

    assert manager_ids == {
        records["manager"].id,
        records["manager_two"].id,
    }
def test_admin_can_view_all_active_managers(client, records, app):
    with app.app_context():
        assignments = [
            FarmManagerAssignment(
                user_id=records["manager"].id,
                farm_id=records["farm"].id,
                assigned_by_id=records["owner"].id,
                status="active",
            ),
            FarmManagerAssignment(
                user_id=records["manager_two"].id,
                farm_id=records["farm"].id,
                assigned_by_id=records["owner"].id,
                status="active",
            ),
        ]

        db.session.add_all(assignments)
        db.session.commit()

    token = login_and_get_token(
        client,
        records["admin"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/managers",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json["managers"]) == 2    

def test_manager_can_view_only_their_own_assignment(client, records, app):
    with app.app_context():
        assignments = [
            FarmManagerAssignment(
                user_id=records["manager"].id,
                farm_id=records["farm"].id,
                assigned_by_id=records["owner"].id,
                status="active",
            ),
            FarmManagerAssignment(
                user_id=records["manager_two"].id,
                farm_id=records["farm"].id,
                assigned_by_id=records["owner"].id,
                status="active",
            ),
        ]

        db.session.add_all(assignments)
        db.session.commit()

    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/managers",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    managers = response.json["managers"]

    assert len(managers) == 1
    assert managers[0]["manager"]["id"] == records["manager"].id

def test_manager_without_assignment_receives_empty_list(client, records):
    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/managers",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["farm_id"] == records["farm"].id
    assert response.json["managers"] == []    


def test_unrelated_farmer_cannot_view_managers(client, records):
    token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/managers",
        headers=auth_headers(token),
    )

    assert response.status_code == 403
    assert response.json["error"] == (
        "You are not authorized to view managers for this farm."
    )    
def test_view_managers_requires_authentication(client, records):
    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/managers"
    )

    assert response.status_code == 401

def test_revoked_assignments_are_excluded(client, records, app):
    from datetime import datetime, timezone

    with app.app_context():
        active_assignment = FarmManagerAssignment(
            user_id=records["manager"].id,
            farm_id=records["farm"].id,
            assigned_by_id=records["owner"].id,
            status="active",
        )

        revoked_assignment = FarmManagerAssignment(
            user_id=records["manager_two"].id,
            farm_id=records["farm"].id,
            assigned_by_id=records["owner"].id,
            status="revoked",
            revoked_at=datetime.now(timezone.utc),
        )

        db.session.add_all([
            active_assignment,
            revoked_assignment,
        ])
        db.session.commit()

    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/managers",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    managers = response.json["managers"]

    assert len(managers) == 1
    assert managers[0]["manager"]["id"] == records["manager"].id
    assert managers[0]["status"] == "active"    

def test_view_managers_returns_404_for_nonexistent_farm(client, records):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    response = client.get(
        "/api/v1/farms/999999/managers",
        headers=auth_headers(token),
    )

    assert response.status_code == 404
    assert response.json["error"] == "Farm not found."