
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.models import (
    Animal,
    Boarding,
    BoardingRateProposal,
    Farm,
    FarmManagerAssignment,
)


# Business-rule exceptions
class BoardingNotFoundError(Exception):
    pass


class BoardingPermissionDeniedError(Exception):
    pass


class InvalidBoardingError(Exception):
    pass


class BoardingStateError(Exception):
    pass


def _validate_actor(actor):
    """Ensure the actor is an active user."""
    if actor is None or not actor.is_active:
        raise BoardingPermissionDeniedError(
            "An active user account is required."
        )


def _get_boarding_or_raise(boarding_id):
    boarding = db.session.get(Boarding, boarding_id)

    if boarding is None:
        raise BoardingNotFoundError("Boarding record not found.")

    return boarding


def _get_boarding_for_update(boarding_id):
    """Retrieve and lock a boarding record for a transaction."""
    boarding = (
        Boarding.query
        .filter_by(id=boarding_id)
        .with_for_update()
        .first()
    )

    if boarding is None:
        raise BoardingNotFoundError("Boarding record not found.")

    return boarding


def create_boarding_request(
    actor,
    animal_id,
    farm_id,
    start_date,
    end_date=None,
    notes=None,
):
    """
    Create a pending boarding request.

    Only the active owner of the animal can submit a request.
    The selected farm must be active.
    No capacity is reserved at this stage.
    """
    _validate_actor(actor)

    if actor.role != "farmer":
        raise BoardingPermissionDeniedError(
            "Only animal owners can submit boarding requests."
        )

    animal = db.session.get(Animal, animal_id)

    if animal is None:
        raise BoardingNotFoundError("Animal not found.")

    if animal.owner_id != actor.id:
        raise BoardingPermissionDeniedError(
            "You can only request boarding for your own animals."
        )

    farm = db.session.get(Farm, farm_id)

    if farm is None:
        raise BoardingNotFoundError("Farm not found.")

    if farm.status != "active":
        raise InvalidBoardingError(
            "Boarding requests can only be submitted to active farms."
        )

    if not isinstance(start_date, date) or isinstance(start_date, datetime):
        raise InvalidBoardingError(
            "A valid boarding start date is required."
        )

    if end_date is not None:
        if (
            not isinstance(end_date, date)
            or isinstance(end_date, datetime)
        ):
            raise InvalidBoardingError(
                "The boarding end date must be a valid date."
            )

        if end_date < start_date:
            raise InvalidBoardingError(
                "The boarding end date cannot precede the start date."
            )

    boarding = Boarding(
        animal_id=animal.id,
        farm_id=farm.id,
        requested_by_id=actor.id,
        start_date=start_date,
        end_date=end_date,
        agreed_monthly_rate=None,
        currency=farm.currency,
        billing_cycle="monthly",
        status="pending",
        notes=notes,
    )

    try:
        db.session.add(boarding)
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return boarding


def _can_view_boarding(actor, boarding):
    """Check whether an actor can view a boarding record."""
    if actor is None or not actor.is_active:
        return False

    if actor.role == "admin":
        return True

    if actor.role == "farmer":
        return (
            boarding.animal.owner_id == actor.id
            or boarding.farm.owner_id == actor.id
        )

    if actor.role == "farm_manager":
        if boarding.status != "active":
            return False

        assignment = FarmManagerAssignment.query.filter_by(
            user_id=actor.id,
            farm_id=boarding.farm_id,
            status="active",
        ).first()

        return assignment is not None

    return False


def get_boarding(actor, boarding_id):
    """Retrieve one boarding record if the actor can access it."""
    _validate_actor(actor)

    boarding = _get_boarding_or_raise(boarding_id)

    if not _can_view_boarding(actor, boarding):
        raise BoardingPermissionDeniedError(
            "You are not authorized to view this boarding record."
        )

    return boarding


def get_boardings(actor):
    """
    Retrieve boarding records visible to an actor.

    Admin: all records.
    Animal owner: all records for their animals.
    Farm owner: all records for their farms.
    Farm manager: active records at actively assigned farms.
    """
    _validate_actor(actor)

    query = Boarding.query

    if actor.role == "admin":
        return query.order_by(Boarding.created_at.desc()).all()

    if actor.role == "farmer":
        return (
            query
            .join(Animal)
            .join(Farm, Boarding.farm_id == Farm.id)
            .filter(
                db.or_(
                    Animal.owner_id == actor.id,
                    Farm.owner_id == actor.id,
                )
            )
            .order_by(Boarding.created_at.desc())
            .all()
        )

    if actor.role == "farm_manager":
        return (
            query
            .join(
                FarmManagerAssignment,
                FarmManagerAssignment.farm_id == Boarding.farm_id,
            )
            .filter(
                FarmManagerAssignment.user_id == actor.id,
                FarmManagerAssignment.status == "active",
                Boarding.status == "active",
            )
            .order_by(Boarding.created_at.desc())
            .all()
        )

    raise BoardingPermissionDeniedError(
        "You are not authorized to view boarding records."
    )


