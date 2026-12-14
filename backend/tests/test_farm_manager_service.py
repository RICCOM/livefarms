
import pytest

from app import create_app, db
from app.models import User, Farm, FarmManagerAssignment

from app.services.farm_manager_service import (
    assign_farm_manager,
    revoke_farm_manager_assignment,
    ResourceNotFoundError,
    PermissionDeniedError,
    InvalidManagerError,
    DuplicateAssignmentError,
    AssignmentNotActiveError,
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
    """Create users and a farm for service tests."""

    admin = User(
        first_name="System",
        last_name="Admin",
        email="admin2@test.com",
        phone_number="0710000001",
        role="admin",
    )

    owner = User(
        first_name="Farm",
        last_name="Owner",
        email="owner@test.com",
        phone_number="0710000002",
        role="farmer",
    )

    other_farmer = User(
        first_name="Other",
        last_name="Farmer",
        email="other@test.com",
        phone_number="0710000003",
        role="farmer",
    )

    manager = User(
        first_name="Farm",
        last_name="Manager",
        email="manager2@test.com",
        phone_number="0710000004",
        role="farm_manager",
    )

    for user in [admin, owner, other_farmer, manager]:
        user.set_password("test-password")

    db.session.add_all([
        admin,
        owner,
        other_farmer,
        manager,
    ])
    db.session.flush()

    farm = Farm(
        owner_id=owner.id,
        name="Sunrise Farm",
        county="Meru",
        capacity=100,
        available_capacity=80,
    )

    db.session.add(farm)
    db.session.commit()

    return {
        "admin": admin,
        "owner": owner,
        "other_farmer": other_farmer,
        "manager": manager,
        "farm": farm,
    }


def test_admin_can_assign_manager(app, records):
    assignment = assign_farm_manager(
        actor=records["admin"],
        farm_id=records["farm"].id,
        manager_id=records["manager"].id,
    )

    assert assignment.id is not None
    assert assignment.status == "active"
    assert assignment.assigned_by_id == records["admin"].id


def test_farm_owner_can_assign_manager(app, records):
    assignment = assign_farm_manager(
        actor=records["owner"],
        farm_id=records["farm"].id,
        manager_id=records["manager"].id,
    )

    assert assignment.status == "active"
    assert assignment.farm_id == records["farm"].id


def test_unrelated_farmer_cannot_assign_manager(app, records):
    with pytest.raises(PermissionDeniedError):
        assign_farm_manager(
            actor=records["other_farmer"],
            farm_id=records["farm"].id,
            manager_id=records["manager"].id,
        )


def test_farmer_cannot_be_assigned_as_manager(app, records):
    with pytest.raises(InvalidManagerError):
        assign_farm_manager(
            actor=records["admin"],
            farm_id=records["farm"].id,
            manager_id=records["other_farmer"].id,
        )


def test_duplicate_assignment_is_rejected(app, records):
    assign_farm_manager(
        actor=records["admin"],
        farm_id=records["farm"].id,
        manager_id=records["manager"].id,
    )

    with pytest.raises(DuplicateAssignmentError):
        assign_farm_manager(
            actor=records["admin"],
            farm_id=records["farm"].id,
            manager_id=records["manager"].id,
        )


def test_farm_owner_can_revoke_assignment(app, records):
    assignment = assign_farm_manager(
        actor=records["admin"],
        farm_id=records["farm"].id,
        manager_id=records["manager"].id,
    )

    revoked = revoke_farm_manager_assignment(
        actor=records["owner"],
        assignment_id=assignment.id,
    )

    assert revoked.status == "revoked"
    assert revoked.revoked_at is not None

    # Confirm the record remains in the database.
    saved = db.session.get(FarmManagerAssignment, assignment.id)
    assert saved is not None
    assert saved.status == "revoked"


def test_unrelated_farmer_cannot_revoke_assignment(app, records):
    assignment = assign_farm_manager(
        actor=records["admin"],
        farm_id=records["farm"].id,
        manager_id=records["manager"].id,
    )

    with pytest.raises(PermissionDeniedError):
        revoke_farm_manager_assignment(
            actor=records["other_farmer"],
            assignment_id=assignment.id,
        )


def test_already_revoked_assignment_cannot_be_revoked_again(
    app, records
):
    assignment = assign_farm_manager(
        actor=records["admin"],
        farm_id=records["farm"].id,
        manager_id=records["manager"].id,
    )

    revoke_farm_manager_assignment(
        actor=records["admin"],
        assignment_id=assignment.id,
    )

    with pytest.raises(AssignmentNotActiveError):
        revoke_farm_manager_assignment(
            actor=records["admin"],
            assignment_id=assignment.id,
        )


def test_assignment_to_nonexistent_farm_is_rejected(app, records):
    with pytest.raises(ResourceNotFoundError):
        assign_farm_manager(
            actor=records["admin"],
            farm_id=99999,
            manager_id=records["manager"].id,
        )
