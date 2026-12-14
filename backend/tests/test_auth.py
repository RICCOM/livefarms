from flask import jsonify

from app.decorators import role_required
import pytest

from app import create_app, db
from app.models import User


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    JWT_SECRET_KEY = "test-jwt-secret-for-testing-only"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


@pytest.fixture
def app():
    app = create_app(TestConfig)

    # Test-only endpoint for farmers
    @app.get("/test/rbac/farmer")
    @role_required("farmer")
    def farmer_resource():
        return jsonify({"message": "Farmer access granted."}), 200

    # Test-only endpoint for farm managers
    @app.get("/test/rbac/farm-manager")
    @role_required("farm_manager")
    def farm_manager_resource():
        return jsonify({"message": "Farm manager access granted."}), 200

    # Test-only endpoint for administrators
    @app.get("/test/rbac/admin")
    @role_required("admin")
    def admin_resource():
        return jsonify({"message": "Admin access granted."}), 200

    with app.app_context():
        db.create_all()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def registration_data():
    return {
        "first_name": "Eric",
        "last_name": "Munjuri",
        "email": "eric@example.com",
        "phone_number": "+254712345678",
        "password": "SecureTestPassword123!"
    }


def test_successful_registration(client, registration_data):
    response = client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    assert response.status_code == 201
    assert response.json["message"] == "User registered successfully."

    assert response.json["user"]["email"] == "eric@example.com"

    assert "password" not in response.json["user"]
    assert "password_hash" not in response.json["user"]


def test_registered_user_password_is_hashed(
    app, client, registration_data
):
    client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    with app.app_context():
        user = User.query.filter_by(
            email="eric@example.com"
        ).first()

        assert user is not None
        assert user.password_hash != registration_data["password"]
        assert user.check_password(registration_data["password"])


def test_duplicate_email_is_rejected(client, registration_data):
    client.post("/api/v1/auth/register", json=registration_data)

    registration_data["phone_number"] = "+254722222222"

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    assert response.status_code == 409


def test_duplicate_phone_number_is_rejected(
    client, registration_data
):
    client.post("/api/v1/auth/register", json=registration_data)

    registration_data["email"] = "another@example.com"

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    assert response.status_code == 409


def test_missing_required_field_is_rejected(
    client, registration_data
):
    registration_data.pop("first_name")

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    assert response.status_code == 400


def test_short_password_is_rejected(client, registration_data):
    registration_data["password"] = "short"

    response = client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    assert response.status_code == 400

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

def test_successful_login_returns_access_token(
    client, registration_data
):
    client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": registration_data["email"],
            "password": registration_data["password"]
        }
    )

    assert response.status_code == 200
    assert response.json["message"] == "Login successful."
    assert response.json["token_type"] == "Bearer"
    assert response.json["expires_in"] == 1800
    assert isinstance(response.json["access_token"], str)
    assert response.json["user"]["email"] == registration_data["email"]
    assert "password_hash" not in response.json["user"]


def test_login_rejects_incorrect_password(
    client, registration_data
):
    client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": registration_data["email"],
            "password": "WrongPassword123!"
        }
    )

    assert response.status_code == 401
    assert response.json["error"] == "Invalid email or password."


def test_login_rejects_unknown_email(client):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "SecureTestPassword123!"
        }
    )

    assert response.status_code == 401
    assert response.json["error"] == "Invalid email or password."


def test_inactive_user_cannot_login(
    app, client, registration_data
):
    client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    with app.app_context():
        user = User.query.filter_by(
            email=registration_data["email"]
        ).first()

        user.is_active = False
        db.session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": registration_data["email"],
            "password": registration_data["password"]
        }
    )

    assert response.status_code == 401
    assert response.json["error"] == "Invalid email or password."


def test_profile_endpoint_rejects_missing_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_profile_endpoint_accepts_valid_token(
    client, registration_data
):
    client.post(
        "/api/v1/auth/register",
        json=registration_data
    )

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": registration_data["email"],
            "password": registration_data["password"]
        }
    )

    access_token = login_response.json["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}"
        }
    )

    assert response.status_code == 200
    assert response.json["user"]["email"] == registration_data["email"]
    assert response.json["user"]["first_name"] == registration_data["first_name"]


def test_profile_endpoint_rejects_invalid_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 422

def create_authenticated_user(app, client, role):
    """Create a test user and return a valid JWT."""

    with app.app_context():
        user = User(
            first_name="Test",
            last_name="User",
            email=f"{role}@example.com",
            phone_number={
                "farmer": "+254700000001",
                "farm_manager": "+254700000002",
                "admin": "+254700000003"
            }[role],
            role=role
        )

        user.set_password("SecureTestPassword123!")

        db.session.add(user)
        db.session.commit()

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": f"{role}@example.com",
            "password": "SecureTestPassword123!"
        }
    )

    assert login_response.status_code == 200

    return login_response.json["access_token"]


@pytest.mark.parametrize(
    "user_role, endpoint, expected_status",
    [
        ("farmer", "/test/rbac/farmer", 200),
        ("farmer", "/test/rbac/farm-manager", 403),
        ("farmer", "/test/rbac/admin", 403),

        ("farm_manager", "/test/rbac/farmer", 403),
        ("farm_manager", "/test/rbac/farm-manager", 200),
        ("farm_manager", "/test/rbac/admin", 403),

        ("admin", "/test/rbac/farmer", 403),
        ("admin", "/test/rbac/farm-manager", 403),
        ("admin", "/test/rbac/admin", 200),
    ]
)
def test_role_permissions(
    app, client, user_role, endpoint, expected_status
):
    token = create_authenticated_user(
        app, client, user_role
    )

    response = client.get(
        endpoint,
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == expected_status


def test_role_change_takes_effect_without_new_token(app, client):
    token = create_authenticated_user(app, client, "farmer")

    # Change the user's role directly in the database
    with app.app_context():
        user = User.query.filter_by(
            email="farmer@example.com"
        ).first()

        user.role = "admin"
        db.session.commit()

    headers = {"Authorization": f"Bearer {token}"}

    # The existing token now has admin permissions
    admin_response = client.get(
        "/test/rbac/admin",
        headers=headers
    )

    assert admin_response.status_code == 200

    # The existing token no longer has farmer permissions
    farmer_response = client.get(
        "/test/rbac/farmer",
        headers=headers
    )

    assert farmer_response.status_code == 403


def test_inactive_user_cannot_access_protected_endpoint(app, client):
    token = create_authenticated_user(app, client, "farmer")

    with app.app_context():
        user = User.query.filter_by(
            email="farmer@example.com"
        ).first()

        user.is_active = False
        db.session.commit()

    response = client.get(
        "/test/rbac/farmer",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401


def test_deleted_user_cannot_access_protected_endpoint(app, client):
    token = create_authenticated_user(app, client, "farmer")

    with app.app_context():
        user = User.query.filter_by(
            email="farmer@example.com"
        ).first()

        db.session.delete(user)
        db.session.commit()

    response = client.get(
        "/test/rbac/farmer",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401
