
from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity

from app.decorators import (
    ROLE_ADMIN,
    ROLE_FARMER,
    ROLE_FARM_MANAGER,
    role_required,
)
from app.extensions import db
from app.models.user import User
from app.services.farm_service import (
    FarmAccessDeniedError,
    FarmNotFoundError,
    get_assigned_farms,
    get_farm_details,
)


farms_bp = Blueprint("farms", __name__)


def get_current_actor():
    """Retrieve the authenticated user."""
    user_id = get_jwt_identity()

    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def serialize_farm(farm):
    """Return the farm's public details."""
    return {
        "id": farm.id,
        "name": farm.name,
        "description": farm.description,
        "county": farm.county,
        "town": farm.town,
        "physical_address": farm.physical_address,
        "capacity": farm.capacity,
        "available_capacity": farm.available_capacity,
        "facilities": farm.facilities,
        "status": farm.status,
        "created_at": (
            farm.created_at.isoformat()
            if farm.created_at else None
        ),
        "updated_at": (
            farm.updated_at.isoformat()
            if farm.updated_at else None
        ),
    }


@farms_bp.route("/farms/assigned", methods=["GET"])
@role_required(ROLE_FARM_MANAGER)
def list_assigned_farms():
    """List farms actively assigned to the current manager."""
    actor = get_current_actor()

    try:
        farms = get_assigned_farms(actor)

        return jsonify({
            "farms": [serialize_farm(farm) for farm in farms]
        }), 200

    except FarmAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403


@farms_bp.route("/farms/<int:farm_id>", methods=["GET"])
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def retrieve_farm(farm_id):
    """Retrieve farm details when the user is authorized."""
    actor = get_current_actor()

    try:
        farm = get_farm_details(actor, farm_id)
        return jsonify({"farm": serialize_farm(farm)}), 200

    except FarmNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except FarmAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403
