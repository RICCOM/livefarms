
from datetime import  date, datetime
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

from app.services.boarding_service import (
    create_boarding_request,
    get_boarding,
    get_boardings,
    BoardingNotFoundError,
    BoardingPermissionDeniedError,
    InvalidBoardingError,
)

from app.services.boarding_service import (
    propose_boarding_rate,
    accept_boarding_rate,
    decline_boarding_rate,
    BoardingStateError,
    approve_boarding,
    reject_boarding,
    activate_boarding,
    complete_boarding,
    cancel_boarding,
)

class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret"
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
def records(app):
    admin = User(
        first_name="System",
        last_name="Admin",
        email="boarding-admin@test.com",
        phone_number="0711000001",
        role="admin",
    )

    owner = User(
        first_name="Animal",
        last_name="Owner",
        email="boarding-owner@test.com",
        phone_number="0711000002",
        role="farmer",
    )

    farm_owner = User(
        first_name="Farm",
        last_name="Owner",
        email="boarding-farm@test.com",
        phone_number="0711000003",
        role="farmer",
    )

    other_owner = User(
        first_name="Other",
        last_name="Owner",
        email="boarding-other@test.com",
        phone_number="0711000004",
        role="farmer",
    )

    manager = User(
        first_name="Farm",
        last_name="Manager",
        email="boarding-manager@test.com",
        phone_number="0711000005",
        role="farm_manager",
    )

    unrelated_manager = User(
        first_name="Unrelated",
        last_name="Manager",
        email="boarding-manager2@test.com",
        phone_number="0711000006",
        role="farm_manager",
    )

    users = [
        admin,
        owner,
        farm_owner,
        other_owner,
        manager,
        unrelated_manager,
    ]

    for user in users:
        user.set_password("test-password")

    db.session.add_all(users)
    db.session.flush()

    farm = Farm(
        owner_id=farm_owner.id,
        name="Sunrise Farm",
        county="Meru",
        capacity=20,
        available_capacity=15,
        status="active",
        currency="KES",
    )

    inactive_farm = Farm(
        owner_id=farm_owner.id,
        name="Pending Farm",
        county="Meru",
        capacity=10,
        available_capacity=10,
        status="pending",
    )

    other_farm = Farm(
        owner_id=other_owner.id,
        name="Other Farm",
        county="Tharaka Nithi",
        capacity=10,
        available_capacity=10,
        status="active",
    )

    db.session.add_all([farm, inactive_farm, other_farm])
    db.session.flush()

    animal = Animal(
        owner_id=owner.id,
        tag_number="BOARD-001",
        name="Daisy",
        species="cattle",
        gender="female",
    )

    other_animal = Animal(
        owner_id=other_owner.id,
        tag_number="BOARD-002",
        name="Bella",
        species="cattle",
        gender="female",
    )

    db.session.add_all([animal, other_animal])
    db.session.flush()

    boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm.id,
        requested_by_id=owner.id,
        start_date=date(2026, 12, 20),
        agreed_monthly_rate=5000,
        status="active",
    )
    rate_boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm.id,
        requested_by_id=owner.id,
        start_date=date(2026, 12, 21),
        agreed_monthly_rate=None,
        status="pending",
    )

    other_boarding = Boarding(
        animal_id=other_animal.id,
        farm_id=other_farm.id,
        requested_by_id=other_owner.id,
        start_date=date(2026, 12, 20),
        agreed_monthly_rate=4500,
        status="active",
    )

    db.session.add_all([boarding, rate_boarding, other_boarding])
    db.session.flush()

    assignment = FarmManagerAssignment(
        user_id=manager.id,
        farm_id=farm.id,
        assigned_by_id=farm_owner.id,
        status="active",
    )

    db.session.add(assignment)
    db.session.commit()

    return {
        "admin": admin,
        "owner": owner,
        "farm_owner": farm_owner,
        "other_owner": other_owner,
        "manager": manager,
        "unrelated_manager": unrelated_manager,
        "farm": farm,
        "inactive_farm": inactive_farm,
        "other_farm": other_farm,
        "animal": animal,
        "other_animal": other_animal,
        "boarding": boarding,
        "other_boarding": other_boarding,
        "assignment": assignment,
        "rate_boarding": rate_boarding,
    }


