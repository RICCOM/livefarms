from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError
from email_validator import validate_email, EmailNotValidError
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity
)

from app.extensions import db
from app.models.user import User


auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register")
def register_user():

    # 1. Read JSON request
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON request body is required."
        }), 400

    # 2. Check required fields
    required_fields = [
        "first_name",
        "last_name",
        "email",
        "phone_number",
        "password"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "error": f"{field} is required."
            }), 400

        if not isinstance(data[field], str):
            return jsonify({
                "error": f"{field} must be a string."
            }), 400

        if not data[field].strip():
            return jsonify({
                "error": f"{field} cannot be empty."
            }), 400

    # 3. Clean and normalize input
    first_name = data["first_name"].strip()
    last_name = data["last_name"].strip()
    email = data["email"].strip().lower()
    phone_number = data["phone_number"].strip()
    password = data["password"]

    # 4. Validate input
    if len(first_name) > 100 or len(last_name) > 100:
        return jsonify({
            "error": "Names cannot exceed 100 characters."
        }), 400

    if len(email) > 255:
        return jsonify({
            "error": "Email address cannot exceed 255 characters."
        }), 400

    try:
        email = validate_email(
            email,
            check_deliverability=False
        ).normalized.lower()

    except EmailNotValidError:
        return jsonify({
            "error": "Please provide a valid email address."
        }), 400

    if len(password) < 12:
        return jsonify({
            "error": "Password must contain at least 12 characters."
        }), 400

    if len(password) > 128:
        return jsonify({
            "error": "Password cannot exceed 128 characters."
        }), 400

    if not 7 <= len(phone_number) <= 30:
        return jsonify({
            "error": "Phone number must contain between 7 and 30 characters."
        }), 400

    # 5. Check for existing accounts
    if User.query.filter_by(email=email).first():
        return jsonify({
            "error": "An account with this email already exists."
        }), 409

    if User.query.filter_by(phone_number=phone_number).first():
        return jsonify({
            "error": "An account with this phone number already exists."
        }), 409

    # 6. Create user and hash password
    user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone_number=phone_number
    )

    user.set_password(password)

    # 7. Save user
    try:
        db.session.add(user)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "error": "An account with this email or phone number already exists."
        }), 409

    # 8. Return safe response
    return jsonify({
        "message": "User registered successfully.",
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone_number": user.phone_number,
            "role": user.role
        }
    }), 201
@auth_bp.post("/login")
def login_user():

    # 1. Read JSON request
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON request body is required."
        }), 400

    # 2. Validate required fields
    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "error": "Email is required."
        }), 400

    if not isinstance(password, str) or not password:
        return jsonify({
            "error": "Password is required."
        }), 400

    # 3. Normalize email
    email = email.strip().lower()

    try:
        email = validate_email(
            email,
            check_deliverability=False
        ).normalized.lower()

    except EmailNotValidError:
        return jsonify({
            "error": "Invalid email or password."
        }), 401

    # 4. Find user
    user = User.query.filter_by(email=email).first()

    # 5. Verify credentials and account status
    if (
        user is None
        or not user.is_active
        or not user.check_password(password)
    ):
        return jsonify({
            "error": "Invalid email or password."
        }), 401

    # 6. Generate JWT access token
    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={
            "role": user.role
        }
    )

    # 7. Return response
    return jsonify({
        "message": "Login successful.",
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": 1800,
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "role": user.role
        }
    }), 200

@auth_bp.get("/me")
@jwt_required()
def get_current_user():

    # 1. Get the user ID from the JWT
    user_id = get_jwt_identity()

    # 2. Find the user in the database
    user = db.session.get(User, int(user_id))

    # 3. Check whether the account still exists and is active
    if user is None or not user.is_active:
        return jsonify({
            "error": "User account not found or inactive."
        }), 401

    # 4. Return the authenticated user's profile
    return jsonify({
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone_number": user.phone_number,
            "role": user.role
        }
    }), 200
