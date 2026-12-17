import pytest

from app import create_app, db
from app.models import User, Farm, FarmManagerAssignment
from app.services.farm_pricing_service import set_farm_rate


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
            email="pricing-admin@test.com",
            phone_number="0730000101",
            role="admin",
        ),
        "owner": User(
            first_name="Farm",
            last_name="Owner",
            email="pricing-owner@test.com",
            phone_number="0730000102",
            role="farmer",
        ),
        "other_farmer": User(
            first_name="Other",
            last_name="Farmer",
            email="pricing-other@test.com",
            phone_number="0730000103",
            role="farmer",
        ),
        "manager": User(
            first_name="Farm",
            last_name="Manager",
            email="pricing-manager@test.com",
            phone_number="0730000104",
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


def create_assignment(records):
    assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["owner"].id,
        status="active",
    )

    db.session.add(assignment)
    db.session.commit()


def test_farm_owner_can_set_initial_rate(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        json={"monthly_rate": "1500.00"},
    )

    assert response.status_code == 200
    assert response.json["pricing"]["monthly_rate"] == "1500.00"
    assert response.json["pricing"]["currency"] == "KES"


def test_farm_owner_can_update_existing_rate(client, records):
    token = login_and_get_token(client, records["owner"].email)

    client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        json={"monthly_rate": "1500.00"},
    )

    response = client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        json={
            "monthly_rate": "2000.00",
            "change_reason": "Increased feeding costs",
        },
    )

    assert response.status_code == 200
    assert response.json["pricing"]["monthly_rate"] == "2000.00"


def test_farm_owner_can_view_current_pricing(client, records):
    token = login_and_get_token(client, records["owner"].email)

    client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        json={"monthly_rate": "1500.00"},
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["pricing"]["monthly_rate"] == "1500.00"


def test_assigned_manager_can_view_current_pricing(
    client, records, app
):
    with app.app_context():
        create_assignment(records)

    token = login_and_get_token(client, records["manager"].email)

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["pricing"]["farm_id"] == records["farm"].id


def test_admin_can_view_current_pricing(client, records):
    token = login_and_get_token(client, records["admin"].email)

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
    )

    assert response.status_code == 200


def test_unrelated_farmer_cannot_view_pricing(client, records):
    token = login_and_get_token(
        client, records["other_farmer"].email
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


@pytest.mark.parametrize("user_type", ["admin", "manager"])
def test_admin_and_manager_cannot_update_farm_rate(
    client, records, app, user_type
):
    if user_type == "manager":
        with app.app_context():
            create_assignment(records)

    token = login_and_get_token(
        client, records[user_type].email
    )

    response = client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        json={"monthly_rate": "2500.00"},
    )

    assert response.status_code == 403


def test_owner_cannot_update_another_owners_farm_rate(
    client, records
):
    # The second farm belongs to the same owner in this fixture.
    # Use the unrelated farmer to verify the ownership restriction.
    token = login_and_get_token(
        client, records["other_farmer"].email
    )

    response = client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        json={"monthly_rate": "2500.00"},
    )

    assert response.status_code == 403


def test_missing_monthly_rate_returns_400(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        json={},
    )

    assert response.status_code == 400


def test_invalid_monthly_rate_returns_400(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        json={"monthly_rate": "-100"},
    )

    assert response.status_code == 400


def test_non_json_update_body_returns_400(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.put(
        f"/api/v1/farms/{records['farm'].id}/pricing",
        headers=auth_headers(token),
        data="invalid request",
        content_type="text/plain",
    )

    assert response.status_code == 400


def test_nonexistent_farm_pricing_returns_404(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.get(
        "/api/v1/farms/99999/pricing",
        headers=auth_headers(token),
    )

    assert response.status_code == 404


def test_nonexistent_farm_rate_update_returns_404(client, records):
    token = login_and_get_token(client, records["owner"].email)

    response = client.put(
        "/api/v1/farms/99999/pricing",
        headers=auth_headers(token),
        json={"monthly_rate": "1500.00"},
    )

    assert response.status_code == 404


def test_pricing_history_is_returned_newest_first(
    client, records, app
):
    with app.app_context():
        set_farm_rate(
            records["owner"],
            records["farm"].id,
            "1500.00",
            "Initial rate",
        )

        set_farm_rate(
            records["owner"],
            records["farm"].id,
            "2000.00",
            "Rate adjustment",
        )

    token = login_and_get_token(client, records["owner"].email)

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/pricing/history",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    history = response.json["history"]

    assert len(history) == 2
    assert history[0]["new_rate"] == "2000.00"
    assert history[1]["new_rate"] == "1500.00"
    assert history[0]["previous_rate"] == "1500.00"
    assert history[1]["previous_rate"] is None


def test_assigned_manager_can_view_pricing_history(
    client, records, app
):
    with app.app_context():
        create_assignment(records)

        set_farm_rate(
            records["owner"],
            records["farm"].id,
            "1500.00",
        )

    token = login_and_get_token(client, records["manager"].email)

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/pricing/history",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json["history"]) == 1


def test_unrelated_farmer_cannot_view_pricing_history(
    client, records
):
    token = login_and_get_token(
        client, records["other_farmer"].email
    )

    response = client.get(
        f"/api/v1/farms/{records['farm'].id}/pricing/history",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_pricing_endpoints_require_authentication(client, records):
    farm_id = records["farm"].id

    get_response = client.get(
        f"/api/v1/farms/{farm_id}/pricing"
    )

    history_response = client.get(
        f"/api/v1/farms/{farm_id}/pricing/history"
    )

    put_response = client.put(
        f"/api/v1/farms/{farm_id}/pricing",
        json={"monthly_rate": "1500.00"},
    )

    assert get_response.status_code == 401
    assert history_response.status_code == 401
    assert put_response.status_code == 401
