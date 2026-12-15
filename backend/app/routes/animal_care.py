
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
from app.services.animal_care_service import (
    InvalidCareRecordError,
    PermissionDeniedError,
    ResourceNotFoundError,
    create_animal_care_record,
    get_animal_care_records,
    update_animal_care_record,
)


animal_care_bp = Blueprint("animal_care", __name__)


def get_current_actor():
    """Retrieve the authenticated user."""
    user_id = get_jwt_identity()

    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def serialize_care_record(record):
    """Serialize an animal care record."""
    return {
        "id": record.id,
        "animal_id": record.animal_id,
        "farm_id": record.farm_id,
        "boarding_id": record.boarding_id,
        "recorded_by_id": record.recorded_by_id,
        "record_type": record.record_type,
        "description": record.description,
        "recorded_at": (
            record.recorded_at.isoformat()
            if record.recorded_at else None
        ),
        "created_at": (
            record.created_at.isoformat()
            if record.created_at else None
        ),
        "updated_at": (
            record.updated_at.isoformat()
            if record.updated_at else None
        ),
    }


@animal_care_bp.route(
    "/animals/<int:animal_id>/care-records",
    methods=["GET"]
)
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def list_animal_care_records(animal_id):
    """Retrieve care records accessible to the current user."""
    actor = get_current_actor()

    try:
        records = get_animal_care_records(actor, animal_id)

        return jsonify({
            "care_records": [
                serialize_care_record(record)
                for record in records
            ]
        }), 200

    except ResourceNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionDeniedError as error:
        return jsonify({"error": str(error)}), 403


@animal_care_bp.route(
    "/animals/<int:animal_id>/care-records",
    methods=["POST"]
)
@role_required(ROLE_FARM_MANAGER)
def create_care_record(animal_id):
    """Create a care record for an actively boarded animal."""
    actor = get_current_actor()
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    allowed_fields = {
        "boarding_id",
        "record_type",
        "description",
    }

    unknown_fields = set(data) - allowed_fields

    if unknown_fields:
        return jsonify({
            "error": "Unsupported fields: "
            + ", ".join(sorted(unknown_fields))
        }), 400

    boarding_id = data.get("boarding_id")

    if isinstance(boarding_id, bool) or not isinstance(boarding_id, int):
        return jsonify({
            "error": "A valid integer boarding_id is required."
        }), 400

    try:
        record = create_animal_care_record(
            actor=actor,
            animal_id=animal_id,
            boarding_id=boarding_id,
            record_type=data.get("record_type"),
            description=data.get("description"),
        )

        return jsonify({
            "message": "Animal care record created successfully.",
            "care_record": serialize_care_record(record),
        }), 201

    except ResourceNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionDeniedError as error:
        return jsonify({"error": str(error)}), 403

    except InvalidCareRecordError as error:
        return jsonify({"error": str(error)}), 400


@animal_care_bp.route(
    "/care-records/<int:record_id>",
    methods=["PATCH"]
)
@role_required(ROLE_FARM_MANAGER)
def update_care_record(record_id):
    """Update permitted descriptive fields of a care record."""
    actor = get_current_actor()
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    allowed_fields = {
        "record_type",
        "description",
    }

    unknown_fields = set(data) - allowed_fields

    if unknown_fields:
        return jsonify({
            "error": "Unsupported or immutable fields: "
            + ", ".join(sorted(unknown_fields))
        }), 400

    if not data:
        return jsonify({
            "error": "Provide at least one field to update."
        }), 400

    try:
        record = update_animal_care_record(
            actor=actor,
            record_id=record_id,
            record_type=data.get("record_type"),
            description=data.get("description"),
        )

        return jsonify({
            "message": "Animal care record updated successfully.",
            "care_record": serialize_care_record(record),
        }), 200

    except ResourceNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionDeniedError as error:
        return jsonify({"error": str(error)}), 403

    except InvalidCareRecordError as error:
        return jsonify({"error": str(error)}), 400