def test_animal_owner_can_create_boarding_request(records):
    result = create_boarding_request(
        actor=records["owner"],
        animal_id=records["animal"].id,
        farm_id=records["farm"].id,
        start_date=date(2026, 12, 21),
    )

    assert result.status == "pending"
    assert result.agreed_monthly_rate is None
    assert result.requested_by_id == records["owner"].id
    assert result.currency == "KES"
    assert records["farm"].available_capacity == 15


def test_non_owner_cannot_create_request_for_animal(records):
    with pytest.raises(BoardingPermissionDeniedError):
        create_boarding_request(
            actor=records["other_owner"],
            animal_id=records["animal"].id,
            farm_id=records["farm"].id,
            start_date=date(2026, 12, 21),
        )


def test_farm_manager_cannot_create_boarding_request(records):
    with pytest.raises(BoardingPermissionDeniedError):
        create_boarding_request(
            actor=records["manager"],
            animal_id=records["animal"].id,
            farm_id=records["farm"].id,
            start_date=date(2026, 12, 21),
        )


def test_request_cannot_be_created_for_inactive_farm(records):
    with pytest.raises(InvalidBoardingError):
        create_boarding_request(
            actor=records["owner"],
            animal_id=records["animal"].id,
            farm_id=records["inactive_farm"].id,
            start_date=date(2026, 12, 21),
        )


def test_invalid_boarding_dates_are_rejected(records):
    with pytest.raises(InvalidBoardingError):
        create_boarding_request(
            actor=records["owner"],
            animal_id=records["animal"].id,
            farm_id=records["farm"].id,
            start_date=date(2026, 12, 25),
            end_date=date(2026, 12, 20),
        )


def test_missing_animal_raises_not_found(records):
    with pytest.raises(BoardingNotFoundError):
        create_boarding_request(
            actor=records["owner"],
            animal_id=9999,
            farm_id=records["farm"].id,
            start_date=date(2026, 12, 21),
        )


def test_animal_owner_can_view_own_boardings(records):
    result = get_boardings(records["owner"])

    assert records["boarding"] in result


def test_farm_owner_can_view_farm_boardings(records):
    result = get_boardings(records["farm_owner"])

    assert records["boarding"] in result


def test_admin_can_view_all_boardings(records):
    result = get_boardings(records["admin"])

    assert len(result) == 3


def test_manager_can_view_active_boardings_at_assigned_farm(records):
    result = get_boardings(records["manager"])

    assert records["boarding"] in result
    assert records["other_boarding"] not in result


def test_unassigned_manager_cannot_view_boardings(records):
    assert get_boardings(records["unrelated_manager"]) == []


def test_unrelated_farmer_cannot_view_boarding(records):
    with pytest.raises(BoardingPermissionDeniedError):
        get_boarding(
            records["other_owner"],
            records["boarding"].id,
        )


def test_missing_boarding_raises_not_found(records):
    with pytest.raises(BoardingNotFoundError):
        get_boarding(records["admin"], 9999)


def test_farm_owner_can_propose_rate(records):
    proposal = propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        "6500.00",
    )

    assert proposal.monthly_rate == 6500
    assert proposal.currency == "KES"
    assert proposal.status == "proposed"


def test_unrelated_farmer_cannot_propose_rate(records):
    with pytest.raises(BoardingPermissionDeniedError):
        propose_boarding_rate(
            records["other_owner"],
            records["rate_boarding"].id,
            6500,
        )


def test_animal_owner_cannot_propose_rate(records):
    with pytest.raises(BoardingPermissionDeniedError):
        propose_boarding_rate(
            records["owner"],
            records["rate_boarding"].id,
            6500,
        )


@pytest.mark.parametrize("rate", [0, -100, "invalid", "100.123"])
def test_invalid_proposed_rates_are_rejected(records, rate):
    with pytest.raises(InvalidBoardingError):
        propose_boarding_rate(
            records["farm_owner"],
           records["rate_boarding"].id,
            rate,
        )


def test_new_proposal_supersedes_previous_proposal(records):
    first = propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6000,
    )

    second = propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        7000,
    )

    assert first.status == "superseded"
    assert second.status == "proposed"


def test_animal_owner_can_accept_latest_proposal(records):
    proposal = propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6500,
    )

    boarding = accept_boarding_rate(
        records["owner"],
        records["rate_boarding"].id,
    )

    assert proposal.status == "accepted"
    assert proposal.responded_by_id == records["owner"].id
    assert boarding.agreed_monthly_rate == proposal.monthly_rate
    assert boarding.currency == "KES"


