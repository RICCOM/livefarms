
import pytest
from decimal import Decimal
from app.services.farm_pricing_service import set_farm_rate
from app import create_app, db
from app.models import User, Farm
from app.models import FarmRateHistory
from sqlalchemy.exc import SQLAlchemyError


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
    owner = User(
        first_name="Farm",
        last_name="Owner",
        email="pricing-owner@test.com",
        phone_number="0711000001",
        role="farmer",
    )

    admin = User(
        first_name="System",
        last_name="Admin",
        email="pricing-admin@test.com",
        phone_number="0711000002",
        role="admin",
    )

    other_farmer = User(
        first_name="Other",
        last_name="Farmer",
        email="pricing-farmer@test.com",
        phone_number="0711000003",
        role="farmer",
    )

    manager = User(
        first_name="Farm",
        last_name="Manager",
        email="pricing-manager@test.com",
        phone_number="0711000004",
        role="farm_manager",
    )
    for user in [owner, admin, other_farmer, manager]:
        user.set_password("test-password")

    db.session.add_all([owner, admin, other_farmer, manager])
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
        "owner": owner,
        "admin": admin,
        "other_farmer": other_farmer,
        "manager": manager,
        "farm": farm,
    }


def test_new_farm_has_no_configured_monthly_rate(app, records):
    farm = records["farm"]

    assert farm.monthly_rate is None


def test_new_farm_defaults_to_kes_currency(app, records):
    farm = records["farm"]

    assert farm.currency == "KES"

def test_farm_owner_can_set_initial_monthly_rate(records):
    farm = records["farm"]
    owner = records["owner"]

    set_farm_rate(owner, farm.id, Decimal("5000.00"))

    assert farm.monthly_rate == Decimal("5000.00")


def test_initial_rate_history_has_no_previous_rate(records):
    farm = records["farm"]
    owner = records["owner"]

    set_farm_rate(owner, farm.id, Decimal("5000.00"))

    assert len(farm.rate_history) == 1
    assert farm.rate_history[0].previous_rate is None
    assert farm.rate_history[0].new_rate == Decimal("5000.00")
    assert farm.rate_history[0].changed_by_id == owner.id


@pytest.mark.parametrize(
    "actor_key",
    ["other_farmer", "admin", "manager"],
)
def test_non_owner_cannot_set_farm_rate(records, actor_key):
    farm = records["farm"]
    actor = records[actor_key]

    with pytest.raises(PermissionError):
        set_farm_rate(actor, farm.id, Decimal("5000.00"))

    assert farm.monthly_rate is None
    assert farm.rate_history == []


def test_farm_owner_can_update_existing_monthly_rate(records):
    farm = records["farm"]
    owner = records["owner"]

    set_farm_rate(owner, farm.id, Decimal("5000.00"))
    set_farm_rate(owner, farm.id, Decimal("6500.00"))

    assert farm.monthly_rate == Decimal("6500.00")
    assert len(farm.rate_history) == 2


def test_rate_update_records_previous_rate(records):
    farm = records["farm"]
    owner = records["owner"]

    set_farm_rate(owner, farm.id, Decimal("5000.00"))
    set_farm_rate(owner, farm.id, Decimal("6500.00"))

    latest = farm.rate_history[0]

    assert latest.previous_rate == Decimal("5000.00")
    assert latest.new_rate == Decimal("6500.00")
    assert latest.changed_by_id == owner.id


def test_rate_update_preserves_change_reason(records):
    farm = records["farm"]
    owner = records["owner"]

    set_farm_rate(
        owner,
        farm.id,
        Decimal("6500.00"),
        change_reason="Increased feed and maintenance costs"
    )

    assert farm.rate_history[0].change_reason == (
        "Increased feed and maintenance costs"
    )


@pytest.mark.parametrize(
    "invalid_rate",
    [
        Decimal("0"),
        Decimal("-100"),
        Decimal("NaN"),
        "invalid",
        None,
        Decimal("5000.123"),
    ],
)
def test_invalid_monthly_rates_are_rejected(records, invalid_rate):
    from app.services.farm_pricing_service import (
        FarmPricingValidationError,
    )

    farm = records["farm"]
    owner = records["owner"]

    with pytest.raises(FarmPricingValidationError):
        set_farm_rate(owner, farm.id, invalid_rate)

    assert farm.monthly_rate is None
    assert farm.rate_history == []


def test_setting_rate_for_nonexistent_farm_is_rejected(records):
    owner = records["owner"]

    with pytest.raises(LookupError):
        set_farm_rate(owner, 999999, Decimal("5000.00"))


def test_inactive_farm_owner_cannot_set_rate(records):
    owner = records["owner"]
    farm = records["farm"]

    owner.is_active = False

    with pytest.raises(PermissionError):
        set_farm_rate(owner, farm.id, Decimal("5000.00"))

    assert farm.monthly_rate is None
    assert farm.rate_history == []





def test_failed_database_commit_rolls_back_rate_and_history(
    records,
    monkeypatch,
):
    farm = records["farm"]
    owner = records["owner"]

    # Establish an existing rate and history record.
    set_farm_rate(owner, farm.id, Decimal("5000.00"))

    # Simulate a database failure during the next commit.
    session = db.session()

    def fail_commit():
        raise SQLAlchemyError("Simulated database failure")

    monkeypatch.setattr(session, "commit", fail_commit)

    with pytest.raises(SQLAlchemyError):
        set_farm_rate(owner, farm.id, Decimal("6500.00"))

    # Confirm rollback restored the original database state.
    db.session.expire_all()

    assert farm.monthly_rate == Decimal("5000.00")
    assert len(farm.rate_history) == 1
    assert farm.rate_history[0].new_rate == Decimal("5000.00")
