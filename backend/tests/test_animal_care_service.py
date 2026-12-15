
from datetime import date, datetime, timezone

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

from app.services.animal_care_service import (
    create_animal_care_record,
    get_animal_care_records,
    update_animal_care_record,
    ResourceNotFoundError,
    PermissionDeniedError,
    InvalidCareRecordError,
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
    """Create users, farms, animals, boardings and assignments."""

    admin = User(
        first_name="System",
        last_name="Admin",
        email="care-admin@test.com",
        phone_number="0720000001",
        role="admin",
    )

    owner = User(
        first_name="Animal",
        last_name="Owner",
        email="care-owner@test.com",
        phone_number="0720000002",
        role="farmer",
    )

    other_owner = User(
        first_name="Other",
        last_name="Owner",
        email="care-other@test.com",
        phone_number="0720000003",
        role="farmer",
    )

    manager = User(
        first_name="Farm",
        last_name="Manager",
        email="care-manager@test.com",
        phone_number="0720000004",
        role="farm_manager",
    )

    other_manager = User(
        first_name="Other",
        last_name="Manager",
        email="care-manager2@test.com",
        phone_number="0720000005",
        role="farm_manager",
    )

    users = [
        admin,
        owner,
        other_owner,
        manager,
        other_manager,
    ]

    for user in users:
        user.set_password("test-password")

    db.session.add_all(users)
    db.session.flush()

    farm_a = Farm(
        owner_id=owner.id,
        name="Sunrise Farm",
        county="Meru",
        capacity=100,
        available_capacity=80,
    )

    farm_b = Farm(
        owner_id=other_owner.id,
        name="Green Valley Farm",
        county="Tharaka Nithi",
        capacity=50,
        available_capacity=40,
    )

    db.session.add_all([farm_a, farm_b])
    db.session.flush()

    animal = Animal(
        owner_id=owner.id,
        tag_number="CARE-ANIMAL-001",
        name="Daisy",
        species="cattle",
        gender="female",
    )

    other_animal = Animal(
        owner_id=other_owner.id,
        tag_number="CARE-ANIMAL-002",
        name="Bella",
        species="cattle",
        gender="female",
    )

    db.session.add_all([animal, other_animal])
    db.session.flush()

    previous_boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm_a.id,
        requested_by_id=owner.id,
        start_date=date(2025, 1, 1),
        end_date=date(2025, 6, 30),
        agreed_monthly_rate=5000,
        status="completed",
    )

    active_boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm_a.id,
        requested_by_id=owner.id,
        start_date=date(2026, 1, 1),
        agreed_monthly_rate=6000,
        status="active",
    )

    other_farm_boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm_b.id,
        requested_by_id=owner.id,
        start_date=date(2025, 7, 1),
        end_date=date(2025, 12, 31),
        agreed_monthly_rate=5500,
        status="completed",
    )

    other_animal_boarding = Boarding(
        animal_id=other_animal.id,
        farm_id=farm_b.id,
        requested_by_id=other_owner.id,
        start_date=date(2026, 1, 1),
        agreed_monthly_rate=5000,
        status="active",
    )

    db.session.add_all([
        previous_boarding,
        active_boarding,
        other_farm_boarding,
        other_animal_boarding,
    ])
    db.session.flush()

    assignment_a = FarmManagerAssignment(
        user_id=manager.id,
        farm_id=farm_a.id,
        assigned_by_id=owner.id,
        status="active",
    )

    assignment_b = FarmManagerAssignment(
        user_id=other_manager.id,
        farm_id=farm_b.id,
        assigned_by_id=other_owner.id,
        status="active",
    )

    db.session.add_all([assignment_a, assignment_b])
    db.session.commit()

    return {
        "admin": admin,
        "owner": owner,
        "other_owner": other_owner,
        "manager": manager,
        "other_manager": other_manager,
        "farm_a": farm_a,
        "farm_b": farm_b,
        "animal": animal,
        "other_animal": other_animal,
        "previous_boarding": previous_boarding,
        "active_boarding": active_boarding,
        "other_farm_boarding": other_farm_boarding,
        "other_animal_boarding": other_animal_boarding,
        "assignment_a": assignment_a,
        "assignment_b": assignment_b,
    }


def add_care_record(
    animal,
    boarding,
    recorded_by,
    record_type="general",
    description="Routine animal care",
):
    """Create a care record directly for access-control tests."""

    record = AnimalCareRecord(
        animal_id=animal.id,
        farm_id=boarding.farm_id,
        boarding_id=boarding.id,
        recorded_by_id=recorded_by.id,
        record_type=record_type,
        description=description,
    )

    db.session.add(record)
    db.session.commit()

    return record


