
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from datetime import date
from app.decorators import (
    ROLE_ADMIN,
    ROLE_FARMER,
    ROLE_FARM_MANAGER,
    role_required,
)
from app.extensions import db
from app.models.user import User

from app.services.boarding_service import (
    BoardingNotFoundError,
    BoardingPermissionDeniedError,
    InvalidBoardingError,
    BoardingStateError,
    create_boarding_request,
    get_boarding,
    get_boardings,
    propose_boarding_rate,
    accept_boarding_rate,
    decline_boarding_rate,
    approve_boarding,
    reject_boarding,
    activate_boarding,
    complete_boarding,
    cancel_boarding,
)


boardings_bp = Blueprint("boardings", __name__)


def get_current_actor():
    """Retrieve the authenticated user."""
    user_id = get_jwt_identity()

    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def serialize_rate_proposal(proposal):
    """Serialize a boarding rate proposal."""
    return {
        "id": proposal.id,
        "boarding_id": proposal.boarding_id,
        "proposed_by_id": proposal.proposed_by_id,
        "monthly_rate": str(proposal.monthly_rate),
        "currency": proposal.currency,
        "status": proposal.status,
        "proposed_at": (
            proposal.proposed_at.isoformat()
            if proposal.proposed_at else None
        ),
        "responded_by_id": proposal.responded_by_id,
        "responded_at": (
            proposal.responded_at.isoformat()
            if proposal.responded_at else None
        ),
        "response_note": proposal.response_note,
    }


def serialize_boarding(boarding):
    """Serialize a boarding record."""
    return {
        "id": boarding.id,
        "animal_id": boarding.animal_id,
        "farm_id": boarding.farm_id,
        "requested_by_id": boarding.requested_by_id,
        "start_date": (
            boarding.start_date.isoformat()
            if boarding.start_date else None
        ),
        "end_date": (
            boarding.end_date.isoformat()
            if boarding.end_date else None
        ),
        "agreed_monthly_rate": (
            str(boarding.agreed_monthly_rate)
            if boarding.agreed_monthly_rate is not None
            else None
        ),
        "currency": boarding.currency,
        "billing_cycle": boarding.billing_cycle,
        "status": boarding.status,
        "approved_by_id": boarding.approved_by_id,
        "approved_at": (
            boarding.approved_at.isoformat()
            if boarding.approved_at else None
        ),
        "rejected_by_id": boarding.rejected_by_id,
        "rejected_at": (
            boarding.rejected_at.isoformat()
            if boarding.rejected_at else None
        ),
        "rejection_reason": boarding.rejection_reason,
        "activated_by_id": boarding.activated_by_id,
        "activated_at": (
            boarding.activated_at.isoformat()
            if boarding.activated_at else None
        ),
        "completed_by_id": boarding.completed_by_id,
        "completed_at": (
            boarding.completed_at.isoformat()
            if boarding.completed_at else None
        ),
        "cancelled_by_id": boarding.cancelled_by_id,
        "cancelled_at": (
            boarding.cancelled_at.isoformat()
            if boarding.cancelled_at else None
        ),
        "cancellation_reason": boarding.cancellation_reason,
        "notes": boarding.notes,
        "rate_proposals": [
            serialize_rate_proposal(proposal)
            for proposal in boarding.rate_proposals
        ],
        "created_at": (
            boarding.created_at.isoformat()
            if boarding.created_at else None
        ),
        "updated_at": (
            boarding.updated_at.isoformat()
            if boarding.updated_at else None
        ),
    }


def parse_iso_date(value, field_name):
    """Parse an ISO-format date from request data."""
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a valid date.")

    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")

