from app.models.user import User


def test_password_is_stored_as_hash():
    user = User()

    user.set_password("SecureTestPassword123!")

    assert user.password_hash != "SecureTestPassword123!"
    assert user.password_hash is not None


def test_correct_password_is_verified():
    user = User()

    user.set_password("SecureTestPassword123!")

    assert user.check_password("SecureTestPassword123!") is True


def test_incorrect_password_is_rejected():
    user = User()

    user.set_password("SecureTestPassword123!")

    assert user.check_password("WrongPassword123!") is False


def test_password_hash_is_salted():
    user_one = User()
    user_two = User()

    user_one.set_password("SecureTestPassword123!")
    user_two.set_password("SecureTestPassword123!")

    assert user_one.password_hash != user_two.password_hash