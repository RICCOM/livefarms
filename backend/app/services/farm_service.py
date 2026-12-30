
from app.models import Farm, FarmManagerAssignment

from app.extensions import db

class FarmNotFoundError(Exception):
    pass


class FarmAccessDeniedError(Exception):
    pass


def get_assigned_farms(manager):
    """
    Retrieve farms actively assigned to a farm manager.
    """

    if manager is None or not manager.is_active:
        raise FarmAccessDeniedError(
            "Your account is inactive or unavailable."
        )

    if manager.role != "farm_manager":
        raise FarmAccessDeniedError(
            "Only farm managers can access assigned farms."
        )

    assignments = (
        FarmManagerAssignment.query
        .filter_by(
            user_id=manager.id,
            status="active"
        )
        .all()
    )

    return [
        assignment.farm
        for assignment in assignments
        if assignment.farm is not None
    ]
def discover_hosting_farms(actor):
    """
    Return active farms with available hosting capacity.

    Discovery is available to active farmer accounts.
    It does not grant access to private farm-management details.
    """

    if actor is None or not actor.is_active:
        raise FarmAccessDeniedError(
            "Your account is inactive or unavailable."
        )

    if actor.role != "farmer":
        raise FarmAccessDeniedError(
            "Only farmers can discover hosting farms."
        )

    return (
        Farm.query
        .filter(
            Farm.status == "active",
            Farm.available_capacity > 0,
        )
        .order_by(
            Farm.county.asc(),
            Farm.name.asc(),
        )
        .all()
    )

def get_farm_details(user, farm_id):
    """
    Retrieve farm details for an owner, assigned manager,
    or administrator.
    """

    if user is None or not user.is_active:
        raise FarmAccessDeniedError(
            "Your account is inactive or unavailable."
        )

    farm = db.session.get(Farm, farm_id)

    if farm is None:
        raise FarmNotFoundError("Farm not found.")

    # Administrators can view farms.
    if user.role == "admin":
        return farm

    # Farm owners can view their own farms.
    if user.role == "farmer" and farm.owner_id == user.id:
        return farm

    # Farm managers require an active assignment.
    if user.role == "farm_manager":
        assignment = FarmManagerAssignment.query.filter_by(
            user_id=user.id,
            farm_id=farm.id,
            status="active"
        ).first()

        if assignment:
            return farm

    raise FarmAccessDeniedError(
        "You are not authorized to view this farm."
    )
