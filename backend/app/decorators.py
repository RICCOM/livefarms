
from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.extensions import db
from app.models.user import User


# Supported platform roles
ROLE_FARMER = "farmer"
ROLE_FARM_MANAGER = "farm_manager"
ROLE_ADMIN = "admin"

VALID_ROLES = {
    ROLE_FARMER,
    ROLE_FARM_MANAGER,
    ROLE_ADMIN,
}


def role_required(*allowed_roles):
    """
    Restrict an endpoint to authenticated users
    with one of the specified roles.
    """

    if not allowed_roles:
        raise ValueError("At least one role must be specified.")

    unknown_roles = set(allowed_roles) - VALID_ROLES

    if unknown_roles:
        raise ValueError(
            f"Unknown roles: {', '.join(sorted(unknown_roles))}"
        )

    def decorator(view_function):

        @wraps(view_function)
        @jwt_required()
        def wrapper(*args, **kwargs):

            # Get the authenticated user's ID from the JWT
            user_id = get_jwt_identity()

            # Always retrieve the current user from the database
            try:
                user = db.session.get(User, int(user_id))
            except (TypeError, ValueError):
                user = None

            # Reject missing or inactive accounts
            if user is None or not user.is_active:
                return jsonify({
                    "error": "User account not found or inactive."
                }), 401

            # Check the current database role
            if user.role not in allowed_roles:
                return jsonify({
                    "error": "You do not have permission to access this resource."
                }), 403

            return view_function(*args, **kwargs)

        return wrapper

    return decorator
