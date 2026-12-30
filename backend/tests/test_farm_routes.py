
from datetime import datetime, timezone

import pytest

from app import create_app, db
from app.models import User, Farm, FarmManagerAssignment


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret-for-farm-tests-2026-long"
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
            email="farm-admin@test.com",
            phone_number="0730000001",
            role="admin",
        ),
        "owner": User(
            first_name="Farm",
            last_name="Owner",
            email="farm-owner@test.com",
            phone_number="0730000002",
            role="farmer",
        ),
        "other_farmer": User(
            first_name="Other",
            last_name="Farmer",
            email="farm-other@test.com",
            phone_number="0730000003",
            role="farmer",
        ),
        "manager": User(
            first_name="Farm",
            last_name="Manager",
            email="farm-manager@test.com",
            phone_number="0730000004",
            role="farm_manager",
        ),
    }

    for user in users.values():
        user.set_password("SecureTestPassword123!")

    db.session.add_all(users.values())
    db.session.flush()

    farm = Farm(
        owner_id=users["owner"].id,
        name="Meru Dairy Farm",
        description="A dairy farm in Meru County.",
        county="Meru",
        town="Meru",
        physical_address="Meru Town",
        capacity=100,
        available_capacity=80,
        facilities="Water, feeding area",
        status="active",
    )

    another_farm = Farm(
        owner_id=users["owner"].id,
        name="Second Dairy Farm",
        county="Meru",
        town="Maua",
        capacity=50,
        available_capacity=30,
    )

    db.session.add_all([farm, another_farm])
    db.session.commit()

    return {
        **users,
        "farm": farm,
        "another_farm": another_farm,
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


def create_assignment(records, app):
    with app.app_context():
        assignment = FarmManagerAssignment(
            user_id=records["manager"].id,
            farm_id=records["farm"].id,
            assigned_by_id=records["owner"].id,
            status="active",
        )

        db.session.add(assignment)
        db.session.commit()


def test_manager_can_list_assigned_farms(client, records, app):
    create_assignment(records, app)

    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        "/api/v1/farms/assigned",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    farms = response.json["farms"]

    assert len(farms) == 1
    assert farms[0]["id"] == records["farm"].id
    assert farms[0]["name"] == "Meru Dairy Farm"


def test_manager_without_assignments_receives_empty_list(
    client, records
):
    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        "/api/v1/farms/assigned",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["farms"] == []


def test_manager_can_view_assigned_farm_details(
    client, records, app
):
    create_assignment(records, app)

    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    farm = response.json["farm"]

    assert farm["id"] == records["farm"].id
    assert farm["name"] == "Meru Dairy Farm"
    assert farm["county"] == "Meru"
    assert farm["capacity"] == 100


def test_manager_cannot_view_unassigned_farm(
    client, records, app
):
    create_assignment(records, app)

    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['another_farm'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_manager_cannot_view_farm_after_assignment_revocation(
    client, records, app
):
    create_assignment(records, app)

    with app.app_context():
        assignment = FarmManagerAssignment.query.filter_by(
            user_id=records["manager"].id,
            farm_id=records["farm"].id,
            status="active",
        ).first()

        assignment.status = "revoked"
        assignment.revoked_at = datetime.now(timezone.utc)
        db.session.commit()

    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_revoked_assignment_is_excluded_from_assigned_farms(
    client, records, app
):
    with app.app_context():
        assignment = FarmManagerAssignment(
            user_id=records["manager"].id,
            farm_id=records["farm"].id,
            assigned_by_id=records["owner"].id,
            status="revoked",
            revoked_at=datetime.now(timezone.utc),
        )

        db.session.add(assignment)
        db.session.commit()

    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        "/api/v1/farms/assigned",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["farms"] == []


def test_farm_owner_can_view_own_farm(client, records):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["farm"]["id"] == records["farm"].id


def test_unrelated_farmer_cannot_view_farm(client, records):
    token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_admin_can_view_farm(client, records):
    token = login_and_get_token(
        client,
        records["admin"].email,
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200


def test_nonexistent_farm_returns_404(client, records):
    token = login_and_get_token(
        client,
        records["manager"].email,
    )

    response = client.get(
        "/api/v1/farms/999999",
        headers=auth_headers(token),
    )

    assert response.status_code == 404


def test_assigned_farms_endpoint_requires_authentication(client):
    response = client.get("/api/v1/farms/assigned")

    assert response.status_code == 401


def test_farmer_cannot_access_assigned_farms_endpoint(
    client, records
):
    token = login_and_get_token(
        client,
        records["owner"].email,
    )

    response = client.get(
        "/api/v1/farms/assigned",
        headers=auth_headers(token),
    )

    assert response.status_code == 403



def test_farmer_can_discover_active_farms_with_available_capacity(
    client, records
):
    token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.get(
        "/api/v1/farms/discover",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["total"] == 1

    farms = response.json["farms"]

    assert len(farms) == 1
    assert farms[0]["id"] == records["farm"].id
    assert farms[0]["name"] == "Meru Dairy Farm"
    assert farms[0]["county"] == "Meru"
    assert farms[0]["available_capacity"] == 80


def test_discovery_includes_farms_without_configured_monthly_rate(
    client, records
):
    token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.get(
        "/api/v1/farms/discover",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    farm = response.json["farms"][0]

    assert farm["monthly_rate"] is None
    assert farm["currency"] == "KES"



def test_discovery_excludes_active_farms_without_available_capacity(
    client, records, app
):
    with app.app_context():
        full_farm = Farm(
            owner_id=records["owner"].id,
            name="Full Farm",
            county="Meru",
            town="Maua",
            capacity=10,
            available_capacity=0,
            status="active",
        )

        db.session.add(full_farm)
        db.session.commit()
        full_farm_id = full_farm.id

    token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.get(
        "/api/v1/farms/discover",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    farm_ids = [
        farm["id"]
        for farm in response.json["farms"]
    ]

    assert records["farm"].id in farm_ids
    assert full_farm_id not in farm_ids


def test_discovery_excludes_private_farm_fields(
    client, records
):
    token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.get(
        "/api/v1/farms/discover",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    farm = response.json["farms"][0]

    private_fields = {
        "owner_id",
        "physical_address",
        "status",
        "manager_assignments",
        "rate_history",
    }

    assert private_fields.isdisjoint(farm.keys())


@pytest.mark.parametrize("role", ["manager", "admin"])
def test_non_farmer_cannot_discover_hosting_farms(
    client, records, role
):
    token = login_and_get_token(
        client,
        records[role].email,
    )

    response = client.get(
        "/api/v1/farms/discover",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_discovery_endpoint_requires_authentication(client):
    response = client.get("/api/v1/farms/discover")

    assert response.status_code == 401


def test_discovery_returns_empty_list_when_no_farms_are_available(
    client, records, app
):
    with app.app_context():
        Farm.query.update(
            {Farm.available_capacity: 0}
        )
        db.session.commit()

    token = login_and_get_token(
        client,
        records["other_farmer"].email,
    )

    response = client.get(
        "/api/v1/farms/discover",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["farms"] == []
    assert response.json["total"] == 0
