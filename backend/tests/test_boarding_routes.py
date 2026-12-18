
from datetime import date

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
    JWT_SECRET_KEY = "test-jwt-secret-for-boarding-route-tests-2026"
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
            email="boarding-api-admin@test.com",
            phone_number="0711000001",
            role="admin",
        ),
        "owner": User(
            first_name="Animal",
            last_name="Owner",
            email="boarding-api-owner@test.com",
            phone_number="0711000002",
            role="farmer",
        ),
        "farm_owner": User(
            first_name="Farm",
            last_name="Owner",
            email="boarding-api-farm@test.com",
            phone_number="0711000003",
            role="farmer",
        ),
        "other_owner": User(
            first_name="Other",
            last_name="Owner",
            email="boarding-api-other@test.com",
            phone_number="0711000004",
            role="farmer",
        ),
        "manager": User(
            first_name="Farm",
            last_name="Manager",
            email="boarding-api-manager@test.com",
            phone_number="0711000005",
            role="farm_manager",
        ),
    }

    for user in users.values():
        user.set_password("test-password")

    db.session.add_all(users.values())
    db.session.flush()

    farm = Farm(
        owner_id=users["farm_owner"].id,
        name="Sunrise Farm",
        county="Meru",
        capacity=20,
        available_capacity=15,
        status="active",
        currency="KES",
    )

    other_farm = Farm(
        owner_id=users["other_owner"].id,
        name="Green Valley Farm",
        county="Tharaka Nithi",
        capacity=10,
        available_capacity=8,
        status="active",
        currency="KES",
    )

    db.session.add_all([farm, other_farm])
    db.session.flush()

    animal = Animal(
        owner_id=users["owner"].id,
        tag_number="BOARD-API-001",
        name="Daisy",
        species="cattle",
        gender="female",
    )

    other_animal = Animal(
        owner_id=users["other_owner"].id,
        tag_number="BOARD-API-002",
        name="Bella",
        species="cattle",
        gender="female",
    )

    db.session.add_all([animal, other_animal])
    db.session.flush()

    boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm.id,
        requested_by_id=users["owner"].id,
        start_date=date(2026, 12, 20),
        agreed_monthly_rate=5000,
        status="active",
    )

    pending_boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm.id,
        requested_by_id=users["owner"].id,
        start_date=date(2026, 12, 21),
        status="pending",
    )

    other_boarding = Boarding(
        animal_id=other_animal.id,
        farm_id=other_farm.id,
        requested_by_id=users["other_owner"].id,
        start_date=date(2026, 12, 20),
        agreed_monthly_rate=4500,
        status="active",
    )

    db.session.add_all([
        boarding,
        pending_boarding,
        other_boarding,
    ])
    db.session.flush()

    assignment = FarmManagerAssignment(
        user_id=users["manager"].id,
        farm_id=farm.id,
        assigned_by_id=users["farm_owner"].id,
        status="active",
    )

    db.session.add(assignment)
    db.session.commit()

    return {
        **users,
        "farm": farm,
        "other_farm": other_farm,
        "animal": animal,
        "other_animal": other_animal,
        "boarding": boarding,
        "pending_boarding": pending_boarding,
        "other_boarding": other_boarding,
        "assignment": assignment,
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


# ---------------------------------------------------------
# Authentication
# ---------------------------------------------------------

def test_list_boardings_requires_authentication(client):
    response = client.get("/api/v1/boardings")
    assert response.status_code == 401


def test_create_boarding_requires_authentication(client, records):
    response = client.post(
        "/api/v1/boardings",
        json={
            "animal_id": records["animal"].id,
            "farm_id": records["farm"].id,
            "start_date": "2026-12-22",
        },
    )

    assert response.status_code == 401


# ---------------------------------------------------------
# Create boarding request
# ---------------------------------------------------------

def test_animal_owner_can_create_boarding_request(
    client, records
):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        "/api/v1/boardings",
        headers=auth_headers(token),
        json={
            "animal_id": records["animal"].id,
            "farm_id": records["farm"].id,
            "start_date": "2026-12-22",
            "notes": "Initial boarding request.",
        },
    )

    assert response.status_code == 201

    boarding = response.json["boarding"]

    assert boarding["animal_id"] == records["animal"].id
    assert boarding["farm_id"] == records["farm"].id
    assert boarding["status"] == "pending"
    assert boarding["agreed_monthly_rate"] is None
    assert boarding["currency"] == "KES"


