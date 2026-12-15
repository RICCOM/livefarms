
from app.extensions import db
from app.models.animal import Animal
from app.models.animal_care_record import AnimalCareRecord
from app.models.boarding import Boarding
from app.models.farm_manager_assignment import FarmManagerAssignment


# Business-rule exceptions
class ResourceNotFoundError(Exception):
    pass


class PermissionDeniedError(Exception):
    pass


class InvalidCareRecordError(Exception):
    pass


def _validate_record_fields(record_type, description):
    """Validate care-record descriptive fields."""

    if not isinstance(record_type, str) or not record_type.strip():
        raise InvalidCareRecordError("Record type is required.")

    if len(record_type.strip()) > 50:
        raise InvalidCareRecordError(
            "Record type cannot exceed 50 characters."
        )

    if not isinstance(description, str) or not description.strip():
        raise InvalidCareRecordError("Description is required.")

    return record_type.strip(), description.strip()


def _require_active_manager(actor):
    """Ensure the actor is an active farm manager."""

    if (
        actor is None
        or not actor.is_active
        or actor.role != "farm_manager"
    ):
        raise PermissionDeniedError(
            "Only active farm managers can perform this operation."
        )


def _get_active_manager_assignment(actor, farm_id):
    """Find the manager's active assignment to a farm."""

    assignment = FarmManagerAssignment.query.filter_by(
        user_id=actor.id,
        farm_id=farm_id,
        status="active"
    ).first()

    if assignment is None:
        raise PermissionDeniedError(
            "You are not actively assigned to this farm."
        )

    return assignment


def _get_valid_active_boarding(animal_id, boarding_id):
    """Retrieve an active boarding belonging to the specified animal."""

    boarding = db.session.get(Boarding, boarding_id)

    if boarding is None:
        raise ResourceNotFoundError("Boarding not found.")

    if boarding.animal_id != animal_id:
        raise InvalidCareRecordError(
            "The boarding does not belong to this animal."
        )

    if boarding.status != "active":
        raise InvalidCareRecordError(
            "Care records can only be created or updated "
            "for active boardings."
        )

    return boarding


def create_animal_care_record(
    actor,
    animal_id,
    boarding_id,
    record_type,
    description
):
    """
    Create a care record for an animal currently boarded
    at a farm assigned to the acting manager.
    """

    _require_active_manager(actor)

    animal = db.session.get(Animal, animal_id)

    if animal is None:
        raise ResourceNotFoundError("Animal not found.")

    boarding = _get_valid_active_boarding(
        animal_id,
        boarding_id
    )

    _get_active_manager_assignment(
        actor,
        boarding.farm_id
    )

    record_type, description = _validate_record_fields(
        record_type,
        description
    )

    record = AnimalCareRecord(
        animal_id=animal.id,
        farm_id=boarding.farm_id,
        boarding_id=boarding.id,
        recorded_by_id=actor.id,
        record_type=record_type,
        description=description
    )

    try:
        db.session.add(record)
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return record


def get_animal_care_records(actor, animal_id):
    """
    Retrieve care records according to the actor's role.

    Admin:
        Can view all care records.

    Animal owner:
        Can view all historical records for their own animal.

    Farm manager:
        Can view all care records for an animal currently
        boarded at a farm to which the manager is actively assigned.
        This includes historical records from previous boardings
        at that same farm.
    """

    if actor is None or not actor.is_active:
        raise PermissionDeniedError(
            "Your account is inactive or unavailable."
        )

    animal = db.session.get(Animal, animal_id)

    if animal is None:
        raise ResourceNotFoundError("Animal not found.")

    query = AnimalCareRecord.query.filter_by(
        animal_id=animal_id
    )

    if actor.role == "admin":
        pass

    elif actor.role == "farmer":
        if animal.owner_id != actor.id:
            raise PermissionDeniedError(
                "You can only view care records for your own animals."
            )

    elif actor.role == "farm_manager":
        # Find farms where this animal is currently boarded
        # and the manager has an active assignment.
        active_boarding_farms = (
            db.session.query(Boarding.farm_id)
            .join(
                FarmManagerAssignment,
                FarmManagerAssignment.farm_id == Boarding.farm_id
            )
            .filter(
                Boarding.animal_id == animal_id,
                Boarding.status == "active",
                FarmManagerAssignment.user_id == actor.id,
                FarmManagerAssignment.status == "active"
            )
            .subquery()
        )

        # Return all records for this animal from those farms,
        # including records linked to previously completed boardings.
        query = query.filter(
            AnimalCareRecord.farm_id.in_(
                db.session.query(active_boarding_farms.c.farm_id)
            )
        )

    else:
        raise PermissionDeniedError(
            "You are not authorized to view care records."
        )

    return query.order_by(
        AnimalCareRecord.recorded_at.desc(),
        AnimalCareRecord.id.desc()
    ).all()


def update_animal_care_record(
    actor,
    record_id,
    record_type=None,
    description=None
):
    """
    Update the descriptive fields of a care record.

    Only an actively assigned farm manager can update a record
    linked to an active boarding at their assigned farm.

    Original author, animal, farm, boarding and recorded_at
    are immutable.
    """

    _require_active_manager(actor)

    record = db.session.get(AnimalCareRecord, record_id)

    if record is None:
        raise ResourceNotFoundError(
            "Animal care record not found."
        )

    boarding = db.session.get(Boarding, record.boarding_id)

    if boarding is None:
        raise InvalidCareRecordError(
            "The associated boarding could not be found."
        )

    if (
        boarding.animal_id != record.animal_id
        or boarding.farm_id != record.farm_id
    ):
        raise InvalidCareRecordError(
            "The care record has an inconsistent boarding association."
        )

    if boarding.status != "active":
        raise InvalidCareRecordError(
            "Only records associated with active boardings can be updated."
        )

    _get_active_manager_assignment(
        actor,
        record.farm_id
    )

    if record_type is None and description is None:
        raise InvalidCareRecordError(
            "Provide at least one field to update."
        )

    if record_type is not None:
        if not isinstance(record_type, str) or not record_type.strip():
            raise InvalidCareRecordError(
                "Record type cannot be empty."
            )

        if len(record_type.strip()) > 50:
            raise InvalidCareRecordError(
                "Record type cannot exceed 50 characters."
            )

        record.record_type = record_type.strip()

    if description is not None:
        if not isinstance(description, str) or not description.strip():
            raise InvalidCareRecordError(
                "Description cannot be empty."
            )

        record.description = description.strip()

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return record
