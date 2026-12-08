"""Integration tests for active session management and immediate revocation (#202)."""

import pytest
from splent_framework.fixtures.fixtures import _reset_db

from app import db
from app.features.auth.models import User, UserSession
from app.features.auth.services import AuthenticationService

pytestmark = pytest.mark.integration

CHROME_WIN_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0 Safari/537.36"
FIREFOX_LINUX_UA = "Mozilla/5.0 (X11; Linux x86_64; rv:131.0) Gecko/20100101 Firefox/131.0"
SAFARI_MAC_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 Safari/605.1.15"


@pytest.fixture(autouse=True)
def _clean_db(test_app):
    """Reset the DB without holding an outer AppContext across multi-client requests."""
    with test_app.app_context():
        _reset_db()


def _signup_user(client, email="sessions@example.com", password="password123", name="Ada", surname="Lovelace"):
    return client.post(
        "/signup/",
        data={"email": email, "password": password, "name": name, "surname": surname},
        headers={"User-Agent": CHROME_WIN_UA, "X-Forwarded-For": "198.51.100.10"},
        follow_redirects=False,
    )


def _login_user(client, email, password, ua, ip, remember=True):
    data = {"email": email, "password": password}
    if remember:
        data["remember_me"] = "y"
    return client.post(
        "/login",
        data=data,
        headers={"User-Agent": ua, "X-Forwarded-For": ip},
        follow_redirects=False,
    )


def test_concurrent_sessions_are_recorded_and_listed(test_app):
    client_a = test_app.test_client()
    client_b = test_app.test_client()

    _signup_user(client_a, email="multi@example.com", password="password123")
    _login_user(client_b, "multi@example.com", "password123", FIREFOX_LINUX_UA, "203.0.113.25")

    with test_app.app_context():
        user = User.query.filter_by(email="multi@example.com").first()
        active_sessions = UserSession.query.filter_by(user_id=user.id, is_active=True).all()
        assert len(active_sessions) == 2

    resp_a = client_a.get("/profile/sessions")
    assert resp_a.status_code == 200
    body_a = resp_a.get_data(as_text=True)
    assert "Chrome on Windows" in body_a
    assert "Firefox on Linux" in body_a
    assert "198.51.100.10" in body_a
    assert "203.0.113.25" in body_a
    assert "Current session" in body_a

    resp_b = client_b.get("/profile/sessions")
    assert resp_b.status_code == 200
    assert "Current session" in resp_b.get_data(as_text=True)


def test_individual_revoke_immediately_invalidates_target_session(test_app):
    client_a = test_app.test_client()
    client_b = test_app.test_client()

    _signup_user(client_a, email="revoke-one@example.com", password="password123")
    _login_user(client_b, "revoke-one@example.com", "password123", FIREFOX_LINUX_UA, "203.0.113.50")

    with test_app.app_context():
        user = User.query.filter_by(email="revoke-one@example.com").first()
        session_b = (
            UserSession.query.filter_by(user_id=user.id, is_active=True)
            .filter(UserSession.ip_address == "203.0.113.50")
            .first()
        )
        assert session_b is not None
        session_b_id = session_b.id

    revoke_resp = client_a.post(f"/profile/sessions/{session_b_id}/revoke", follow_redirects=False)
    assert revoke_resp.status_code in (302, 303)

    # client_b must be rejected immediately on the next protected request.
    blocked = client_b.get("/profile/summary", follow_redirects=False)
    assert blocked.status_code in (302, 303)
    assert "/login" in blocked.headers["Location"]

    # client_a remains authenticated.
    assert client_a.get("/profile/sessions").status_code == 200


def test_revoking_own_current_session_logs_out(test_app):
    client_a = test_app.test_client()
    _signup_user(client_a, email="self-revoke@example.com", password="password123")

    with test_app.app_context():
        user = User.query.filter_by(email="self-revoke@example.com").first()
        own_session = UserSession.query.filter_by(user_id=user.id, is_active=True).first()
        own_id = own_session.id

    resp = client_a.post(f"/profile/sessions/{own_id}/revoke", follow_redirects=False)
    assert resp.status_code in (302, 303)
    assert "/login" in resp.headers["Location"]

    follow_up = client_a.get("/profile/sessions", follow_redirects=False)
    assert follow_up.status_code in (302, 303)
    assert "/login" in follow_up.headers["Location"]


def test_revoking_session_invalidates_remember_me_cookie_immediately(test_app):
    client_a = test_app.test_client()
    client_b = test_app.test_client()

    _signup_user(client_a, email="remember@example.com", password="password123")
    login_b = _login_user(
        client_b,
        "remember@example.com",
        "password123",
        FIREFOX_LINUX_UA,
        "203.0.113.77",
        remember=True,
    )
    assert login_b.status_code in (302, 303)
    assert client_b.get_cookie("remember_token") is not None

    # Simulate browser restart: drop session cookie, keep remember_token.
    client_b.delete_cookie("session")
    assert client_b.get("/profile/summary").status_code == 200

    with test_app.app_context():
        user = User.query.filter_by(email="remember@example.com").first()
        session_b = (
            UserSession.query.filter_by(user_id=user.id, is_active=True)
            .filter(UserSession.ip_address == "203.0.113.77")
            .first()
        )
        session_b_id = session_b.id

    # Revoke client_b from client_a, then clear client_b's session cookie again.
    client_a.post(f"/profile/sessions/{session_b_id}/revoke", follow_redirects=False)
    client_b.delete_cookie("session")

    # Revoked remember_token must NOT restore the session.
    rejected = client_b.get("/profile/summary", follow_redirects=False)
    assert rejected.status_code in (302, 303)
    assert "/login" in rejected.headers["Location"]