def test_create_boarding_rejects_unknown_fields(
    client, records
):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        "/api/v1/boardings",
        headers=auth_headers(token),
        json={
            "animal_id": records["animal"].id,
            "farm_id": records["farm"].id,
            "start_date": "2026-12-22",
            "status": "active",
        },
    )

    assert response.status_code == 400


def test_create_boarding_rejects_invalid_date(
    client, records
):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        "/api/v1/boardings",
        headers=auth_headers(token),
        json={
            "animal_id": records["animal"].id,
            "farm_id": records["farm"].id,
            "start_date": "22-12-2026",
        },
    )

    assert response.status_code == 400


def test_create_boarding_rejects_invalid_ids(
    client, records
):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        "/api/v1/boardings",
        headers=auth_headers(token),
        json={
            "animal_id": True,
            "farm_id": records["farm"].id,
            "start_date": "2026-12-22",
        },
    )

    assert response.status_code == 400


def test_manager_cannot_create_boarding_request(
    client, records
):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        "/api/v1/boardings",
        headers=auth_headers(token),
        json={
            "animal_id": records["animal"].id,
            "farm_id": records["farm"].id,
            "start_date": "2026-12-22",
        },
    )

    assert response.status_code == 403


# ---------------------------------------------------------
# List boardings and visibility
# ---------------------------------------------------------

def test_admin_can_list_all_boardings(client, records):
    token = login_and_get_token(
        client, records["admin"].email
    )

    response = client.get(
        "/api/v1/boardings",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json["boardings"]) == 3


def test_animal_owner_sees_own_animal_boardings(
    client, records
):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.get(
        "/api/v1/boardings",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json["boardings"]) == 2


def test_farm_owner_sees_own_farm_boardings(
    client, records
):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.get(
        "/api/v1/boardings",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json["boardings"]) == 2


def test_manager_sees_only_active_assigned_farm_boardings(
    client, records
):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.get(
        "/api/v1/boardings",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert len(response.json["boardings"]) == 1
    assert response.json["boardings"][0]["status"] == "active"


# ---------------------------------------------------------
# Retrieve individual boarding
# ---------------------------------------------------------

def test_animal_owner_can_retrieve_own_boarding(
    client, records
):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.get(
        f"/api/v1/boardings/{records['boarding'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["boarding"]["id"] == records["boarding"].id


def test_unrelated_farmer_cannot_retrieve_boarding(
    client, records
):
    token = login_and_get_token(
        client, records["other_owner"].email
    )

    response = client.get(
        f"/api/v1/boardings/{records['boarding'].id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_retrieve_nonexistent_boarding_returns_404(
    client, records
):
    token = login_and_get_token(
        client, records["admin"].email
    )

    response = client.get(
        "/api/v1/boardings/99999",
        headers=auth_headers(token),
    )

    assert response.status_code == 404


# ---------------------------------------------------------
# Boarding rate negotiation
# ---------------------------------------------------------

def test_farm_owner_can_propose_boarding_rate(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/propose-rate",
        headers=auth_headers(token),
        json={"monthly_rate": "6500.00"},
    )

    assert response.status_code == 201

    proposal = response.json["rate_proposal"]

    assert proposal["monthly_rate"] == "6500.00"
    assert proposal["currency"] == "KES"
    assert proposal["status"] == "proposed"


def test_animal_owner_can_accept_proposed_rate(client, records):
    farm_token = login_and_get_token(
        client, records["farm_owner"].email
    )

    proposal_response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/propose-rate",
        headers=auth_headers(farm_token),
        json={"monthly_rate": "6500.00"},
    )

    assert proposal_response.status_code == 201

    owner_token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/accept-rate",
        headers=auth_headers(owner_token),
    )

    assert response.status_code == 200

    boarding = response.json["boarding"]

    assert boarding["status"] == "pending"
    assert boarding["agreed_monthly_rate"] == "6500.00"
    assert boarding["currency"] == "KES"
    assert boarding["rate_proposals"][0]["status"] == "accepted"


