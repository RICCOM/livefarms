from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app import create_app, db
from app.models import (
    User,
    Farm,
    Animal,
    Boarding,
    FarmManagerAssignment,
)


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret-for-animal-routes"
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
            email="animal-route-admin@test.com",
            phone_number="0750000001",
            role="admin",
        ),
        "owner": User(
            first_name="Animal",
            last_name="Owner",
            email="animal-route-owner@test.com",
            phone_number="0750000002",
            role="farmer",
        ),
        "other_farmer": User(
            first_name="Other",
            last_name="Farmer",
            email="animal-route-other@test.com",
            phone_number="0750000003",
            role="farmer",
        ),
        "manager": User(
            first_name="Farm",
            last_name="Manager",
            email="animal-route-manager@test.com",
            phone_number="0750000004",
            role="farm_manager",
        ),
    }

    for user in users.values():
        user.set_password("test-password")

    db.session.add_all(users.values())
    db.session.flush()

    farm = Farm(
        owner_id=users["owner"].id,
        name="Animal Route Test Farm",
        county="Meru",
        capacity=100,
        available_capacity=80,
    )

    another_farm = Farm(
        owner_id=users["owner"].id,
        name="Another Route Test Farm",
        county="Meru",
        capacity=50,
        available_capacity=40,
    )

    db.session.add_all([farm, another_farm])
    db.session.flush()

    animal = Animal(
        owner_id=users["owner"].id,
        tag_number="ROUTE-ANIMAL-001",
        species="Cattle",
        gender="Female",
    )

    other_animal = Animal(
        owner_id=users["other_farmer"].id,
        tag_number="ROUTE-ANIMAL-002",
        species="Goat",
        gender="Male",
    )

    db.session.add_all([animal, other_animal])
    db.session.commit()

    return {
        **users,
        "farm": farm,
        "another_farm": another_farm,
        "animal": animal,
        "other_animal": other_animal,
    }


def login_and_get_token(client, email):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "test-password",
        },
    )

    assert response.status_code == 200
    return response.json["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def create_assignment(records):
    assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["owner"].id,
        status="active",
    )

    db.session.add(assignment)
    db.session.commit()
    return assignment


def create_boarding(records, animal=None, farm=None, status="active"):
    boarding = Boarding(
        animal_id=(animal or records["animal"]).id,
        farm_id=(farm or records["farm"]).id,
        requested_by_id=records["owner"].id,
        start_date=date(2026, 1, 1),
        agreed_monthly_rate=Decimal("5000.00"),
        status=status,
    )

    db.session.add(boarding)
    db.session.commit()
    return boarding


# Registration

def test_farmer_can_register_animal_without_a_farm(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
        json={
            "tag_number": "NEW-ROUTE-001",
            "species": "Cattle",
            "gender": "Female",
        },
    )

    assert response.status_code == 201

    animal = response.json["animal"]

    assert animal["owner_id"] == records["owner"].id
    assert animal["tag_number"] == "NEW-ROUTE-001"
    assert animal["status"] == "registered"
    assert animal["health_status"] == "unknown"


def test_registration_accepts_optional_animal_fields(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
        json={
            "tag_number": "NEW-ROUTE-002",
            "name": "Daisy",
            "species": "Cattle",
            "breed": "Friesian",
            "gender": "Female",
            "date_of_birth": "2024-05-10",
            "weight_kg": 250.50,
            "health_status": "Under observation",
            "description": "Young dairy cow",
        },
    )

    assert response.status_code == 201

    animal = response.json["animal"]

    assert animal["name"] == "Daisy"
    assert animal["breed"] == "Friesian"
    assert animal["date_of_birth"] == "2024-05-10"
    assert Decimal(animal["weight_kg"]) == Decimal("250.50")
    assert animal["health_status"] == "Under observation"


def test_registration_rejects_missing_json(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
    )

    assert response.status_code == 400


def test_registration_rejects_missing_required_fields(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
        json={"tag_number": "NEW-ROUTE-003"},
    )

    assert response.status_code == 400


def test_registration_rejects_invalid_date(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
        json={
            "tag_number": "NEW-ROUTE-004",
            "species": "Cattle",
            "gender": "Female",
            "date_of_birth": "10-05-2024",
        },
    )

    assert response.status_code == 400


def test_registration_rejects_duplicate_tag_number(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
        json={
            "tag_number": "ROUTE-ANIMAL-001",
            "species": "Cattle",
            "gender": "Female",
        },
    )

    assert response.status_code == 409


def test_registration_rejects_client_supplied_owner_id(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
        json={
            "tag_number": "NEW-ROUTE-005",
            "species": "Cattle",
            "gender": "Female",
            "owner_id": records["other_farmer"].id,
        },
    )

    assert response.status_code == 400


def test_registration_rejects_client_supplied_status(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
        json={
            "tag_number": "NEW-ROUTE-006",
            "species": "Cattle",
            "gender": "Female",
            "status": "active",
        },
    )

    assert response.status_code == 400


@pytest.mark.parametrize("role", ["admin", "manager"])
def test_non_farmer_cannot_register_animals(
    client, records, role
):
    token = login_and_get_token(client, records[role].email)

    response = client.post(
        "/api/v1/animals",
        headers=auth_headers(token),
        json={
            "tag_number": f"DENIED-{role}",
            "species": "Cattle",
            "gender": "Female",
        },
    )

    assert response.status_code == 403


# Listing