# ---------------------------------------------------------
# Record creation
# ---------------------------------------------------------

def test_assigned_manager_can_create_care_record(app, records):
    record = create_animal_care_record(
        actor=records["manager"],
        animal_id=records["animal"].id,
        boarding_id=records["active_boarding"].id,
        record_type="feeding",
        description="Animal received its scheduled feed.",
    )

    assert record.id is not None
    assert record.animal_id == records["animal"].id
    assert record.farm_id == records["farm_a"].id
    assert record.boarding_id == records["active_boarding"].id
    assert record.recorded_by_id == records["manager"].id


def test_unassigned_manager_cannot_create_care_record(app, records):
    with pytest.raises(PermissionDeniedError):
        create_animal_care_record(
            actor=records["other_manager"],
            animal_id=records["animal"].id,
            boarding_id=records["active_boarding"].id,
            record_type="feeding",
            description="Routine feeding.",
        )


def test_revoked_manager_cannot_create_care_record(app, records):
    assignment = records["assignment_a"]
    assignment.status = "revoked"
    assignment.revoked_at = datetime.now(timezone.utc)
    db.session.commit()

    with pytest.raises(PermissionDeniedError):
        create_animal_care_record(
            actor=records["manager"],
            animal_id=records["animal"].id,
            boarding_id=records["active_boarding"].id,
            record_type="feeding",
            description="Routine feeding.",
        )


def test_manager_cannot_create_record_for_completed_boarding(
    app, records
):
    with pytest.raises(InvalidCareRecordError):
        create_animal_care_record(
            actor=records["manager"],
            animal_id=records["animal"].id,
            boarding_id=records["previous_boarding"].id,
            record_type="health",
            description="Historical health observation.",
        )


def test_manager_cannot_use_another_animals_boarding(app, records):
    with pytest.raises(InvalidCareRecordError):
        create_animal_care_record(
            actor=records["manager"],
            animal_id=records["animal"].id,
            boarding_id=records["other_animal_boarding"].id,
            record_type="health",
            description="Invalid animal association.",
        )


def test_invalid_record_type_is_rejected(app, records):
    with pytest.raises(InvalidCareRecordError):
        create_animal_care_record(
            actor=records["manager"],
            animal_id=records["animal"].id,
            boarding_id=records["active_boarding"].id,
            record_type="",
            description="Routine observation.",
        )


def test_record_type_longer_than_50_characters_is_rejected(
    app, records
):
    with pytest.raises(InvalidCareRecordError):
        create_animal_care_record(
            actor=records["manager"],
            animal_id=records["animal"].id,
            boarding_id=records["active_boarding"].id,
            record_type="x" * 51,
            description="Routine observation.",
        )


def test_empty_description_is_rejected(app, records):
    with pytest.raises(InvalidCareRecordError):
        create_animal_care_record(
            actor=records["manager"],
            animal_id=records["animal"].id,
            boarding_id=records["active_boarding"].id,
            record_type="health",
            description="   ",
        )


def test_inactive_manager_cannot_create_care_record(app, records):
    records["manager"].is_active = False
    db.session.commit()

    with pytest.raises(PermissionDeniedError):
        create_animal_care_record(
            actor=records["manager"],
            animal_id=records["animal"].id,
            boarding_id=records["active_boarding"].id,
            record_type="health",
            description="Routine observation.",
        )


# ---------------------------------------------------------
# Record read permissions
# ---------------------------------------------------------

def test_animal_owner_can_view_all_historical_records(app, records):
    old_record = add_care_record(
        records["animal"],
        records["previous_boarding"],
        records["manager"],
    )

    current_record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    result = get_animal_care_records(
        records["owner"],
        records["animal"].id,
    )

    result_ids = {record.id for record in result}

    assert old_record.id in result_ids
    assert current_record.id in result_ids


def test_owner_cannot_view_another_owners_records(app, records):
    add_care_record(
        records["other_animal"],
        records["other_animal_boarding"],
        records["other_manager"],
    )

    with pytest.raises(PermissionDeniedError):
        get_animal_care_records(
            records["owner"],
            records["other_animal"].id,
        )


def test_admin_can_view_all_animal_care_records(app, records):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    result = get_animal_care_records(
        records["admin"],
        records["animal"].id,
    )

    assert record.id in {item.id for item in result}


def test_manager_can_view_records_for_currently_boarded_animal(
    app, records
):
    old_record = add_care_record(
        records["animal"],
        records["previous_boarding"],
        records["manager"],
    )

    current_record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    result = get_animal_care_records(
        records["manager"],
        records["animal"].id,
    )

    result_ids = {record.id for record in result}

    # Historical records from the same farm remain visible
    # while the animal is currently boarded at that farm.
    assert old_record.id in result_ids
    assert current_record.id in result_ids


