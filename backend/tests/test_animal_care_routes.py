
from datetime import date

import pytest

from app import create_app, db
from app.models import (
    User,
    Farm,
    Animal,
    Boarding,
    FarmManagerAssignment,
    AnimalCareRecord,
)


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret-for-animal-care-tests"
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
    users = {
        "admin": User(
            first_name="System",
            last_name="Admin",
            email="care-admin-api@test.com",
            phone_number="0740000001",
            role="admin",
        ),
        "owner": User(
            first_name="Animal",
            last_name="Owner",
            email="care-owner-api@test.com",
            phone_number="0740000002",
            role="farmer",
        ),
        "other_owner": User(
            first_name="Other",
            last_name="Owner",
            email="care-other-api@test.com",
            phone_number="0740000003",
            role="farmer",
        ),
        "manager": User(
            first_name="Farm",
            last_name="Manager",
            email="care-manager-api@test.com",
            phone_number="0740000004",
            role="farm_manager",
        ),
        "other_manager": User(
            first_name="Other",
            last_name="Manager",
            email="care-manager2-api@test.com",
            phone_number="0740000005",
            role="farm_manager",
        ),
    }

    for user in users.values():
        user.set_password("SecureTestPassword123!")

    db.session.add_all(users.values())
    db.session.flush()

    farm_a = Farm(
        owner_id=users["owner"].id,
        name="Sunrise Farm",
        county="Meru",
        capacity=100,
        available_capacity=80,
    )

    farm_b = Farm(
        owner_id=users["other_owner"].id,
        name="Green Valley Farm",
        county="Tharaka Nithi",
        capacity=50,
        available_capacity=40,
    )

    db.session.add_all([farm_a, farm_b])
    db.session.flush()

    animal = Animal(
        owner_id=users["owner"].id,
        tag_number="CARE-API-001",
        name="Daisy",
        species="cattle",
        gender="female",
    )

    other_animal = Animal(
        owner_id=users["other_owner"].id,
        tag_number="CARE-API-002",
        name="Bella",
        species="cattle",
        gender="female",
    )

    db.session.add_all([animal, other_animal])
    db.session.flush()

    boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm_a.id,
        requested_by_id=users["owner"].id,
        start_date=date(2026, 1, 1),
        agreed_monthly_rate=6000,
        status="active",
    )

    other_boarding = Boarding(
        animal_id=other_animal.id,
        farm_id=farm_b.id,
        requested_by_id=users["other_owner"].id,
        start_date=date(2026, 1, 1),
        agreed_monthly_rate=5000,
        status="active",
    )

    db.session.add_all([boarding, other_boarding])
    db.session.flush()

    assignment = FarmManagerAssignment(
        user_id=users["manager"].id,
        farm_id=farm_a.id,
        assigned_by_id=users["owner"].id,
        status="active",
    )

    db.session.add(assignment)
    db.session.commit()

    return {
        **users,
        "farm_a": farm_a,
        "farm_b": farm_b,
        "animal": animal,
        "other_animal": other_animal,
        "boarding": boarding,
        "other_boarding": other_boarding,
        "assignment": assignment,
    }


def login_and_get_token(client, email):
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
    return {"Authorization": f"Bearer {token}"}


def create_care_record(records):
    record = AnimalCareRecord(
        animal_id=records["animal"].id,
        farm_id=records["farm_a"].id,
        boarding_id=records["boarding"].id,
        recorded_by_id=records["manager"].id,
        record_type="feeding",
        description="Scheduled feeding completed.",
    )

    db.session.add(record)
    db.session.commit()

    return record


# ---------------------------------------------------------
# Authentication
# ---------------------------------------------------------

def test_get_care_records_requires_authentication(client, records):
    response = client.get(
        f"/api/v1/animals/{records['animal'].id}/care-records"
    )

    assert response.status_code == 401


def test_create_care_record_requires_authentication(client, records):
    response = client.post(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        json={
            "boarding_id": records["boarding"].id,
            "record_type": "feeding",
            "description": "Scheduled feeding.",
        },
    )

    assert response.status_code == 401


def test_update_care_record_requires_authentication(
    client, records, app
):
    with app.app_context():
        record = create_care_record(records)

        response = client.patch(
            f"/api/v1/care-records/{record.id}",
            json={"description": "Updated observation."},
        )

    assert response.status_code == 401


# ---------------------------------------------------------
# Read permissions
# ---------------------------------------------------------

