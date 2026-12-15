
from datetime import date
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
from app.services.animal_service import (
    register_animal,
    get_animals,
    get_animal,
    update_animal,
    AnimalNotFoundError,
    AnimalAccessDeniedError,
    InvalidAnimalError,
    DuplicateTagNumberError,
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
    users = {
        "admin": User(
            first_name="System",
            last_name="Admin",
            email="animal-admin@test.com",
            phone_number="0740000001",
            role="admin",
        ),
        "owner": User(
            first_name="Animal",
            last_name="Owner",
            email="animal-owner@test.com",
            phone_number="0740000002",
            role="farmer",
        ),
        "other_farmer": User(
            first_name="Other",
            last_name="Farmer",
            email="animal-other@test.com",
            phone_number="0740000003",
            role="farmer",
        ),
        "manager": User(
            first_name="Farm",
            last_name="Manager",
            email="animal-manager@test.com",
            phone_number="0740000004",
            role="farm_manager",
        ),
    }

    for user in users.values():
        user.set_password("test-password")

    db.session.add_all(users.values())
    db.session.flush()

    farm = Farm(
        owner_id=users["owner"].id,
        name="Animal Test Farm",
        county="Meru",
        capacity=100,
        available_capacity=80,
    )

    another_farm = Farm(
        owner_id=users["owner"].id,
        name="Another Test Farm",
        county="Meru",
        capacity=50,
        available_capacity=40,
    )

    db.session.add_all([farm, another_farm])
    db.session.flush()

    animal = Animal(
        owner_id=users["owner"].id,
        tag_number="ANIMAL-001",
        species="Cattle",
        gender="Female",
    )

    other_animal = Animal(
        owner_id=users["other_farmer"].id,
        tag_number="ANIMAL-002",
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


def create_assignment(records, manager=None, farm=None):
    assignment = FarmManagerAssignment(
        user_id=(manager or records["manager"]).id,
        farm_id=(farm or records["farm"]).id,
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


# Registration tests

def test_farmer_can_register_animal_without_a_farm(records):
    animal = register_animal(
        records["owner"],
        {
            "tag_number": "NEW-001",
            "species": "Cattle",
            "gender": "Female",
        },
    )

    assert animal.id is not None
    assert animal.owner_id == records["owner"].id
    assert animal.status == "registered"
    assert animal.health_status == "unknown"


def test_registration_accepts_health_status(records):
    animal = register_animal(
        records["owner"],
        {
            "tag_number": "NEW-002",
            "species": "Goat",
            "gender": "Male",
            "health_status": "Under veterinary observation",
        },
    )

    assert animal.health_status == "Under veterinary observation"


def test_registration_rejects_duplicate_tag_number(records):
    with pytest.raises(DuplicateTagNumberError):
        register_animal(
            records["owner"],
            {
                "tag_number": "ANIMAL-001",
                "species": "Cattle",
                "gender": "Female",
            },
        )


def test_registration_requires_tag_number(records):
    with pytest.raises(InvalidAnimalError):
        register_animal(
            records["owner"],
            {
                "species": "Cattle",
                "gender": "Female",
            },
        )


def test_registration_requires_species(records):
    with pytest.raises(InvalidAnimalError):
        register_animal(
            records["owner"],
            {
                "tag_number": "NEW-003",
                "gender": "Female",
            },
        )


def test_registration_rejects_empty_gender(records):
    with pytest.raises(InvalidAnimalError):
        register_animal(
            records["owner"],
            {
                "tag_number": "NEW-004",
                "species": "Cattle",
                "gender": " ",
            },
        )


def test_registration_rejects_excessive_health_status_length(records):
    with pytest.raises(InvalidAnimalError):
        register_animal(
            records["owner"],
            {
                "tag_number": "NEW-005",
                "species": "Cattle",
                "gender": "Female",
                "health_status": "H" * 51,
            },
        )


def test_registration_rejects_owner_id_from_payload(records):
    with pytest.raises(InvalidAnimalError):
        register_animal(
            records["owner"],
            {
                "tag_number": "NEW-006",
                "species": "Cattle",
                "gender": "Female",
                "owner_id": records["other_farmer"].id,
            },
        )


def test_registration_rejects_status_from_payload(records):
    with pytest.raises(InvalidAnimalError):
        register_animal(
            records["owner"],
            {
                "tag_number": "NEW-007",
                "species": "Cattle",
                "gender": "Female",
                "status": "active",
            },
        )


def test_manager_cannot_register_animals(records):
    with pytest.raises(AnimalAccessDeniedError):
        register_animal(
            records["manager"],
            {
                "tag_number": "NEW-008",
                "species": "Cattle",
                "gender": "Female",
            },
        )


def test_admin_cannot_register_animals(records):
    with pytest.raises(AnimalAccessDeniedError):
        register_animal(
            records["admin"],
            {
                "tag_number": "NEW-009",
                "species": "Cattle",
                "gender": "Female",
            },
        )


# Listing and retrieval tests

def test_farmer_can_list_own_animals(records):
    animals = get_animals(records["owner"])

    assert len(animals) == 1
    assert animals[0].id == records["animal"].id


def test_farmer_cannot_list_other_farmers_animals(records):
    animals = get_animals(records["other_farmer"])

    assert all(
        animal.owner_id == records["other_farmer"].id
        for animal in animals
    )

    assert records["animal"] not in animals


def test_farmer_can_retrieve_own_animal(records):
    animal = get_animal(
        records["owner"],
        records["animal"].id,
    )

    assert animal.id == records["animal"].id


def test_farmer_cannot_retrieve_another_farmers_animal(records):
    with pytest.raises(AnimalAccessDeniedError):
        get_animal(
            records["owner"],
            records["other_animal"].id,
        )


def test_admin_can_list_all_animals(records):
    animals = get_animals(records["admin"])

    assert len(animals) == 2


def test_admin_can_retrieve_any_animal(records):
    animal = get_animal(
        records["admin"],
        records["other_animal"].id,
    )

    assert animal.id == records["other_animal"].id


def test_manager_can_view_animal_at_assigned_farm(records):
    create_assignment(records)
    create_boarding(records)

    animals = get_animals(records["manager"])

    assert len(animals) == 1
    assert animals[0].id == records["animal"].id


def test_manager_cannot_view_animal_without_active_boarding(records):
    create_assignment(records)

    animals = get_animals(records["manager"])

    assert animals == []


def test_manager_cannot_view_animal_at_unassigned_farm(records):
    create_assignment(records, farm=records["farm"])
    create_boarding(records, farm=records["another_farm"])

    animals = get_animals(records["manager"])

    assert animals == []


def test_manager_cannot_view_animal_after_assignment_revocation(records):
    assignment = create_assignment(records)
    create_boarding(records)

    assignment.status = "revoked"
    from datetime import datetime, timezone
    assignment.revoked_at = datetime.now(timezone.utc)
    db.session.commit()

    assert get_animals(records["manager"]) == []


def test_manager_cannot_view_animal_after_boarding_completion(records):
    create_assignment(records)
    create_boarding(records, status="completed")

    assert get_animals(records["manager"]) == []


def test_manager_listing_does_not_duplicate_animals(records):
    create_assignment(records)
    create_boarding(records)
    create_boarding(records)

    animals = get_animals(records["manager"])

    assert len(animals) == 1


def test_manager_cannot_retrieve_unassigned_animal(records):
    with pytest.raises(AnimalAccessDeniedError):
        get_animal(
            records["manager"],
            records["animal"].id,
        )


# Update tests

def test_farmer_can_update_own_animal(records):
    animal = update_animal(
        records["owner"],
        records["animal"].id,
        {
            "name": "Daisy",
            "health_status": "Healthy",
        },
    )

    assert animal.name == "Daisy"
    assert animal.health_status == "Healthy"


def test_farmer_cannot_update_another_farmers_animal(records):
    with pytest.raises(AnimalAccessDeniedError):
        update_animal(
            records["owner"],
            records["other_animal"].id,
            {"name": "Unauthorized"},
        )


def test_admin_can_update_another_farmers_animal(records):
    animal = update_animal(
        records["admin"],
        records["other_animal"].id,
        {"name": "Admin Updated"},
    )

    assert animal.name == "Admin Updated"
    assert animal.owner_id == records["other_farmer"].id


def test_manager_cannot_update_animal(records):
    with pytest.raises(AnimalAccessDeniedError):
        update_animal(
            records["manager"],
            records["animal"].id,
            {"name": "Unauthorized"},
        )


def test_update_rejects_owner_id(records):
    with pytest.raises(InvalidAnimalError):
        update_animal(
            records["admin"],
            records["animal"].id,
            {"owner_id": records["other_farmer"].id},
        )


def test_update_rejects_status(records):
    with pytest.raises(InvalidAnimalError):
        update_animal(
            records["admin"],
            records["animal"].id,
            {"status": "active"},
        )


def test_update_rejects_duplicate_tag_number(records):
    with pytest.raises(DuplicateTagNumberError):
        update_animal(
            records["owner"],
            records["animal"].id,
            {"tag_number": "ANIMAL-002"},
        )


def test_update_rejects_empty_payload(records):
    with pytest.raises(InvalidAnimalError):
        update_animal(
            records["owner"],
            records["animal"].id,
            {},
        )


def test_update_can_clear_optional_fields(records):
    animal = update_animal(
        records["owner"],
        records["animal"].id,
        {"name": None, "breed": None},
    )

    assert animal.name is None
    assert animal.breed is None


def test_update_rejects_non_positive_weight(records):
    with pytest.raises(InvalidAnimalError):
        update_animal(
            records["owner"],
            records["animal"].id,
            {"weight_kg": 0},
        )


def test_update_rejects_weight_with_more_than_two_decimals(records):
    with pytest.raises(InvalidAnimalError):
        update_animal(
            records["owner"],
            records["animal"].id,
            {"weight_kg": "12.345"},
        )


def test_retrieving_nonexistent_animal_returns_not_found(records):
    with pytest.raises(AnimalNotFoundError):
        get_animal(records["owner"], 99999)


def test_updating_nonexistent_animal_returns_not_found(records):
    with pytest.raises(AnimalNotFoundError):
        update_animal(
            records["admin"],
            99999,
            {"name": "Unknown"},
        )
