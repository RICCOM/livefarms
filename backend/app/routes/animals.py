from datetime import date


from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.decorators import (
    ROLE_ADMIN,
    ROLE_FARMER,
    ROLE_FARM_MANAGER,
    role_required,
)
from app.extensions import db
from app.models.user import User
from app.services.animal_service import (
    AnimalAccessDeniedError,
    AnimalNotFoundError,
    DuplicateTagNumberError,
    InvalidAnimalError,
    get_animal,
    get_animals,
    register_animal,
    update_animal,
)


animals_bp = Blueprint("animals", __name__)


def get_current_actor():
    """Retrieve the authenticated user."""
    user_id = get_jwt_identity()

    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def serialize_animal(animal):
    """Serialize an animal resource."""
    return {
        "id": animal.id,
        "owner_id": animal.owner_id,
        "tag_number": animal.tag_number,
        "name": animal.name,
        "species": animal.species,
        "breed": animal.breed,
        "gender": animal.gender,
        "date_of_birth": (
            animal.date_of_birth.isoformat()
            if animal.date_of_birth else None
        ),
        "weight_kg": (
            str(animal.weight_kg)
            if animal.weight_kg is not None else None
        ),
        "health_status": animal.health_status,
        "description": animal.description,
        "status": animal.status,
        "created_at": (
            animal.created_at.isoformat()
            if animal.created_at else None
        ),
        "updated_at": (
            animal.updated_at.isoformat()
            if animal.updated_at else None
        ),
    }


def parse_animal_payload(data):
    """Validate JSON structure and convert date fields."""
    if not isinstance(data, dict):
        raise InvalidAnimalError(
            "A valid JSON object is required."
        )

    payload = data.copy()

    if "date_of_birth" in payload:
        value = payload["date_of_birth"]

        if value is None:
            pass
        elif not isinstance(value, str):
            raise InvalidAnimalError(
                "date_of_birth must use YYYY-MM-DD format."
            )
        else:
            try:
                parsed_date = date.fromisoformat(value)
            except ValueError as error:
                raise InvalidAnimalError(
                    "date_of_birth must use YYYY-MM-DD format."
                ) from error

            if parsed_date.isoformat() != value:
                raise InvalidAnimalError(
                    "date_of_birth must use YYYY-MM-DD format."
                )

            payload["date_of_birth"] = parsed_date

    return payload


@animals_bp.route("/animals", methods=["POST"])
@role_required(ROLE_FARMER)
def create_animal():
    """Register livestock owned by the authenticated farmer."""
    actor = get_current_actor()

    try:
        data = parse_animal_payload(
            request.get_json(silent=True)
        )

        animal = register_animal(actor, data)

        return jsonify({
            "message": "Animal registered successfully.",
            "animal": serialize_animal(animal),
        }), 201

    except InvalidAnimalError as error:
        return jsonify({"error": str(error)}), 400

    except DuplicateTagNumberError as error:
        return jsonify({"error": str(error)}), 409

    except AnimalAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403


@animals_bp.route("/animals", methods=["GET"])
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def list_animals():
    """List animals accessible to the authenticated user."""
    actor = get_current_actor()

    try:
        animals = get_animals(actor)

        return jsonify({
            "animals": [
                serialize_animal(animal)
                for animal in animals
            ]
        }), 200

    except AnimalAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403


@animals_bp.route("/animals/<int:animal_id>", methods=["GET"])
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def retrieve_animal(animal_id):
    """Retrieve an animal within the user's authorized scope."""
    actor = get_current_actor()

    try:
        animal = get_animal(actor, animal_id)

        return jsonify({
            "animal": serialize_animal(animal)
        }), 200

    except AnimalNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except AnimalAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403


@animals_bp.route("/animals/<int:animal_id>", methods=["PATCH"])
@role_required(ROLE_FARMER, ROLE_ADMIN)
def edit_animal(animal_id):
    """Update permitted animal information."""
    actor = get_current_actor()

    try:
        data = parse_animal_payload(
            request.get_json(silent=True)
        )

        animal = update_animal(
            actor=actor,
            animal_id=animal_id,
            data=data,
        )

        return jsonify({
            "message": "Animal updated successfully.",
            "animal": serialize_animal(animal),
        }), 200

    except AnimalNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except AnimalAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403

    except InvalidAnimalError as error:
        return jsonify({"error": str(error)}), 400

    except DuplicateTagNumberError as error:
        return jsonify({"error": str(error)}), 409