def test_farm_owner_cannot_accept_own_proposal(records):
    propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6500,
    )

    with pytest.raises(BoardingPermissionDeniedError):
        accept_boarding_rate(
            records["farm_owner"],
            records["rate_boarding"].id,
        )


def test_accepted_rate_cannot_be_revised(records):
    propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6500,
    )

    accept_boarding_rate(
        records["owner"],
        records["rate_boarding"].id,
    )

    with pytest.raises(BoardingStateError):
        propose_boarding_rate(
            records["farm_owner"],
            records["rate_boarding"].id,
            7000,
        )


def test_animal_owner_can_decline_proposal(records):
    proposal = propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6500,
    )

    boarding = decline_boarding_rate(
        records["owner"],
        records["rate_boarding"].id,
        "The proposed rate is not acceptable.",
    )

    assert proposal.status == "declined"
    assert proposal.responded_by_id == records["owner"].id
    assert boarding.status == "cancelled"
    assert boarding.cancelled_by_id == records["owner"].id
    assert boarding.cancellation_reason == "The proposed rate is not acceptable."


def test_cancelled_request_cannot_receive_another_proposal(records):
    propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6500,
    )

    decline_boarding_rate(
        records["owner"],
        records["rate_boarding"].id,
    )

    with pytest.raises(BoardingStateError):
        propose_boarding_rate(
            records["farm_owner"],
           records["rate_boarding"].id,
            7000,
        )


def test_superseded_proposal_cannot_be_accepted(records):
    first = propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6000,
    )

    propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        7000,
    )

    assert first.status == "superseded"

    boarding = accept_boarding_rate(
        records["owner"],
        records["rate_boarding"].id,
    )

    assert boarding.agreed_monthly_rate == 7000


def _prepare_accepted_rate(records):
    """Create and accept a rate proposal for the pending boarding."""
    propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6500,
    )

    accept_boarding_rate(
        records["owner"],
        records["rate_boarding"].id,
    )


def test_farm_owner_can_approve_after_rate_acceptance(records):
    _prepare_accepted_rate(records)

    boarding = approve_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "approved"
    assert boarding.approved_by_id == records["farm_owner"].id
    assert boarding.approved_at is not None
    assert records["farm"].available_capacity == 14


