"""Route tests for registration, login, logout, and the index redirect."""
import pytest
from werkzeug.security import check_password_hash

from models import User


class TestIndex:
    def test_anonymous_visitor_is_sent_to_login(self, client):
        response = client.get("/")
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/login")

    def test_logged_in_user_is_sent_to_dashboard(self, auth):
        response = auth.get("/")
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/dashboard")


class TestSignup:
    def test_form_is_displayed(self, client):
        response = client.get("/signup")
        assert response.status_code == 200
        assert b"password" in response.data.lower()

    def test_valid_signup_creates_user_with_hashed_password(self, client, data, flashed):
        response = client.post(
            "/signup",
            data={"username": "carol", "email": "carol@example.com", "password": "Secret123"},
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/login")
        assert "Registration successful! Please login." in flashed(client)

        [row] = data.all(User, username="carol")
        assert row["email"] == "carol@example.com"
        assert row["password_hash"] != "Secret123"
        assert check_password_hash(row["password_hash"], "Secret123")

    @pytest.mark.parametrize(
        "password, expected_message",
        [
            pytest.param("short1", "at least 8 characters", id="too-short"),
            pytest.param("abcdefgh", "at least one number", id="no-digit"),
            pytest.param("12345678", "at least one letter", id="no-letter"),
        ],
    )
    def test_weak_password_is_rejected(self, client, data, flashed, password, expected_message):
        response = client.post(
            "/signup",
            data={"username": "dave", "email": "dave@example.com", "password": password},
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/signup")
        assert any(expected_message in message for message in flashed(client))
        assert data.count(User) == 0

    def test_duplicate_username_is_rejected(self, client, data, user, flashed):
        client.post(
            "/signup",
            data={"username": user.username, "email": "new@example.com", "password": "Secret123"},
        )
        assert "Username already exists" in flashed(client)
        assert data.count(User) == 1

    def test_duplicate_email_is_rejected(self, client, data, user, flashed):
        client.post(
            "/signup",
            data={"username": "someone_else", "email": user.email, "password": "Secret123"},
        )
        assert "Email already registered" in flashed(client)
        assert data.count(User) == 1

    def test_missing_form_field_returns_bad_request(self, client):
        assert client.post("/signup", data={"username": "only-name"}).status_code == 400

    def test_new_user_can_log_in_straight_after_signup(self, client):
        client.post(
            "/signup",
            data={"username": "erin", "email": "erin@example.com", "password": "Secret123"},
        )
        response = client.post("/login", data={"username": "erin", "password": "Secret123"})
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/dashboard")


class TestLogin:
    def test_form_is_displayed(self, client):
        assert client.get("/login").status_code == 200

    def test_valid_credentials_redirect_to_dashboard(self, client, user):
        response = client.post(
            "/login", data={"username": user.username, "password": user.password}
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/dashboard")

    def test_session_grants_access_to_protected_page(self, auth):
        assert auth.get("/dashboard").status_code == 200

    @pytest.mark.parametrize(
        "username, password",
        [
            pytest.param("alice", "WrongPass1", id="wrong-password"),
            pytest.param("alice", "passw0rd1", id="password-is-case-sensitive"),
            pytest.param("nobody", "Passw0rd1", id="unknown-user"),
            pytest.param("", "", id="empty-credentials"),
        ],
    )
    def test_invalid_credentials_show_error_and_do_not_log_in(
        self, client, user, username, password
    ):
        response = client.post("/login", data={"username": username, "password": password})
        assert response.status_code == 200
        assert b"Invalid username or password" in response.data
        assert client.get("/dashboard").status_code == 302

    def test_missing_form_field_returns_bad_request(self, client):
        assert client.post("/login", data={"username": "alice"}).status_code == 400


class TestLogout:
    def test_logout_ends_the_session(self, auth):
        response = auth.get("/logout")
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/login")
        assert auth.get("/dashboard").status_code == 302

    def test_logout_requires_login(self, client):
        response = client.get("/logout")
        assert response.status_code == 302
        assert "/login" in response.headers["Location"]
