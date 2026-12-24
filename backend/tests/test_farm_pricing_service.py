
import pytest
from decimal import Decimal
from app.services.farm_pricing_service import set_farm_rate
from app import create_app, db
from app.models import User, Farm
from app.models import FarmRateHistory
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import event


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

        if db.engine.dialect.name == "sqlite":

            @event.listens_for(db.engine, "connect")
            def enable_sqlite_foreign_keys(
                dbapi_connection,
                connection_record,
            ):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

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
def test_deleting_farm_preserves_unloaded_rate_history(records):
    farm = records["farm"]
    owner = records["owner"]

    # Create two pricing history entries.
    set_farm_rate(owner, farm.id, Decimal("5000.00"))
    set_farm_rate(
        owner,
        farm.id,
        Decimal("6500.00"),
        change_reason="Increased operating costs",
    )

    farm_id = farm.id
    farm_name = farm.name
    owner_id = owner.id

    # Capture history before deleting the farm.
    history_records = list(
        db.session.query(FarmRateHistory)
        .filter_by(original_farm_id=farm_id)
        .all()
    )

    expected = [
        {
            "id": record.id,
            "previous_rate": record.previous_rate,
            "new_rate": record.new_rate,
            "currency": record.currency,
            "changed_by_id": record.changed_by_id,
            "change_reason": record.change_reason,
            "created_at": record.created_at,
        }
        for record in history_records
    ]

    # Ensure the farm's relationship collection is unloaded.
    db.session.expire(farm, ["rate_history"])

    assert "rate_history" not in farm.__dict__

    db.session.delete(farm)
    db.session.commit()

    # Reload history independently of the deleted farm.
    preserved = (
        db.session.query(FarmRateHistory)
        .filter_by(original_farm_id=farm_id)
        .order_by(FarmRateHistory.created_at.asc())
        .all()
    )

    assert len(preserved) == 2

    for record, original in zip(preserved, expected):
        assert record.id == original["id"]
        assert record.farm_id is None
        assert record.original_farm_id == farm_id
        assert record.farm_name_snapshot == farm_name
        assert record.previous_rate == original["previous_rate"]
        assert record.new_rate == original["new_rate"]
        assert record.currency == original["currency"]
        assert record.changed_by_id == owner_id
        assert record.changed_by_id == original["changed_by_id"]
        assert record.change_reason == original["change_reason"]
        assert record.created_at == original["created_at"]

def test_deleting_farm_preserves_loaded_rate_history(records):
    farm = records["farm"]
    owner = records["owner"]

    set_farm_rate(owner, farm.id, Decimal("5000.00"))
    set_farm_rate(owner, farm.id, Decimal("6500.00"))

    farm_id = farm.id
    farm_name = farm.name

    # Explicitly load the relationship before deleting the farm.
    history_records = list(farm.rate_history)

    assert len(history_records) == 2

    expected_ids = {record.id for record in history_records}

    db.session.delete(farm)
    db.session.commit()

    preserved = (
        db.session.query(FarmRateHistory)
        .filter_by(original_farm_id=farm_id)
        .all()
    )

    assert len(preserved) == 2

    for record in preserved:
        assert record.id in expected_ids
        assert record.farm_id is None
        assert record.original_farm_id == farm_id
        assert record.farm_name_snapshot == farm_name

    assert {record.id for record in preserved} == expected_ids