def test_animal_owner_can_decline_proposed_rate(client, records):
    farm_token = login_and_get_token(
        client, records["farm_owner"].email
    )

    proposal_response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/propose-rate",
        headers=auth_headers(farm_token),
        json={"monthly_rate": "6500.00"},
    )

    assert proposal_response.status_code == 201

    owner_token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/decline-rate",
        headers=auth_headers(owner_token),
        json={"response_note": "The proposed rate is too high."},
    )

    assert response.status_code == 200

    boarding = response.json["boarding"]

    assert boarding["status"] == "cancelled"
    assert boarding["rate_proposals"][0]["status"] == "declined"
    assert boarding["rate_proposals"][0]["response_note"] == (
        "The proposed rate is too high."
    )


def test_animal_owner_cannot_propose_rate(client, records):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/propose-rate",
        headers=auth_headers(token),
        json={"monthly_rate": "6500.00"},
    )

    assert response.status_code == 403


def test_farm_owner_cannot_accept_own_rate_proposal(client, records):
    farm_token = login_and_get_token(
        client, records["farm_owner"].email
    )

    proposal_response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/propose-rate",
        headers=auth_headers(farm_token),
        json={"monthly_rate": "6500.00"},
    )

    assert proposal_response.status_code == 201

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/accept-rate",
        headers=auth_headers(farm_token),
    )

    assert response.status_code == 403


def test_manager_cannot_propose_boarding_rate(client, records):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/propose-rate",
        headers=auth_headers(token),
        json={"monthly_rate": "6500.00"},
    )

    assert response.status_code == 403


def test_propose_rate_rejects_invalid_rate(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/propose-rate",
        headers=auth_headers(token),
        json={"monthly_rate": "-500"},
    )

    assert response.status_code == 400


def test_propose_rate_rejects_unknown_fields(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/propose-rate",
        headers=auth_headers(token),
        json={
            "monthly_rate": "6500.00",
            "status": "approved",
        },
    )

    assert response.status_code == 400


def test_accept_rate_without_proposal_returns_conflict(client, records):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/accept-rate",
        headers=auth_headers(token),
    )

    assert response.status_code == 409

# ---------------------------------------------------------
# Boarding lifecycle
# ---------------------------------------------------------

def prepare_accepted_rate(client, records, boarding):
    """Propose and accept a rate so a pending boarding can be approved."""
    farm_token = login_and_get_token(
        client, records["farm_owner"].email
    )

    proposal_response = client.post(
        f"/api/v1/boardings/{boarding.id}/propose-rate",
        headers=auth_headers(farm_token),
        json={"monthly_rate": "6500.00"},
    )
    assert proposal_response.status_code == 201

    owner_token = login_and_get_token(
        client, records["owner"].email
    )

    acceptance_response = client.post(
        f"/api/v1/boardings/{boarding.id}/accept-rate",
        headers=auth_headers(owner_token),
    )
    assert acceptance_response.status_code == 200


def approve_pending_boarding(client, records, boarding):
    """Prepare and approve a pending boarding."""
    prepare_accepted_rate(client, records, boarding)

    farm_token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{boarding.id}/approve",
        headers=auth_headers(farm_token),
    )
    assert response.status_code == 200
    return response


def test_approval_requires_accepted_rate(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/approve",
        headers=auth_headers(token),
    )

    assert response.status_code == 409


def test_farm_owner_can_approve_after_rate_acceptance(client, records):
    initial_capacity = records["farm"].available_capacity

    response = approve_pending_boarding(
        client, records, records["pending_boarding"]
    )

    boarding = response.json["boarding"]

    assert boarding["status"] == "approved"
    assert boarding["approved_by_id"] == records["farm_owner"].id

    db.session.refresh(records["farm"])
    assert records["farm"].available_capacity == initial_capacity - 1