def test_admin_can_approve_after_rate_acceptance(records):
    _prepare_accepted_rate(records)

    boarding = approve_boarding(
        records["admin"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "approved"
    assert boarding.approved_by_id == records["admin"].id
    assert records["farm"].available_capacity == 14


def test_animal_owner_cannot_approve_boarding(records):
    _prepare_accepted_rate(records)

    with pytest.raises(BoardingPermissionDeniedError):
        approve_boarding(
            records["owner"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "pending"
    assert records["farm"].available_capacity == 15


def test_boarding_cannot_be_approved_without_rate_acceptance(records):
    propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        6500,
    )

    with pytest.raises(BoardingStateError):
        approve_boarding(
            records["farm_owner"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "pending"
    assert records["farm"].available_capacity == 15


def test_farm_owner_can_reject_pending_boarding(records):
    boarding = reject_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
        "Farm capacity unavailable.",
    )

    assert boarding.status == "rejected"
    assert boarding.rejected_by_id == records["farm_owner"].id
    assert boarding.rejected_at is not None
    assert boarding.rejection_reason == "Farm capacity unavailable."
    assert records["farm"].available_capacity == 15


def test_animal_owner_cannot_reject_boarding(records):
    with pytest.raises(BoardingPermissionDeniedError):
        reject_boarding(
            records["owner"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "pending"
    assert records["farm"].available_capacity == 15


def test_rejected_boarding_cannot_be_approved(records):
    reject_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
    )

    with pytest.raises(BoardingStateError):
        approve_boarding(
            records["farm_owner"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "rejected"
    assert records["farm"].available_capacity == 15

def test_approval_fails_when_farm_capacity_is_exhausted(records):
    _prepare_accepted_rate(records)

    records["farm"].available_capacity = 0
    db.session.commit()

    with pytest.raises(InvalidBoardingError):
        approve_boarding(
            records["farm_owner"],
            records["rate_boarding"].id,
        )

    db.session.refresh(records["rate_boarding"])
    db.session.refresh(records["farm"])

    assert records["rate_boarding"].status == "pending"
    assert records["farm"].available_capacity == 0


def test_failed_approval_does_not_change_capacity(records):
    _prepare_accepted_rate(records)

    records["farm"].available_capacity = 0
    db.session.commit()

    with pytest.raises(InvalidBoardingError):
        approve_boarding(
            records["admin"],
            records["rate_boarding"].id,
        )

    db.session.refresh(records["farm"])

    assert records["farm"].available_capacity == 0


def test_assigned_manager_cannot_approve_boarding(records):
    _prepare_accepted_rate(records)

    with pytest.raises(BoardingPermissionDeniedError):
        approve_boarding(
            records["manager"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "pending"
    assert records["farm"].available_capacity == 15


def test_unassigned_manager_cannot_approve_boarding(records):
    _prepare_accepted_rate(records)

    with pytest.raises(BoardingPermissionDeniedError):
        approve_boarding(
            records["unrelated_manager"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "pending"
    assert records["farm"].available_capacity == 15


def test_assigned_manager_cannot_reject_boarding(records):
    with pytest.raises(BoardingPermissionDeniedError):
        reject_boarding(
            records["manager"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "pending"
    assert records["farm"].available_capacity == 15


def _prepare_approved_boarding(records):
    """Prepare a boarding record that has an accepted rate and approval."""
    _prepare_accepted_rate(records)

    return approve_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
    )


def test_farm_owner_can_activate_approved_boarding(records):
    _prepare_approved_boarding(records)

    boarding = activate_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "active"
    assert boarding.activated_by_id == records["farm_owner"].id
    assert boarding.activated_at is not None
    assert records["farm"].available_capacity == 14


def test_admin_can_activate_approved_boarding(records):
    _prepare_approved_boarding(records)

    boarding = activate_boarding(
        records["admin"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "active"
    assert boarding.activated_by_id == records["admin"].id
    assert records["farm"].available_capacity == 14


def test_assigned_manager_can_activate_approved_boarding(records):
    _prepare_approved_boarding(records)

    boarding = activate_boarding(
        records["manager"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "active"
    assert boarding.activated_by_id == records["manager"].id
    assert records["farm"].available_capacity == 14


def test_unassigned_manager_cannot_activate_boarding(records):
    _prepare_approved_boarding(records)

    with pytest.raises(BoardingPermissionDeniedError):
        activate_boarding(
            records["unrelated_manager"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "approved"
    assert records["farm"].available_capacity == 14


def test_activation_does_not_change_farm_capacity(records):
    _prepare_approved_boarding(records)

    initial_capacity = records["farm"].available_capacity

    activate_boarding(
        records["manager"],
        records["rate_boarding"].id,
    )

    db.session.refresh(records["farm"])

    assert records["farm"].available_capacity == initial_capacity
    assert records["farm"].available_capacity == 14
def _prepare_active_boarding(records):
    _prepare_approved_boarding(records)
    return activate_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
    )


def test_farm_owner_can_complete_active_boarding(records):
    _prepare_active_boarding(records)

    boarding = complete_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "completed"
    assert boarding.completed_by_id == records["farm_owner"].id
    assert boarding.completed_at is not None
    assert records["farm"].available_capacity == 15


def test_admin_can_complete_active_boarding(records):
    _prepare_active_boarding(records)

    boarding = complete_boarding(
        records["admin"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "completed"
    assert boarding.completed_by_id == records["admin"].id
    assert records["farm"].available_capacity == 15


def test_assigned_manager_can_complete_active_boarding(records):
    _prepare_active_boarding(records)

    boarding = complete_boarding(
        records["manager"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "completed"
    assert boarding.completed_by_id == records["manager"].id
    assert records["farm"].available_capacity == 15


def test_unassigned_manager_cannot_complete_boarding(records):
    _prepare_active_boarding(records)

    with pytest.raises(BoardingPermissionDeniedError):
        complete_boarding(
            records["unrelated_manager"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "active"
    assert records["farm"].available_capacity == 14


def test_animal_owner_cannot_complete_boarding(records):
    _prepare_active_boarding(records)

    with pytest.raises(BoardingPermissionDeniedError):
        complete_boarding(
            records["owner"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "active"
    assert records["farm"].available_capacity == 14


def test_completed_boarding_cannot_release_capacity_twice(records):
    _prepare_active_boarding(records)

    complete_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
    )

    with pytest.raises(BoardingStateError):
        complete_boarding(
            records["farm_owner"],
            records["rate_boarding"].id,
        )

    db.session.refresh(records["farm"])
    assert records["rate_boarding"].status == "completed"
    assert records["farm"].available_capacity == 15


def test_animal_owner_can_cancel_approved_boarding(records):
    _prepare_approved_boarding(records)

    boarding = cancel_boarding(
        records["owner"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "cancelled"
    assert records["farm"].available_capacity == 15


def test_animal_owner_cannot_cancel_active_boarding(records):
    _prepare_active_boarding(records)

    with pytest.raises(BoardingPermissionDeniedError):
        cancel_boarding(
            records["owner"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "active"
    assert records["farm"].available_capacity == 14


def test_farm_owner_can_cancel_active_boarding(records):
    _prepare_active_boarding(records)

    boarding = cancel_boarding(
        records["farm_owner"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "cancelled"
    assert boarding.cancelled_by_id == records["farm_owner"].id
    assert records["farm"].available_capacity == 15


def test_admin_can_cancel_active_boarding(records):
    _prepare_active_boarding(records)

    boarding = cancel_boarding(
        records["admin"],
        records["rate_boarding"].id,
    )

    assert boarding.status == "cancelled"
    assert boarding.cancelled_by_id == records["admin"].id
    assert records["farm"].available_capacity == 15


def test_assigned_manager_cannot_cancel_boarding(records):
    _prepare_active_boarding(records)

    with pytest.raises(BoardingPermissionDeniedError):
        cancel_boarding(
            records["manager"],
            records["rate_boarding"].id,
        )

    assert records["rate_boarding"].status == "active"
    assert records["farm"].available_capacity == 14


def test_cancelling_pending_boarding_does_not_release_capacity(records):
    cancel_boarding(
        records["owner"],
        records["rate_boarding"].id,
    )

    assert records["farm"].available_capacity == 15


def test_cancelled_boarding_cannot_release_capacity_twice(records):
    _prepare_approved_boarding(records)

    cancel_boarding(
        records["owner"],
        records["rate_boarding"].id,
    )

    with pytest.raises(BoardingStateError):
        cancel_boarding(
            records["owner"],
            records["rate_boarding"].id,
        )

    db.session.refresh(records["farm"])
    assert records["rate_boarding"].status == "cancelled"
    assert records["farm"].available_capacity == 15

def test_animal_owner_can_cancel_pending_boarding(records):
    boarding = cancel_boarding(
        records["owner"],
        records["rate_boarding"].id,
        "Changed plans.",
    )

    assert boarding.status == "cancelled"
    assert boarding.cancelled_by_id == records["owner"].id
    assert boarding.cancelled_at is not None
    assert boarding.cancellation_reason == "Changed plans."
    assert records["farm"].available_capacity == 15

def test_boarding_request_accepts_optional_end_date(records):
    boarding = create_boarding_request(
        actor=records["owner"],
        animal_id=records["animal"].id,
        farm_id=records["farm"].id,
        start_date=date(2026, 12, 21),
        end_date=None,
    )

    assert boarding.status == "pending"
    assert boarding.end_date is None


def test_boarding_request_rejects_datetime_as_start_date(records):
    with pytest.raises(InvalidBoardingError):
        create_boarding_request(
            actor=records["owner"],
            animal_id=records["animal"].id,
            farm_id=records["farm"].id,
            start_date=datetime(2026, 12, 21, 10, 30),
        )


def test_boarding_request_rejects_datetime_as_end_date(records):
    with pytest.raises(InvalidBoardingError):
        create_boarding_request(
            actor=records["owner"],
            animal_id=records["animal"].id,
            farm_id=records["farm"].id,
            start_date=date(2026, 12, 21),
            end_date=datetime(2026, 12, 25, 10, 30),
        )


@pytest.mark.parametrize(
    "rate",
    [
        True,
        False,
        Decimal("10000000000.00"),
        Decimal("100.123"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_invalid_rate_values_are_rejected(records, rate):
    with pytest.raises(InvalidBoardingError):
        propose_boarding_rate(
            records["farm_owner"],
            records["rate_boarding"].id,
            rate,
        )


def test_proposed_rate_is_stored_as_decimal(records):
    proposal = propose_boarding_rate(
        records["farm_owner"],
        records["rate_boarding"].id,
        "6500.00",
    )

    assert proposal.monthly_rate == Decimal("6500.00")
    assert proposal.monthly_rate is not None
