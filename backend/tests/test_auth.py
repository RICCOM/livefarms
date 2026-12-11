import pytest

from app import create_app, db
from app.models import User


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


@pytest.fixture
def app():
    app = create_app(TestConfig)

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
