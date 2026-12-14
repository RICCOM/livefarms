
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from app.models import User
from app.extensions import db

from app.decorators import (
    role_required,
    ROLE_FARMER,
    ROLE_FARM_MANAGER,
    ROLE_ADMIN,
)
from app.services.farm_manager_service import (
    assign_farm_manager,
    revoke_farm_manager_assignment,
    get_farm_manager_assignments,
    ResourceNotFoundError,
    PermissionDeniedError,
    InvalidManagerError,
    DuplicateAssignmentError,
    AssignmentNotActiveError,
)


farm_manager_bp = Blueprint(
    "farm_managers",
    __name__
)


def get_current_actor():
    """Retrieve the authenticated user from the database."""

    user_id = get_jwt_identity()
    return db.session.get(User, int(user_id))


def serialize_assignment(assignment):
    """Return a safe representation of an assignment."""

    return {
        "id": assignment.id,
        "manager": {
            "id": assignment.manager.id,
            "first_name": assignment.manager.first_name,
            "last_name": assignment.manager.last_name,
            "email": assignment.manager.email,
        },
        "farm_id": assignment.farm_id,
        "status": assignment.status,
        "assigned_by_id": assignment.assigned_by_id,
        "assigned_at": assignment.assigned_at.isoformat(),
        "revoked_at": (
            assignment.revoked_at.isoformat()
            if assignment.revoked_at
            else None
        ),
    }


@farm_manager_bp.post("/farms/<int:farm_id>/managers")
@role_required(ROLE_FARMER, ROLE_ADMIN)
def assign_manager(farm_id):
    """Assign a farm manager to a farm."""

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON request body is required."
        }), 400

    manager_id = data.get("manager_id")

    if (
        isinstance(manager_id, bool)
        or not isinstance(manager_id, int)
        or manager_id <= 0
    ):
        return jsonify({
            "error": "manager_id must be a positive integer."
        }), 400

    actor = get_current_actor()

    try:
        assignment = assign_farm_manager(
            actor=actor,
            farm_id=farm_id,
            manager_id=manager_id,
        )

        return jsonify({
            "message": "Farm manager assigned successfully.",
            "assignment": serialize_assignment(assignment),
        }), 201

    except ResourceNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionDeniedError as error:
        return jsonify({"error": str(error)}), 403

    except InvalidManagerError as error:
        return jsonify({"error": str(error)}), 400

    except DuplicateAssignmentError as error:
        return jsonify({"error": str(error)}), 409


@farm_manager_bp.delete(
    "/farm-manager-assignments/<int:assignment_id>"
)
@role_required(ROLE_FARMER, ROLE_ADMIN)
def revoke_manager(assignment_id):
    """Revoke an existing farm manager assignment."""

    actor = get_current_actor()

    try:
        assignment = revoke_farm_manager_assignment(
            actor=actor,
            assignment_id=assignment_id,
        )

        return jsonify({
            "message": "Farm manager assignment revoked successfully.",
            "assignment": serialize_assignment(assignment),
        }), 200

    except ResourceNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionDeniedError as error:
        return jsonify({"error": str(error)}), 403

    except AssignmentNotActiveError as error:
        return jsonify({"error": str(error)}), 409
@farm_manager_bp.get("/farms/<int:farm_id>/managers")
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def list_farm_managers(farm_id):
    actor = get_current_actor()

    try:
        assignments = get_farm_manager_assignments(
            actor=actor,
            farm_id=farm_id,
        )

        return jsonify({
            "farm_id": farm_id,
            "managers": [
                serialize_assignment(assignment)
                for assignment in assignments
            ],
        }), 200

    except ResourceNotFoundError as error:
        return jsonify({"error": str(error)}), 404

    except PermissionDeniedError as error:
        return jsonify({"error": str(error)}), 403