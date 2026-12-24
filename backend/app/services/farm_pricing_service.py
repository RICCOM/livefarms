from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Farm, FarmRateHistory


class FarmPricingValidationError(ValueError):
    """Raised when a proposed farm rate is invalid."""
    pass


def set_farm_rate(actor, farm_id, rate, change_reason=None):
    """
    Set or update a farm's monthly boarding rate.

    Only the active owner of the farm can change its rate.

    Every successful change creates a corresponding rate-history record.
    """

    # 1. Validate actor
    if actor is None or not actor.is_active:
        raise PermissionError(
            "Your account is inactive or unavailable."
        )

    # 2. Retrieve farm
    farm = db.session.get(Farm, farm_id)

    if farm is None:
        raise LookupError("Farm not found.")

    # 3. Enforce farm-owner-only authorization
    if actor.role != "farmer" or actor.id != farm.owner_id:
        raise PermissionError(
            "Only the farm owner can change the monthly boarding rate."
        )

    # 4. Validate proposed rate
    try:
        new_rate = Decimal(str(rate))
    except (InvalidOperation, TypeError, ValueError):
        raise FarmPricingValidationError(
            "The monthly rate must be a valid decimal amount."
        )

    if not new_rate.is_finite() or new_rate <= 0:
        raise FarmPricingValidationError(
            "The monthly rate must be greater than zero."
        )

    if new_rate != new_rate.quantize(Decimal("0.01")):
        raise FarmPricingValidationError(
            "The monthly rate cannot have more than two decimal places."
        )

    # 5. Validate optional change reason
    if change_reason is not None:
        if not isinstance(change_reason, str):
            raise FarmPricingValidationError(
                "The change reason must be text."
            )

        change_reason = change_reason.strip()

        if len(change_reason) > 255:
            raise FarmPricingValidationError(
                "The change reason cannot exceed 255 characters."
            )

        if not change_reason:
            change_reason = None

    # 6. Capture previous rate
    previous_rate = farm.monthly_rate

    # 7. Update farm pricing
    now = datetime.now(timezone.utc)

    farm.monthly_rate = new_rate
    farm.rate_updated_at = now
    farm.rate_last_reviewed_at = now

    # 8. Create immutable pricing history entry
    history = FarmRateHistory(
        farm_id=farm.id,
        original_farm_id=farm.id,
        farm_name_snapshot=farm.name,
        previous_rate=previous_rate,
        new_rate=new_rate,
        currency=farm.currency,
        changed_by_id=actor.id,
        change_reason=change_reason,
        created_at=now,
    )

    try:
        db.session.add(history)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        raise

    return farm