def test_manager_cannot_view_records_from_unassigned_farm(
    app, records
):
    farm_b_record = add_care_record(
        records["animal"],
        records["other_farm_boarding"],
        records["other_manager"],
    )

    result = get_animal_care_records(
        records["manager"],
        records["animal"].id,
    )

    assert farm_b_record.id not in {record.id for record in result}


def test_manager_cannot_view_records_when_animal_is_no_longer_at_farm(
    app, records
):
    historical_record = add_care_record(
        records["animal"],
        records["previous_boarding"],
        records["manager"],
    )

    # Remove the animal's current boarding at Farm A.
    records["active_boarding"].status = "completed"
    db.session.commit()

    result = get_animal_care_records(
        records["manager"],
        records["animal"].id,
    )

    assert historical_record.id not in {
        record.id for record in result
    }


def test_revoked_manager_loses_read_access_immediately(app, records):
    assignment = records["assignment_a"]

    add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    assignment.status = "revoked"
    assignment.revoked_at = datetime.now(timezone.utc)
    db.session.commit()

    result = get_animal_care_records(
        records["manager"],
        records["animal"].id,
    )

    assert result == []


def test_admin_cannot_view_nonexistent_animal(app, records):
    with pytest.raises(ResourceNotFoundError):
        get_animal_care_records(
            records["admin"],
            99999,
        )


# ---------------------------------------------------------
# Record update permissions and audit fields
# ---------------------------------------------------------

def test_assigned_manager_can_update_active_care_record(
    app, records
):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    original_author_id = record.recorded_by_id
    original_recorded_at = record.recorded_at

    updated = update_animal_care_record(
        actor=records["manager"],
        record_id=record.id,
        record_type="health",
        description="Updated health observation.",
    )

    assert updated.record_type == "health"
    assert updated.description == "Updated health observation."

    # The original author and creation timestamp remain unchanged.
    assert updated.recorded_by_id == original_author_id
    assert updated.recorded_at == original_recorded_at

    assert updated.animal_id == records["animal"].id
    assert updated.farm_id == records["farm_a"].id
    assert updated.boarding_id == records["active_boarding"].id


def test_manager_cannot_update_completed_boarding_record(
    app, records
):
    record = add_care_record(
        records["animal"],
        records["previous_boarding"],
        records["manager"],
    )

    with pytest.raises(InvalidCareRecordError):
        update_animal_care_record(
            actor=records["manager"],
            record_id=record.id,
            description="Attempted historical update.",
        )


def test_unassigned_manager_cannot_update_record(app, records):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    with pytest.raises(PermissionDeniedError):
        update_animal_care_record(
            actor=records["other_manager"],
            record_id=record.id,
            description="Unauthorized update.",
        )


def test_revoked_manager_cannot_update_record(app, records):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    assignment = records["assignment_a"]
    assignment.status = "revoked"
    assignment.revoked_at = datetime.now(timezone.utc)
    db.session.commit()

    with pytest.raises(PermissionDeniedError):
        update_animal_care_record(
            actor=records["manager"],
            record_id=record.id,
            description="Attempted update after revocation.",
        )


def test_owner_cannot_update_care_record(app, records):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    with pytest.raises(PermissionDeniedError):
        update_animal_care_record(
            actor=records["owner"],
            record_id=record.id,
            description="Owner attempted update.",
        )


def test_admin_cannot_update_care_record(app, records):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    with pytest.raises(PermissionDeniedError):
        update_animal_care_record(
            actor=records["admin"],
            record_id=record.id,
            description="Admin attempted update.",
        )


def test_update_requires_at_least_one_field(app, records):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    with pytest.raises(InvalidCareRecordError):
        update_animal_care_record(
            actor=records["manager"],
            record_id=record.id,
        )


def test_update_rejects_empty_description(app, records):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    with pytest.raises(InvalidCareRecordError):
        update_animal_care_record(
            actor=records["manager"],
            record_id=record.id,
            description="   ",
        )


def test_update_rejects_empty_record_type(app, records):
    record = add_care_record(
        records["animal"],
        records["active_boarding"],
        records["manager"],
    )

    with pytest.raises(InvalidCareRecordError):
        update_animal_care_record(
            actor=records["manager"],
            record_id=record.id,
            record_type="",
        )


def test_update_rejects_nonexistent_record(app, records):
    with pytest.raises(ResourceNotFoundError):
        update_animal_care_record(
            actor=records["manager"],
            record_id=99999,
            description="Attempted update.",
        )