def _validate_proposed_rate(rate):
    """Validate and return a positive monthly rate with at most two decimals."""
    if isinstance(rate, bool):
        raise InvalidBoardingError(
            "The proposed rate must be a valid amount."
        )

    try:
        amount = Decimal(str(rate))
    except (InvalidOperation, TypeError, ValueError):
        raise InvalidBoardingError(
            "The proposed rate must be a valid amount."
        )

    if not amount.is_finite() or amount <= 0:
        raise InvalidBoardingError(
            "The proposed rate must be greater than zero."
        )

    if amount > Decimal("9999999999.99"):
        raise InvalidBoardingError(
            "The proposed rate is too large."
        )

    try:
        if amount != amount.quantize(Decimal("0.01")):
            raise InvalidBoardingError(
                "The proposed rate cannot have more than two decimal places."
            )
    except InvalidOperation:
        raise InvalidBoardingError(
            "The proposed rate must be a valid amount."
        )

    # Critical: without this return, the caller receives None.
    return amount


def _get_latest_proposal(boarding):
    return (
        BoardingRateProposal.query
        .filter_by(boarding_id=boarding.id)
        .order_by(
            BoardingRateProposal.proposed_at.desc(),
            BoardingRateProposal.id.desc(),
        )
        .first()
    )


def propose_boarding_rate(actor, boarding_id, monthly_rate):
    """
    Allow the farm owner to propose or revise a boarding rate.

    A previously proposed rate is superseded when a new proposal is made.
    An accepted rate cannot be revised.
    """
    _validate_actor(actor)

    amount = _validate_proposed_rate(monthly_rate)

    try:
        boarding = _get_boarding_for_update(boarding_id)
        farm = boarding.farm

        if actor.role != "farmer" or actor.id != farm.owner_id:
            raise BoardingPermissionDeniedError(
                "Only the farm owner can propose a boarding rate."
            )

        if boarding.status != "pending":
            raise BoardingStateError(
                "Rates can only be proposed for pending boarding requests."
            )

        latest = _get_latest_proposal(boarding)

        if latest and latest.status == "accepted":
            raise BoardingStateError(
                "An accepted boarding rate cannot be revised."
            )

        if latest and latest.status != "proposed":
            raise BoardingStateError(
                "This boarding request cannot receive another rate proposal."
            )

        now = datetime.now(timezone.utc)

        if latest:
            latest.status = "superseded"

        proposal = BoardingRateProposal(
            boarding_id=boarding.id,
            proposed_by_id=actor.id,
            monthly_rate=amount,
            currency=farm.currency,
            status="proposed",
            proposed_at=now,
        )

        db.session.add(proposal)
        db.session.commit()

        return proposal

    except Exception:
        db.session.rollback()
        raise


def accept_boarding_rate(actor, boarding_id):
    """Allow the animal owner to accept the latest proposed rate."""
    _validate_actor(actor)

    try:
        boarding = _get_boarding_for_update(boarding_id)

        if actor.role != "farmer" or actor.id != boarding.animal.owner_id:
            raise BoardingPermissionDeniedError(
                "Only the animal owner can accept a proposed rate."
            )

        if boarding.status != "pending":
            raise BoardingStateError(
                "Only pending boarding requests can have rates accepted."
            )

        proposal = _get_latest_proposal(boarding)

        if proposal is None or proposal.status != "proposed":
            raise BoardingStateError(
                "There is no outstanding rate proposal to accept."
            )

        now = datetime.now(timezone.utc)

        proposal.status = "accepted"
        proposal.responded_by_id = actor.id
        proposal.responded_at = now

        boarding.agreed_monthly_rate = proposal.monthly_rate
        boarding.currency = proposal.currency
        boarding.updated_at = now

        db.session.commit()

        return boarding

    except Exception:
        db.session.rollback()
        raise


