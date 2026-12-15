
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Animal, Boarding, FarmManagerAssignment


# Business-rule exceptions
class AnimalNotFoundError(Exception):
    pass


class AnimalAccessDeniedError(Exception):
    pass


class InvalidAnimalError(Exception):
    pass


class DuplicateTagNumberError(Exception):
    pass


# Fields ordinary animal registration and updates may change.
EDITABLE_FIELDS = {
    "tag_number",
    "name",
    "species",
    "breed",
    "gender",
    "date_of_birth",
    "weight_kg",
    "health_status",
    "description",
}

STRING_LIMITS = {
    "tag_number": 100,
    "name": 100,
    "species": 50,
    "breed": 100,
    "gender": 20,
    "health_status": 50,
}

OPTIONAL_STRING_FIELDS = {
    "name",
    "breed",
    "description",
}


def _require_active_actor(actor):
    """Ensure the acting user exists and has an active account."""

    if actor is None or not actor.is_active:
        raise AnimalAccessDeniedError(
            "Your account is inactive or unavailable."
        )


def _validate_string(field, value):
    """Validate and normalize a string field."""

    if not isinstance(value, str) or not value.strip():
        raise InvalidAnimalError(
            f"{field} must be a non-empty string."
        )

    value = value.strip()
    maximum = STRING_LIMITS[field]

    if len(value) > maximum:
        raise InvalidAnimalError(
            f"{field} cannot exceed {maximum} characters."
        )

    return value


def _validate_animal_data(data, creating=False):
    """Validate registration or update fields."""

    if not isinstance(data, dict):
        raise InvalidAnimalError(
            "Animal data must be a JSON object."
        )

    unsupported = set(data) - EDITABLE_FIELDS

    if unsupported:
        raise InvalidAnimalError(
            "Unsupported or immutable fields: "
            + ", ".join(sorted(unsupported))
        )

    if creating:
        for field in ("tag_number", "species", "gender"):
            if field not in data:
                raise InvalidAnimalError(
                    f"{field} is required."
                )

    if not creating and not data:
        raise InvalidAnimalError(
            "Provide at least one field to update."
        )

    validated = {}

    for field, value in data.items():

        if field in STRING_LIMITS:
            if value is None and field in OPTIONAL_STRING_FIELDS:
                validated[field] = None
            else:
                validated[field] = _validate_string(field, value)

        elif field == "description":
            if value is None:
                validated[field] = None
            elif not isinstance(value, str) or not value.strip():
                raise InvalidAnimalError(
                    "description must be a non-empty string or null."
                )
            else:
                validated[field] = value.strip()

        elif field == "date_of_birth":
            if value is not None and (
                not isinstance(value, date)
                or isinstance(value, datetime)
            ):
                raise InvalidAnimalError(
                    "date_of_birth must be a valid date."
                )

            validated[field] = value

        elif field == "weight_kg":
            if value is None:
                validated[field] = None
                continue

            if isinstance(value, bool):
                raise InvalidAnimalError(
                    "weight_kg must be a positive number."
                )

            try:
                weight = Decimal(str(value))
            except (InvalidOperation, ValueError):
                raise InvalidAnimalError(
                    "weight_kg must be a valid number."
                )

            if not weight.is_finite() or weight <= 0:
                raise InvalidAnimalError(
                    "weight_kg must be a positive number."
                )

            if weight > Decimal("99999999.99"):
                raise InvalidAnimalError(
                    "weight_kg exceeds the supported maximum."
                )

            if weight.quantize(Decimal("0.01")) != weight:
                raise InvalidAnimalError(
                    "weight_kg cannot have more than two decimal places."
                )

            validated[field] = weight

    return validated


def _ensure_unique_tag_number(tag_number, exclude_animal_id=None):
    """Check whether a livestock tag number is already registered."""

    query = Animal.query.filter_by(tag_number=tag_number)

    if exclude_animal_id is not None:
        query = query.filter(
            Animal.id != exclude_animal_id
        )

    if query.first() is not None:
        raise DuplicateTagNumberError(
            "An animal with this tag number already exists."
        )


