
from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app import create_app, db
from app.models import User, Farm, FarmManagerAssignment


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
def assignment_records(app):
    """Create the users and farm needed for assignment tests."""

    admin = User(
        first_name="Admin",
        last_name="User",
        email="admin@test.com",
        phone_number="0700000001",
        role="admin",
    )
    admin.set_password("test-password")

    manager = User(
        first_name="Farm",
        last_name="Manager",
        email="manager@test.com",
        phone_number="0700000002",
        role="farm_manager",
    )
    manager.set_password("test-password")

    db.session.add_all([admin, manager])
    db.session.flush()

    farm = Farm(
        owner_id=admin.id,
        name="Green Valley Farm",
        county="Meru",
        town="Maua",
        capacity=100,
        available_capacity=80,
    )

    db.session.add(farm)
    db.session.commit()

    return {
        "admin": admin,
        "manager": manager,
        "farm": farm,
    }


def test_create_farm_manager_assignment(app, assignment_records):
    records = assignment_records

    assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["admin"].id,
    )

    db.session.add(assignment)
    db.session.commit()

    assert assignment.id is not None
    assert assignment.status == "active"
    assert assignment.revoked_at is None
    assert assignment.manager.id == records["manager"].id
    assert assignment.farm.id == records["farm"].id
    assert assignment.assigned_by.id == records["admin"].id


def test_revoke_assignment(app, assignment_records):
    records = assignment_records

    assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["admin"].id,
    )

    db.session.add(assignment)
    db.session.commit()

    revoked_time = datetime.now(timezone.utc)
    assignment.status = "revoked"
    assignment.revoked_at = revoked_time

    db.session.commit()

    assert assignment.status == "revoked"
    assert assignment.revoked_at is not None


def test_reassign_manager_after_revocation(app, assignment_records):
    records = assignment_records

    old_assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["admin"].id,
    )

    db.session.add(old_assignment)
    db.session.commit()

    old_assignment.status = "revoked"
    old_assignment.revoked_at = datetime.now(timezone.utc)
    db.session.commit()

    new_assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["admin"].id,
    )

    db.session.add(new_assignment)
    db.session.commit()

    assert old_assignment.status == "revoked"
    assert new_assignment.status == "active"
    assert old_assignment.id != new_assignment.id


def test_prevent_duplicate_active_assignments(app, assignment_records):
    records = assignment_records

    first_assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["admin"].id,
    )

    db.session.add(first_assignment)
    db.session.commit()

    duplicate_assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["admin"].id,
    )

    db.session.add(duplicate_assignment)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def test_reject_invalid_assignment_status(app, assignment_records):
    records = assignment_records

    assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["admin"].id,
        status="pending",
    )

    db.session.add(assignment)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()


def test_reject_revoked_assignment_without_revoked_at(
    app, assignment_records
):
    records = assignment_records

    assignment = FarmManagerAssignment(
        user_id=records["manager"].id,
        farm_id=records["farm"].id,
        assigned_by_id=records["admin"].id,
        status="revoked",
        revoked_at=None,
    )

    db.session.add(assignment)

    with pytest.raises(IntegrityError):
        db.session.commit()

    db.session.rollback()