def decline_boarding_rate(actor, boarding_id, response_note=None):
    """
    Allow the animal owner to decline the latest proposed rate.

    Declining permanently cancels the request.
    A new boarding request is required for further consideration.
    """
    _validate_actor(actor)

    if response_note is not None:
        if not isinstance(response_note, str):
            raise InvalidBoardingError(
                "The response note must be text."
            )

        response_note = response_note.strip()

    try:
        boarding = _get_boarding_for_update(boarding_id)

        if actor.role != "farmer" or actor.id != boarding.animal.owner_id:
            raise BoardingPermissionDeniedError(
                "Only the animal owner can decline a proposed rate."
            )

        if boarding.status != "pending":
            raise BoardingStateError(
                "Only pending boarding requests can have rates declined."
            )

        proposal = _get_latest_proposal(boarding)

        if proposal is None or proposal.status != "proposed":
            raise BoardingStateError(
                "There is no outstanding rate proposal to decline."
            )

        now = datetime.now(timezone.utc)

        proposal.status = "declined"
        proposal.responded_by_id = actor.id
        proposal.responded_at = now
        proposal.response_note = response_note

        boarding.status = "cancelled"
        boarding.cancelled_by_id = actor.id
        boarding.cancelled_at = now
        boarding.cancellation_reason = (
            response_note
            or "Animal owner declined the proposed boarding rate."
        )
        boarding.updated_at = now

        db.session.commit()

        return boarding

    except Exception:
        db.session.rollback()
        raise


def _is_active_farm_manager(actor, farm_id):
    """Check whether the actor has an active assignment to the farm."""
    if actor.role != "farm_manager":
        return False

    return (
        FarmManagerAssignment.query
        .filter_by(
            user_id=actor.id,
            farm_id=farm_id,
            status="active",
        )
        .first()
        is not None
    )


def _require_farm_owner_or_admin(actor, boarding):
    """Restrict an operation to the farm owner or an administrator."""
    if actor.role == "admin":
        return

    if actor.role == "farmer" and boarding.farm.owner_id == actor.id:
        return

    raise BoardingPermissionDeniedError(
        "Only the farm owner or an administrator can perform this action."
    )


def _require_lifecycle_manager(actor, boarding):
    """Allow the farm owner, admin or active assigned manager."""
    if actor.role == "admin":
        return

    if actor.role == "farmer" and boarding.farm.owner_id == actor.id:
        return

    if _is_active_farm_manager(actor, boarding.farm_id):
        return

    raise BoardingPermissionDeniedError(
        "You are not authorized to manage this boarding."
    )


def _reserve_farm_capacity(farm_id):
    """
    Atomically reserve one available slot.

    Returns False if no capacity is available.
    """
    updated = Farm.query.filter(
        Farm.id == farm_id,
        Farm.available_capacity > 0,
    ).update(
        {
            Farm.available_capacity: Farm.available_capacity - 1
        },
        synchronize_session=False,
    )

    return updated == 1


def _release_farm_capacity(farm_id):
    """
    Atomically release one slot without exceeding farm capacity.

    Returns False if capacity cannot safely be released.
    """
    updated = Farm.query.filter(
        Farm.id == farm_id,
        Farm.available_capacity < Farm.capacity,
    ).update(
        {
            Farm.available_capacity: Farm.available_capacity + 1
        },
        synchronize_session=False,
    )

    return updated == 1


def approve_boarding(actor, boarding_id):
    """
    Approve a pending boarding request.

    Only the farm owner or admin can approve.
    The animal owner must have accepted the latest rate proposal.
    One capacity slot is reserved upon successful approval.
    """
    _validate_actor(actor)

    try:
        boarding = _get_boarding_for_update(boarding_id)

        _require_farm_owner_or_admin(actor, boarding)

        if boarding.status != "pending":
            raise BoardingStateError(
                "Only pending boarding requests can be approved."
            )

        proposal = _get_latest_proposal(boarding)

        if proposal is None or proposal.status != "accepted":
            raise BoardingStateError(
                "The animal owner must accept the proposed rate before approval."
            )

        if boarding.agreed_monthly_rate is None:
            raise BoardingStateError(
                "An agreed monthly boarding rate is required for approval."
            )

        if not _reserve_farm_capacity(boarding.farm_id):
            raise InvalidBoardingError(
                "The farm has no remaining boarding capacity."
            )

        now = datetime.now(timezone.utc)

        boarding.status = "approved"
        boarding.approved_by_id = actor.id
        boarding.approved_at = now
        boarding.updated_at = now

        db.session.commit()
        db.session.refresh(boarding)

        return boarding

    except Exception:
        db.session.rollback()
        raise


