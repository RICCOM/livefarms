
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.decorators import (
    ROLE_ADMIN,
    ROLE_FARMER,
    ROLE_FARM_MANAGER,
    role_required,
)
from app.services.farm_pricing_service import (
    set_farm_rate,
    FarmPricingValidationError,
)
from app.extensions import db
from app.models.user import User
from app.services.farm_service import (
    discover_hosting_farms,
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


def serialize_discoverable_farm(farm):
    """Return limited information for farm discovery."""

    return {
        "id": farm.id,
        "name": farm.name,
        "description": farm.description,
        "county": farm.county,
        "town": farm.town,
        "facilities": farm.facilities,
        "capacity": farm.capacity,
        "available_capacity": farm.available_capacity,
        "monthly_rate": (
            str(farm.monthly_rate)
            if farm.monthly_rate is not None
            else None
        ),
        "currency": farm.currency,
    }


def serialize_farm_pricing(farm):
    """Serialize the current farm pricing configuration."""

    return {
        "farm_id": farm.id,
        "monthly_rate": (
            str(farm.monthly_rate)
            if farm.monthly_rate is not None
            else None
        ),
        "currency": farm.currency,
        "rate_updated_at": (
            farm.rate_updated_at.isoformat()
            if farm.rate_updated_at else None
        ),
        "rate_last_reviewed_at": (
            farm.rate_last_reviewed_at.isoformat()
            if farm.rate_last_reviewed_at else None
        ),
    }


def serialize_rate_history(history):
    """Serialize an individual farm rate history record."""

    return {
        "id": history.id,
        "farm_id": history.farm_id,
        "previous_rate": (
            str(history.previous_rate)
            if history.previous_rate is not None
            else None
        ),
        "new_rate": str(history.new_rate),
        "currency": history.currency,
        "changed_by_id": history.changed_by_id,
        "change_reason": history.change_reason,
        "created_at": (
            history.created_at.isoformat()
            if history.created_at else None
        ),
    }


@farms_bp.route("/farms/discover", methods=["GET"])
@role_required(ROLE_FARMER)
def discover_farms():
    """Discover active farms with available hosting capacity."""

    actor = get_current_actor()

    try:
        farms = discover_hosting_farms(actor)

        return jsonify({
            "farms": [
                serialize_discoverable_farm(farm)
                for farm in farms
            ],
            "total": len(farms),
        }), 200

    except FarmAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403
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

@farms_bp.route(
    "/farms/<int:farm_id>/pricing",
    methods=["GET"]
)
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def retrieve_farm_pricing(farm_id):
    """Retrieve current pricing for an authorized farm."""

    actor = get_current_actor()

    try:
        farm = get_farm_details(actor, farm_id)

        return jsonify({
            "pricing": serialize_farm_pricing(farm)
        }), 200

    except FarmNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except FarmAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403


@farms_bp.route(
    "/farms/<int:farm_id>/pricing",
    methods=["PUT"]
)
@role_required(ROLE_FARMER)
def update_farm_pricing(farm_id):
    """Set or update a farm's monthly boarding rate."""

    actor = get_current_actor()

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON request body is required."
        }), 400

    if "monthly_rate" not in data:
        return jsonify({
            "error": "monthly_rate is required."
        }), 400

    try:
        farm = set_farm_rate(
            actor=actor,
            farm_id=farm_id,
            rate=data["monthly_rate"],
            change_reason=data.get("change_reason"),
        )

        return jsonify({
            "message": "Farm monthly rate updated successfully.",
            "pricing": serialize_farm_pricing(farm),
        }), 200

    except LookupError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    except FarmPricingValidationError as error:
        return jsonify({"error": str(error)}), 400


@farms_bp.route(
    "/farms/<int:farm_id>/pricing/history",
    methods=["GET"]
)
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def retrieve_farm_pricing_history(farm_id):
    """Retrieve pricing history for an authorized farm."""

    actor = get_current_actor()

    try:
        farm = get_farm_details(actor, farm_id)

        return jsonify({
            "farm_id": farm.id,
            "currency": farm.currency,
            "history": [
                serialize_rate_history(record)
                for record in farm.rate_history
            ],
        }), 200

    except FarmNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except FarmAccessDeniedError as error:
        return jsonify({"error": str(error)}), 403