def test_admin_can_approve_after_rate_acceptance(client, records):
    prepare_accepted_rate(
        client, records, records["pending_boarding"]
    )

    token = login_and_get_token(
        client, records["admin"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/approve",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["boarding"]["status"] == "approved"
    assert response.json["boarding"]["approved_by_id"] == records["admin"].id


def test_manager_cannot_approve_boarding(client, records):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/approve",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_farm_owner_can_reject_pending_boarding(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/reject",
        headers=auth_headers(token),
        json={"rejection_reason": "Farm capacity planning."},
    )

    assert response.status_code == 200

    boarding = response.json["boarding"]
    assert boarding["status"] == "rejected"
    assert boarding["rejection_reason"] == "Farm capacity planning."
    assert boarding["rejected_by_id"] == records["farm_owner"].id


def test_rejection_rejects_non_text_reason(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/reject",
        headers=auth_headers(token),
        json={"rejection_reason": 123},
    )

    assert response.status_code == 400


def test_cannot_reject_active_boarding(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['boarding'].id}/reject",
        headers=auth_headers(token),
    )

    assert response.status_code == 409


def test_assigned_manager_can_activate_approved_boarding(client, records):
    approve_pending_boarding(
        client, records, records["pending_boarding"]
    )

    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/activate",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    boarding = response.json["boarding"]
    assert boarding["status"] == "active"
    assert boarding["activated_by_id"] == records["manager"].id


def test_cannot_activate_pending_boarding(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/activate",
        headers=auth_headers(token),
    )

    assert response.status_code == 409


def test_assigned_manager_can_complete_active_boarding(client, records):
    initial_capacity = records["farm"].available_capacity

    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['boarding'].id}/complete",
        headers=auth_headers(token),
    )

    assert response.status_code == 200

    boarding = response.json["boarding"]
    assert boarding["status"] == "completed"
    assert boarding["completed_by_id"] == records["manager"].id

    db.session.refresh(records["farm"])
    assert records["farm"].available_capacity == initial_capacity + 1


def test_cannot_complete_pending_boarding(client, records):
    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/complete",
        headers=auth_headers(token),
    )

    assert response.status_code == 409


def test_animal_owner_can_cancel_pending_boarding(client, records):
    initial_capacity = records["farm"].available_capacity

    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/cancel",
        headers=auth_headers(token),
        json={"cancellation_reason": "No longer required."},
    )

    assert response.status_code == 200

    boarding = response.json["boarding"]
    assert boarding["status"] == "cancelled"
    assert boarding["cancellation_reason"] == "No longer required."
    assert boarding["cancelled_by_id"] == records["owner"].id

    db.session.refresh(records["farm"])
    assert records["farm"].available_capacity == initial_capacity


def test_animal_owner_can_cancel_approved_boarding(client, records):
    initial_capacity = records["farm"].available_capacity

    approve_pending_boarding(
        client, records, records["pending_boarding"]
    )

    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/cancel",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json["boarding"]["status"] == "cancelled"

    db.session.refresh(records["farm"])
    assert records["farm"].available_capacity == initial_capacity


def test_animal_owner_cannot_cancel_active_boarding(client, records):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['boarding'].id}/cancel",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_manager_cannot_cancel_boarding(client, records):
    token = login_and_get_token(
        client, records["manager"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['boarding'].id}/cancel",
        headers=auth_headers(token),
    )

    assert response.status_code == 403


def test_farm_owner_can_cancel_active_boarding(client, records):
    initial_capacity = records["farm"].available_capacity

    token = login_and_get_token(
        client, records["farm_owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['boarding'].id}/cancel",
        headers=auth_headers(token),
        json={"cancellation_reason": "Farm operations changed."},
    )

    assert response.status_code == 200
    assert response.json["boarding"]["status"] == "cancelled"

    db.session.refresh(records["farm"])
    assert records["farm"].available_capacity == initial_capacity + 1


def test_cancel_rejects_non_text_reason(client, records):
    token = login_and_get_token(
        client, records["owner"].email
    )

    response = client.post(
        f"/api/v1/boardings/{records['pending_boarding'].id}/cancel",
        headers=auth_headers(token),
        json={"cancellation_reason": 123},
    )
    assert response.status_code == 400