def reject_boarding(actor, boarding_id, rejection_reason=None):
    """
    Reject a pending boarding request.

    Only the farm owner or admin can reject.
    Rejection does not reserve or release capacity.
    """
    _validate_actor(actor)

    if rejection_reason is not None:
        if not isinstance(rejection_reason, str):
            raise InvalidBoardingError(
                "The rejection reason must be text."
            )

        rejection_reason = rejection_reason.strip()

    try:
        boarding = _get_boarding_for_update(boarding_id)

        _require_farm_owner_or_admin(actor, boarding)

        if boarding.status != "pending":
            raise BoardingStateError(
                "Only pending boarding requests can be rejected."
            )

        now = datetime.now(timezone.utc)

        boarding.status = "rejected"
        boarding.rejected_by_id = actor.id
        boarding.rejected_at = now
        boarding.rejection_reason = rejection_reason
        boarding.updated_at = now

        db.session.commit()
        db.session.refresh(boarding)

        return boarding

    except Exception:
        db.session.rollback()
        raise


def activate_boarding(actor, boarding_id):
    """
    Activate an approved boarding.

    The farm owner, admin or active assigned manager can activate.
    Activation does not change farm capacity.
    """
    _validate_actor(actor)

    try:
        boarding = _get_boarding_for_update(boarding_id)

        _require_lifecycle_manager(actor, boarding)

        if boarding.status != "approved":
            raise BoardingStateError(
                "Only approved boarding requests can be activated."
            )

        now = datetime.now(timezone.utc)

        boarding.status = "active"
        boarding.activated_by_id = actor.id
        boarding.activated_at = now
        boarding.updated_at = now

        db.session.commit()
        db.session.refresh(boarding)

        return boarding

    except Exception:
        db.session.rollback()
        raise


def complete_boarding(actor, boarding_id):
    """
    Complete an active boarding.

    The farm owner, admin or active assigned manager can complete it.
    One reserved capacity slot is released upon completion.
    """
    _validate_actor(actor)

    try:
        boarding = _get_boarding_for_update(boarding_id)

        _require_lifecycle_manager(actor, boarding)

        if boarding.status != "active":
            raise BoardingStateError(
                "Only active boarding records can be completed."
            )

        if not _release_farm_capacity(boarding.farm_id):
            raise InvalidBoardingError(
                "Farm capacity cannot be released safely."
            )

        now = datetime.now(timezone.utc)

        boarding.status = "completed"
        boarding.completed_by_id = actor.id
        boarding.completed_at = now
        boarding.updated_at = now

        db.session.commit()
        db.session.refresh(boarding)

        return boarding

    except Exception:
        db.session.rollback()
        raise


def cancel_boarding(actor, boarding_id, cancellation_reason=None):
    """
    Cancel an eligible boarding request.

    Animal owners can cancel their own pending or approved requests.
    Farm owners and admins can cancel pending, approved or active records.
    Managers cannot cancel.

    Capacity is released only for approved or active records.
    """
    _validate_actor(actor)

    if cancellation_reason is not None:
        if not isinstance(cancellation_reason, str):
            raise InvalidBoardingError(
                "The cancellation reason must be text."
            )

        cancellation_reason = cancellation_reason.strip()

    try:
        boarding = _get_boarding_for_update(boarding_id)

        is_admin = actor.role == "admin"

        is_farm_owner = (
            actor.role == "farmer"
            and boarding.farm.owner_id == actor.id
        )

        is_animal_owner = (
            actor.role == "farmer"
            and boarding.animal.owner_id == actor.id
        )

        if not (is_admin or is_farm_owner or is_animal_owner):
            raise BoardingPermissionDeniedError(
                "You are not authorized to cancel this boarding."
            )

        if boarding.status not in ("pending", "approved", "active"):
            raise BoardingStateError(
                "This boarding record cannot be cancelled in its current state."
            )

        # Animal owners may cancel their own pending or approved requests,
        # but not active boardings.
        if (
            is_animal_owner
            and not is_farm_owner
            and not is_admin
            and boarding.status == "active"
        ):
            raise BoardingPermissionDeniedError(
                "Animal owners cannot cancel active boarding records."
            )

        # Only approved and active records have reserved capacity.
        if boarding.status in ("approved", "active"):
            if not _release_farm_capacity(boarding.farm_id):
                raise InvalidBoardingError(
                    "Farm capacity cannot be released safely."
                )

        now = datetime.now(timezone.utc)

        boarding.status = "cancelled"
        boarding.cancelled_by_id = actor.id
        boarding.cancelled_at = now
        boarding.cancellation_reason = cancellation_reason
        boarding.updated_at = now

        db.session.commit()
        db.session.refresh(boarding)

        return boarding

    except Exception:
        db.session.rollback()
        raise
