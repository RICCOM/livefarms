
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User, Farm, FarmManagerAssignment


# Business-rule exceptions
class ResourceNotFoundError(Exception):
    pass


class PermissionDeniedError(Exception):
    pass


class InvalidManagerError(Exception):
    pass


class DuplicateAssignmentError(Exception):
    pass


class AssignmentNotActiveError(Exception):
    pass


def _can_manage_farm(actor, farm):
    """Check whether a user can manage assignments for a farm."""

    return (
        actor.is_active
        and (
            actor.role == "admin"
            or actor.id == farm.owner_id
        )
    )


def assign_farm_manager(actor, farm_id, manager_id):
    """
    Assign an active farm_manager user to a farm.

    Only an admin or the farm owner can create an assignment.
    """

    # 1. Find the farm
    farm = db.session.get(Farm, farm_id)

    if farm is None:
        raise ResourceNotFoundError("Farm not found.")

    # 2. Check authorization
    if not _can_manage_farm(actor, farm):
        raise PermissionDeniedError(
            "You are not authorized to manage this farm."
        )

    # 3. Find the proposed manager
    manager = db.session.get(User, manager_id)

    if manager is None or not manager.is_active:
        raise InvalidManagerError(
            "The selected manager does not exist or is inactive."
        )

    if manager.role != "farm_manager":
        raise InvalidManagerError(
            "The selected user does not have the farm_manager role."
        )

    # 4. Prevent duplicate active assignments
    existing_assignment = FarmManagerAssignment.query.filter_by(
        user_id=manager_id,
        farm_id=farm_id,
        status="active"
    ).first()

    if existing_assignment:
        raise DuplicateAssignmentError(
            "This manager is already assigned to this farm."
        )

    # 5. Create the assignment
    assignment = FarmManagerAssignment(
        user_id=manager_id,
        farm_id=farm_id,
        assigned_by_id=actor.id
    )

    try:
        db.session.add(assignment)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        raise DuplicateAssignmentError(
            "An active assignment already exists."
        )

    return assignment


def revoke_farm_manager_assignment(actor, assignment_id):
    """
    Revoke an active farm manager assignment.

    Only an admin or the farm owner can revoke it.
    The assignment record is retained for history.
    """

    # 1. Find the assignment
    assignment = db.session.get(
        FarmManagerAssignment,
        assignment_id
    )

    if assignment is None:
        raise ResourceNotFoundError(
            "Farm manager assignment not found."
        )

    # 2. Check authorization against the assigned farm
    farm = assignment.farm

    if not _can_manage_farm(actor, farm):
        raise PermissionDeniedError(
            "You are not authorized to manage this farm."
        )

    # 3. Ensure the assignment is currently active
    if assignment.status != "active":
        raise AssignmentNotActiveError(
            "This farm manager assignment is already revoked."
        )

    # 4. Revoke without deleting the record
    assignment.status = "revoked"
    assignment.revoked_at = datetime.now(timezone.utc)

    db.session.commit()

    return assignment

def get_farm_manager_assignments(actor, farm_id):
    """
    Retrieve active manager assignments for a farm.

    Admins and farm owners can see all active assignments.
    Farm managers can see only their own active assignment.
    """

    # 1. Find the farm
    farm = db.session.get(Farm, farm_id)

    if farm is None:
        raise ResourceNotFoundError("Farm not found.")

    # 2. Determine which assignments the actor can view
    if _can_manage_farm(actor, farm):
        return FarmManagerAssignment.query.filter_by(
            farm_id=farm_id,
            status="active"
        ).all()

    # 3. Allow farm managers to see only their own assignment
    if actor.is_active and actor.role == "farm_manager":
        return FarmManagerAssignment.query.filter_by(
            farm_id=farm_id,
            user_id=actor.id,
            status="active"
        ).all()

    # 4. Deny everyone else
    raise PermissionDeniedError(
        "You are not authorized to view managers for this farm."
    )