def test_revoke_other_sessions_closes_all_except_current(test_app):
    client_a = test_app.test_client()
    client_b = test_app.test_client()
    client_c = test_app.test_client()

    _signup_user(client_a, email="bulk@example.com", password="password123")
    _login_user(client_b, "bulk@example.com", "password123", FIREFOX_LINUX_UA, "203.0.113.10", remember=True)
    _login_user(client_c, "bulk@example.com", "password123", SAFARI_MAC_UA, "203.0.113.20", remember=True)

    resp = client_a.post("/profile/sessions/revoke-others", follow_redirects=False)
    assert resp.status_code in (302, 303)

    # client_a stays logged in.
    assert client_a.get("/profile/sessions").status_code == 200

    # client_b and client_c (even with remember_token) are rejected immediately.
    client_b.delete_cookie("session")
    client_c.delete_cookie("session")
    for other_client in (client_b, client_c):
        blocked = other_client.get("/profile/summary", follow_redirects=False)
        assert blocked.status_code in (302, 303)
        assert "/login" in blocked.headers["Location"]

    with test_app.app_context():
        user = User.query.filter_by(email="bulk@example.com").first()
        assert UserSession.query.filter_by(user_id=user.id, is_active=True).count() == 1


def test_password_change_revokes_other_sessions_and_remember_tokens(test_app):
    client_a = test_app.test_client()
    client_b = test_app.test_client()

    _signup_user(client_a, email="pwchange@example.com", password="oldpassword")
    _login_user(client_b, "pwchange@example.com", "oldpassword", FIREFOX_LINUX_UA, "203.0.113.88", remember=True)

    # Wrong current password is rejected and keeps other sessions active.
    bad_resp = client_a.post(
        "/profile/password",
        data={
            "current_password": "wrongpassword",
            "new_password": "newpassword123",
            "confirm_password": "newpassword123",
        },
    )
    assert bad_resp.status_code == 200
    assert "Current password is incorrect" in bad_resp.get_data(as_text=True)
    assert client_b.get("/profile/summary").status_code == 200

    # Valid password change revokes client_b (both session and remember_token) while keeping client_a.
    ok_resp = client_a.post(
        "/profile/password",
        data={
            "current_password": "oldpassword",
            "new_password": "newpassword123",
            "confirm_password": "newpassword123",
        },
        follow_redirects=False,
    )
    assert ok_resp.status_code in (302, 303)

    assert client_a.get("/profile/sessions").status_code == 200

    blocked_normal = client_b.get("/profile/summary", follow_redirects=False)
    assert blocked_normal.status_code in (302, 303)
    assert "/login" in blocked_normal.headers["Location"]

    client_b.delete_cookie("session")
    blocked_remember = client_b.get("/profile/summary", follow_redirects=False)
    assert blocked_remember.status_code in (302, 303)
    assert "/login" in blocked_remember.headers["Location"]


def test_cannot_revoke_another_users_session_idor(test_app):
    client_a = test_app.test_client()
    client_b = test_app.test_client()

    _signup_user(client_a, email="attacker@example.com", password="password123")
    _signup_user(client_b, email="victim@example.com", password="password123")

    with test_app.app_context():
        victim = User.query.filter_by(email="victim@example.com").first()
        victim_session = UserSession.query.filter_by(user_id=victim.id, is_active=True).first()
        victim_session_id = victim_session.id

    resp = client_a.post(f"/profile/sessions/{victim_session_id}/revoke", follow_redirects=False)
    assert resp.status_code == 404

    with test_app.app_context():
        refreshed = db.session.get(UserSession, victim_session_id)
        assert refreshed.is_active is True

    assert client_b.get("/profile/sessions").status_code == 200


def test_logout_revokes_session_and_remember_token(test_app):
    client = test_app.test_client()
    _signup_user(client, email="logout@example.com", password="password123")

    with test_app.app_context():
        user = User.query.filter_by(email="logout@example.com").first()
        assert UserSession.query.filter_by(user_id=user.id, is_active=True).count() == 1

    logout_resp = client.get("/logout", follow_redirects=False)
    assert logout_resp.status_code in (302, 303)

    with test_app.app_context():
        user = User.query.filter_by(email="logout@example.com").first()
        s = UserSession.query.filter_by(user_id=user.id).first()
        assert s.is_active is False
        assert s.revoked_at is not None

    assert client.get("/profile/sessions", follow_redirects=False).status_code in (302, 303)


def test_anonymous_requests_to_session_and_password_routes_redirect_to_login(test_client):
    for method, path in (
        ("get", "/profile/sessions"),
        ("post", "/profile/sessions/1/revoke"),
        ("post", "/profile/sessions/revoke-others"),
        ("get", "/profile/password"),
        ("post", "/profile/password"),
    ):
        resp = getattr(test_client, method)(path, follow_redirects=False)
        assert resp.status_code in (302, 303)
        assert "/login" in resp.headers["Location"]


def test_validate_and_load_user_rejects_legacy_id_without_token(test_app):
    with test_app.app_context():
        service = AuthenticationService()
        assert service.validate_and_load_user("1") is None
        assert service.validate_and_load_user("abc:token") is None