def _is_duplicate_tag_number_error(error):
    """Identify database uniqueness violations for animal tag numbers."""

    original_error = error.orig

    # PostgreSQL exposes the violated constraint name.
    diagnostic = getattr(original_error, "diag", None)
    constraint_name = getattr(diagnostic, "constraint_name", None)

    if constraint_name:
        return "tag_number" in constraint_name.lower()

    # SQLite exposes the affected column in its error message.
    error_message = str(original_error).lower()

    return (
        "unique constraint failed: animals.tag_number"
        in error_message
    )



def _get_manager_animal_query(manager):
    """
    Return animals currently boarded at farms where the manager
    has an active assignment.
    """

    return (
        Animal.query
        .join(
            Boarding,
            Boarding.animal_id == Animal.id
        )
        .join(
            FarmManagerAssignment,
            FarmManagerAssignment.farm_id == Boarding.farm_id
        )
        .filter(
            Boarding.status == "active",
            FarmManagerAssignment.user_id == manager.id,
            FarmManagerAssignment.status == "active",
        )
        .distinct()
    )


def _can_view_animal(actor, animal):
    """Check whether the actor can view a particular animal."""

    _require_active_actor(actor)

    if actor.role == "admin":
        return True

    if actor.role == "farmer":
        return animal.owner_id == actor.id

    if actor.role == "farm_manager":
        return (
            _get_manager_animal_query(actor)
            .filter(Animal.id == animal.id)
            .first()
            is not None
        )

    return False


def register_animal(actor, data):
    """Register an animal owned by the authenticated farmer."""

    _require_active_actor(actor)

    if actor.role != "farmer":
        raise AnimalAccessDeniedError(
            "Only farmers can register animals."
        )

    validated = _validate_animal_data(
        data,
        creating=True
    )

    if "health_status" not in validated:
        validated["health_status"] = "unknown"

    _ensure_unique_tag_number(validated["tag_number"])

    animal = Animal(
        owner_id=actor.id,
        **validated
    )

    try:
        db.session.add(animal)
        db.session.commit()

    except IntegrityError as error:
        db.session.rollback()

        if _is_duplicate_tag_number_error(error):
            raise DuplicateTagNumberError(
                "An animal with this tag number already exists."
            ) from error

        raise

    except Exception:
        db.session.rollback()
        raise

    return animal


def get_animals(actor):
    """List animals according to the actor's role and permissions."""

    _require_active_actor(actor)

    if actor.role == "admin":
        query = Animal.query

    elif actor.role == "farmer":
        query = Animal.query.filter_by(
            owner_id=actor.id
        )

    elif actor.role == "farm_manager":
        query = _get_manager_animal_query(actor)

    else:
        raise AnimalAccessDeniedError(
            "You are not authorized to view animals."
        )

    return query.order_by(
        Animal.created_at.desc(),
        Animal.id.desc()
    ).all()


def get_animal(actor, animal_id):
    """Retrieve one animal within the actor's authorized scope."""

    _require_active_actor(actor)

    animal = db.session.get(Animal, animal_id)

    if animal is None:
        raise AnimalNotFoundError("Animal not found.")

    if not _can_view_animal(actor, animal):
        raise AnimalAccessDeniedError(
            "You are not authorized to view this animal."
        )

    return animal


def update_animal(actor, animal_id, data):
    """
    Update permitted animal information.

    Farmers may update their own animals.
    Administrators may update any animal.
    Ownership and operational status remain immutable.
    """

    _require_active_actor(actor)

    if actor.role not in ("farmer", "admin"):
        raise AnimalAccessDeniedError(
            "Farm managers cannot update animal information."
        )

    animal = db.session.get(Animal, animal_id)

    if animal is None:
        raise AnimalNotFoundError("Animal not found.")

    if actor.role == "farmer" and animal.owner_id != actor.id:
        raise AnimalAccessDeniedError(
            "You can only update your own animals."
        )

    validated = _validate_animal_data(data)

    if "tag_number" in validated:
        _ensure_unique_tag_number(
            validated["tag_number"],
            exclude_animal_id=animal.id
        )

    for field, value in validated.items():
        setattr(animal, field, value)

    try:
        db.session.commit()

    except IntegrityError as error:
        db.session.rollback()

        if _is_duplicate_tag_number_error(error):
            raise DuplicateTagNumberError(
                "An animal with this tag number already exists."
            ) from error

        raise

    except Exception:
        db.session.rollback()
        raise

    return animal
