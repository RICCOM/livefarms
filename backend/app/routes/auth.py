
from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError
from email_validator import validate_email, EmailNotValidError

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
def test_invalid_email_is_rejected(client, registration_data):
    registration_data["email"] = "invalid-email"

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    assert response.status_code == 400
    assert response.json["error"] == "Please provide a valid email address."


def test_password_exceeding_maximum_length_is_rejected(
    client, registration_data
):
    registration_data["password"] = "A" * 129

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    assert response.status_code == 400
    assert response.json["error"] == "Password cannot exceed 128 characters."