def test_owner_can_view_own_animal_care_records(
    client, records, app
):
    with app.app_context():
        record = create_care_record(records)
        record_id = record.id

    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.get(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    returned_ids = {
        item["id"] for item in response.json["care_records"]
    }

    assert record_id in returned_ids


def test_owner_cannot_view_another_owners_records(
    client, records
):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.get(
        f"/api/v1/animals/{records['other_animal'].id}/care-records",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_admin_can_view_animal_care_records(
    client, records, app
):
    with app.app_context():
        record = create_care_record(records)
        record_id = record.id

    token = login_and_get_token(
        client, records["admin"].email
    )

    response = client.get(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    returned_ids = {
        item["id"] for item in response.json["care_records"]
    }

    assert record_id in returned_ids


def test_manager_can_view_assigned_farm_animal_records(
    client, records, app
):
    with app.app_context():
        record = create_care_record(records)
        record_id = record.id

    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.get(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    returned_ids = {
        item["id"] for item in response.json["care_records"]
    }

    assert record_id in returned_ids


def test_unassigned_manager_cannot_view_animal_records(
    client, records, app
):
    token = login_and_get_token(
        client, records["other_manager"].email
    )

    response = client.get(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["care_records"] == []


def test_nonexistent_animal_returns_404(client, records):
    token = login_and_get_token(
        client, records["admin"].email
    )

    response = client.get(
        "/api/v1/animals/99999/care-records",
        headers=auth_headers(token),
    )

    assert response.status_code == 404


# ---------------------------------------------------------
# Record creation
# ---------------------------------------------------------

def test_assigned_manager_can_create_care_record(
    client, records
):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
        json={
            "boarding_id": records["boarding"].id,
            "record_type": "feeding",
            "description": "Scheduled feeding completed.",
        },
    )

    assert response.status_code == 201
    assert response.json["care_record"]["animal_id"] == (
        records["animal"].id
    )
    assert response.json["care_record"]["recorded_by_id"] == (
        records["manager"].id
    )


@pytest.mark.parametrize("role", ["owner", "admin"])
def test_owner_and_admin_cannot_create_records(
    client, records, role
):
    token = login_and_get_token(
        client, records[role].email
    )

    response = client.post(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
        json={
            "boarding_id": records["boarding"].id,
            "record_type": "feeding",
            "description": "Scheduled feeding.",
        },
    )

    assert response.status_code == 403


def test_unassigned_manager_cannot_create_record(
    client, records
):
    token = login_and_get_token(
        client, records["other_manager"].email
    )

    response = client.post(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
        json={
            "boarding_id": records["boarding"].id,
            "record_type": "feeding",
            "description": "Scheduled feeding.",
        },
    )

    assert response.status_code == 403


def test_revoked_manager_cannot_create_record(
    client, records, app
):
    with app.app_context():
        records["assignment"].status = "revoked"
        from datetime import datetime, timezone
        records["assignment"].revoked_at = datetime.now(timezone.utc)
        db.session.commit()

    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
        json={
            "boarding_id": records["boarding"].id,
            "record_type": "feeding",
            "description": "Scheduled feeding.",
        },
    )

    assert response.status_code == 403


def test_create_record_rejects_missing_boarding_id(
    client, records
):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
        json={
            "record_type": "feeding",
            "description": "Scheduled feeding.",
        },
    )

    assert response.status_code == 400


def test_create_record_rejects_unsupported_fields(
    client, records
):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/animals/{records['animal'].id}/care-records",
        headers=auth_headers(token),
        json={
            "boarding_id": records["boarding"].id,
            "record_type": "feeding",
            "description": "Scheduled feeding.",
            "recorded_by_id": records["owner"].id,
        },
    )

    assert response.status_code == 400


# ---------------------------------------------------------
# Record updates
# ---------------------------------------------------------

def test_assigned_manager_can_update_care_record(
    client, records, app
):
    with app.app_context():
        record = create_care_record(records)
        record_id = record.id

    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.patch(
        f"/api/v1/care-records/{record_id}",
        headers=auth_headers(token),
        json={
            "description": "Updated feeding observation.",
        },
    )

    assert response.status_code == 200
    assert response.json["care_record"]["description"] == (
        "Updated feeding observation."
    )


@pytest.mark.parametrize("role", ["owner", "admin"])
def test_owner_and_admin_cannot_update_records(
    client, records, app, role
):
    with app.app_context():
        record = create_care_record(records)
        record_id = record.id

    token = login_and_get_token(
        client, records[role].email
    )

    response = client.patch(
        f"/api/v1/care-records/{record_id}",
        headers=auth_headers(token),
        json={"description": "Attempted update."},
    )

    assert response.status_code == 403


def test_update_rejects_immutable_fields(
    client, records, app
):
    with app.app_context():
        record = create_care_record(records)
        record_id = record.id

    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.patch(
        f"/api/v1/care-records/{record_id}",
        headers=auth_headers(token),
        json={"recorded_by_id": records["owner"].id},
    )

    assert response.status_code == 400


def test_update_rejects_empty_payload(
    client, records, app
):
    with app.app_context():
        record = create_care_record(records)
        record_id = record.id

    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.patch(
        f"/api/v1/care-records/{record_id}",
        headers=auth_headers(token),
        json={},
    )

    assert response.status_code == 400


def test_update_nonexistent_record_returns_404(
    client, records
):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.patch(
        "/api/v1/care-records/99999",
        headers=auth_headers(token),
        json={"description": "Updated observation."},
    )

    assert response.status_code == 404