def test_farmer_can_list_own_animals(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.get(
        "/api/v1/animals",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    animals = response.json["animals"]

    assert len(animals) == 1
    assert animals[0]["id"] == records["animal"].id


def test_farmer_cannot_list_other_farmers_animals(
    client, records
):
    token = login_and_get_token(
        client, records["other_farmer"].email
    )

    response = client.get(
        "/api/v1/animals",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    animals = response.json["animals"]

    assert len(animals) == 1
    assert animals[0]["id"] == records["other_animal"].id


def test_admin_can_list_all_animals(client, records):
    token = login_and_get_token(client, records["admin"].email)

    response = client.get(
        "/api/v1/animals",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json["animals"]) == 2


def test_manager_can_list_animals_at_assigned_farm(
    client, records, app
):
    create_assignment(records)
    create_boarding(records)

    token = login_and_get_token(client, records["manager"].email)

    response = client.get(
        "/api/v1/animals",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json["animals"]) == 1
    assert response.json["animals"][0]["id"] == records["animal"].id


def test_manager_cannot_list_animals_without_active_boarding(
    client, records
):
    create_assignment(records)

    token = login_and_get_token(client, records["manager"].email)

    response = client.get(
        "/api/v1/animals",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["animals"] == []


def test_manager_cannot_list_animals_at_unassigned_farm(
    client, records
):
    create_boarding(
        records,
        farm=records["another_farm"],
    )

    token = login_and_get_token(client, records["manager"].email)

    response = client.get(
        "/api/v1/animals",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["animals"] == []


# Retrieval

def test_farmer_can_retrieve_own_animal(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.get(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["animal"]["id"] == records["animal"].id


def test_farmer_cannot_retrieve_another_farmers_animal(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.get(
        f"/api/v1/animals/{records['other_animal'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_admin_can_retrieve_any_animal(client, records):
    token = login_and_get_token(client, records["admin"].email)

    response = client.get(
        f"/api/v1/animals/{records['other_animal'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200


def test_manager_can_retrieve_animal_at_assigned_farm(
    client, records
):
    create_assignment(records)
    create_boarding(records)

    token = login_and_get_token(client, records["manager"].email)

    response = client.get(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200


def test_manager_cannot_retrieve_animal_at_unassigned_farm(
    client, records
):
    create_boarding(records)

    token = login_and_get_token(client, records["manager"].email)

    response = client.get(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_retrieving_nonexistent_animal_returns_404(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.get(
        "/api/v1/animals/99999",
        headers=auth_headers(token),
    )

    assert response.status_code == 404


# Updates

def test_farmer_can_update_own_animal(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
        json={"name": "Daisy", "health_status": "Healthy"},
    )

    assert response.status_code == 200
    assert response.json["animal"]["name"] == "Daisy"
    assert response.json["animal"]["health_status"] == "Healthy"


def test_farmer_cannot_update_another_farmers_animal(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        f"/api/v1/animals/{records['other_animal'].id}",
        headers=auth_headers(token),
        json={"name": "Unauthorized"},
    )

    assert response.status_code == 403


def test_admin_can_update_another_farmers_animal(
    client, records
):
    token = login_and_get_token(client, records["admin"].email)

    response = client.patch(
        f"/api/v1/animals/{records['other_animal'].id}",
        headers=auth_headers(token),
        json={"name": "Admin Updated"},
    )

    assert response.status_code == 200
    assert response.json["animal"]["name"] == "Admin Updated"
    assert response.json["animal"]["owner_id"] == records["other_farmer"].id


def test_manager_cannot_update_animal(client, records):
    token = login_and_get_token(client, records["manager"].email)

    response = client.patch(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
        json={"name": "Manager Updated"},
    )

    assert response.status_code == 403


@pytest.mark.parametrize(
    "field,value",
    [
        ("owner_id", 999),
        ("status", "active"),
    ],
)
def test_update_rejects_immutable_fields(
    client, records, field, value
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
        json={field: value},
    )

    assert response.status_code == 400


def test_update_rejects_empty_payload(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
        json={},
    )

    assert response.status_code == 400


def test_update_rejects_invalid_date(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
        json={"date_of_birth": "not-a-date"},
    )

    assert response.status_code == 400


def test_update_rejects_duplicate_tag_number(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
        json={"tag_number": "ROUTE-ANIMAL-002"},
    )

    assert response.status_code == 409


def test_update_rejects_non_positive_weight(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
        json={"weight_kg": 0},
    )

    assert response.status_code == 400


def test_update_preserves_operational_status(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
        json={"name": "Updated Name"},
    )

    assert response.status_code == 200
    assert response.json["animal"]["status"] == "registered"


def test_updating_nonexistent_animal_returns_404(
    client, records
):
    token = login_and_get_token(client, records["owner"].email)

    response = client.patch(
        "/api/v1/animals/99999",
        headers=auth_headers(token),
        json={"name": "Missing"},
    )

    assert response.status_code == 404


# Authentication and unsupported methods

def test_listing_animals_requires_authentication(client):
    response = client.get("/api/v1/animals")
    assert response.status_code == 401


def test_registration_requires_authentication(client):
    response = client.post(
        "/api/v1/animals",
        json={
            "tag_number": "UNAUTH-001",
            "species": "Cattle",
            "gender": "Female",
        },
    )

    assert response.status_code == 401


def test_animal_deletion_is_not_supported(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.delete(
        f"/api/v1/animals/{records['animal'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 405