@boardings_bp.route("/boardings", methods=["POST"])
@role_required(ROLE_FARMER)
def create_boarding():
    actor = get_current_actor()
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    allowed_fields = {
        "animal_id",
        "farm_id",
        "start_date",
        "end_date",
        "notes",
    }

    unknown_fields = set(data) - allowed_fields
    if unknown_fields:
        return jsonify({
            "error": "Unknown fields.",
            "fields": sorted(unknown_fields),
        }), 400

    animal_id = data.get("animal_id")
    farm_id = data.get("farm_id")

    for field, value in (("animal_id", animal_id), ("farm_id", farm_id)):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            return jsonify({"error": f"{field} must be a positive integer."}), 400

    try:
        start_date = parse_iso_date(data.get("start_date"), "start_date")
        end_date = (
            parse_iso_date(data["end_date"], "end_date")
            if data.get("end_date") is not None
            else None
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    notes = data.get("notes")
    if notes is not None and not isinstance(notes, str):
        return jsonify({"error": "notes must be a string."}), 400

    try:
        boarding = create_boarding_request(
            actor=actor,
            animal_id=animal_id,
            farm_id=farm_id,
            start_date=start_date,
            end_date=end_date,
            notes=notes,
        )
        return jsonify({
            "message": "Boarding request created successfully.",
            "boarding": serialize_boarding(boarding),
        }), 201

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409


@boardings_bp.route("/boardings", methods=["GET"])
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def list_boardings():
    actor = get_current_actor()

    try:
        boardings = get_boardings(actor)
        return jsonify({
            "boardings": [
                serialize_boarding(boarding)
                for boarding in boardings
            ]
        }), 200

    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403


@boardings_bp.route("/boardings/<int:boarding_id>", methods=["GET"])
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def retrieve_boarding(boarding_id):
    actor = get_current_actor()

    try:
        boarding = get_boarding(actor, boarding_id)
        return jsonify({
            "boarding": serialize_boarding(boarding),
        }), 200

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403

# ---------------------------------------------------------
# Boarding rate negotiation
# ---------------------------------------------------------

@boardings_bp.route(
    "/boardings/<int:boarding_id>/propose-rate",
    methods=["POST"],
)
@role_required(ROLE_FARMER)
def propose_rate(boarding_id):
    actor = get_current_actor()
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    unknown_fields = set(data) - {"monthly_rate"}
    if unknown_fields:
        return jsonify({
            "error": "Unknown fields.",
            "fields": sorted(unknown_fields),
        }), 400

    monthly_rate = data.get("monthly_rate")

    if (
        isinstance(monthly_rate, bool)
        or not isinstance(monthly_rate, (int, float, str))
    ):
        return jsonify({
            "error": "monthly_rate must be a valid numeric value."
        }), 400

    try:
        proposal = propose_boarding_rate(
            actor=actor,
            boarding_id=boarding_id,
            monthly_rate=monthly_rate,
        )

        return jsonify({
            "message": "Boarding rate proposed successfully.",
            "rate_proposal": serialize_rate_proposal(proposal),
        }), 201

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409


@boardings_bp.route(
    "/boardings/<int:boarding_id>/accept-rate",
    methods=["POST"],
)
@role_required(ROLE_FARMER)
def accept_rate(boarding_id):
    actor = get_current_actor()

    try:
        boarding = accept_boarding_rate(
            actor=actor,
            boarding_id=boarding_id,
        )

        return jsonify({
            "message": "Boarding rate accepted successfully.",
            "boarding": serialize_boarding(boarding),
        }), 200

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409


@boardings_bp.route(
    "/boardings/<int:boarding_id>/decline-rate",
    methods=["POST"],
)
@role_required(ROLE_FARMER)
def decline_rate(boarding_id):
    actor = get_current_actor()
    data = request.get_json(silent=True)

    if data is None:
        data = {}

    if not isinstance(data, dict):
        return jsonify({"error": "A valid JSON object is required."}), 400

    unknown_fields = set(data) - {"response_note"}
    if unknown_fields:
        return jsonify({
            "error": "Unknown fields.",
            "fields": sorted(unknown_fields),
        }), 400

    response_note = data.get("response_note")

    if response_note is not None and not isinstance(response_note, str):
        return jsonify({
            "error": "response_note must be a string."
        }), 400

    try:
        boarding = decline_boarding_rate(
            actor=actor,
            boarding_id=boarding_id,
            response_note=response_note,
        )

        return jsonify({
            "message": "Boarding rate declined successfully.",
            "boarding": serialize_boarding(boarding),
        }), 200

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409

@boardings_bp.route("/boardings/<int:boarding_id>/approve", methods=["POST"])
@role_required(ROLE_FARMER, ROLE_ADMIN)
def approve_boarding_route(boarding_id):
    actor = get_current_actor()

    try:
        boarding = approve_boarding(actor, boarding_id)
        return jsonify({
            "message": "Boarding request approved successfully.",
            "boarding": serialize_boarding(boarding),
        }), 200

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409


@boardings_bp.route("/boardings/<int:boarding_id>/reject", methods=["POST"])
@role_required(ROLE_FARMER, ROLE_ADMIN)
def reject_boarding_route(boarding_id):
    actor = get_current_actor()
    payload = request.get_json(silent=True)

    if payload is None:
        if request.data:
            return jsonify({"error": "Request body must be valid JSON."}), 400
        rejection_reason = None
    else:
        if not isinstance(payload, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400

        unknown_fields = set(payload) - {"rejection_reason"}
        if unknown_fields:
            return jsonify({
                "error": f"Unknown fields: {', '.join(sorted(unknown_fields))}"
            }), 400

        rejection_reason = payload.get("rejection_reason")
        if rejection_reason is not None and not isinstance(rejection_reason, str):
            return jsonify({"error": "rejection_reason must be text."}), 400

    try:
        boarding = reject_boarding(
            actor,
            boarding_id,
            rejection_reason=rejection_reason,
        )
        return jsonify({
            "message": "Boarding request rejected successfully.",
            "boarding": serialize_boarding(boarding),
        }), 200

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409


@boardings_bp.route("/boardings/<int:boarding_id>/activate", methods=["POST"])
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def activate_boarding_route(boarding_id):
    actor = get_current_actor()

    try:
        boarding = activate_boarding(actor, boarding_id)
        return jsonify({
            "message": "Boarding activated successfully.",
            "boarding": serialize_boarding(boarding),
        }), 200

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409


@boardings_bp.route("/boardings/<int:boarding_id>/complete", methods=["POST"])
@role_required(ROLE_FARMER, ROLE_FARM_MANAGER, ROLE_ADMIN)
def complete_boarding_route(boarding_id):
    actor = get_current_actor()

    try:
        boarding = complete_boarding(actor, boarding_id)
        return jsonify({
            "message": "Boarding completed successfully.",
            "boarding": serialize_boarding(boarding),
        }), 200

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409


@boardings_bp.route("/boardings/<int:boarding_id>/cancel", methods=["POST"])
@role_required(ROLE_FARMER, ROLE_ADMIN)
def cancel_boarding_route(boarding_id):
    actor = get_current_actor()
    payload = request.get_json(silent=True)

    if payload is None:
        if request.data:
            return jsonify({"error": "Request body must be valid JSON."}), 400
        cancellation_reason = None
    else:
        if not isinstance(payload, dict):
            return jsonify({"error": "Request body must be a JSON object."}), 400

        unknown_fields = set(payload) - {"cancellation_reason"}
        if unknown_fields:
            return jsonify({
                "error": f"Unknown fields: {', '.join(sorted(unknown_fields))}"
            }), 400

        cancellation_reason = payload.get("cancellation_reason")
        if cancellation_reason is not None and not isinstance(cancellation_reason, str):
            return jsonify({"error": "cancellation_reason must be text."}), 400

    try:
        boarding = cancel_boarding(
            actor,
            boarding_id,
            cancellation_reason=cancellation_reason,
        )
        return jsonify({
            "message": "Boarding cancelled successfully.",
            "boarding": serialize_boarding(boarding),
        }), 200

    except BoardingNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except BoardingPermissionDeniedError as exc:
        return jsonify({"error": str(exc)}), 403
    except InvalidBoardingError as exc:
        return jsonify({"error": str(exc)}), 400
    except BoardingStateError as exc:
        return jsonify({"error": str(exc)}), 409
