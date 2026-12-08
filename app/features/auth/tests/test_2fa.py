"""Integration tests for TOTP two-factor authentication and recovery codes (#8 / WI-200)."""

import re

import pyotp
import pytest
from splent_framework.fixtures.fixtures import _reset_db

from app.features.auth.models import User, UserRecoveryCode
from app.features.auth.services import AuthenticationService

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def _clean_db(test_app):
    """Reset DB between tests without holding an outer AppContext across multi-request flows."""
    with test_app.app_context():
        _reset_db()


def _signup_and_login(client, email="totp@example.com", password="password123"):
    resp = client.post(
        "/signup/",
        data={"email": email, "password": password, "name": "Ada", "surname": "Lovelace"},
        follow_redirects=False,
    )
    assert resp.status_code in (302, 303)


def _extract_secret_from_setup_html(html: str) -> str:
    match = re.search(r'<code class="fs-5 user-select-all">([A-Z2-7]+)</code>', html)
    assert match is not None, "TOTP secret not found in 2FA setup page"
    return match.group(1)


def _extract_recovery_codes_from_html(html: str) -> list[str]:
    codes = re.findall(r"([A-Z2-9]{4}-[A-Z2-9]{4})", html)
    assert len(codes) == 8, f"Expected 8 recovery codes, got {codes}"
    return codes


def _enable_2fa_for_client(client, test_app, email="totp@example.com") -> tuple[str, list[str]]:
    get_resp = client.get("/profile/2fa")
    assert get_resp.status_code == 200
    html = get_resp.get_data(as_text=True)
    assert "data:image/png;base64," in html
    secret = _extract_secret_from_setup_html(html)

    code = pyotp.TOTP(secret).now()
    post_resp = client.post("/profile/2fa", data={"code": code}, follow_redirects=False)
    assert post_resp.status_code == 200
    post_html = post_resp.get_data(as_text=True)
    assert "Save Your Single-Use Recovery Codes" in post_html
    recovery_codes = _extract_recovery_codes_from_html(post_html)

    with test_app.app_context():
        user = User.query.filter_by(email=email).first()
        assert user.two_factor_enabled is True
        assert user.two_factor_secret == secret
        stored = UserRecoveryCode.query.filter_by(user_id=user.id).all()
        assert len(stored) == 8
        assert all(rc.code_hash != raw.replace("-", "") for rc, raw in zip(stored, recovery_codes))

    return secret, recovery_codes


def test_2fa_routes_require_auth_or_pending_login(test_client):
    assert test_client.get("/profile/2fa", follow_redirects=False).status_code in (302, 303)
    resp = test_client.get("/login/2fa", follow_redirects=False)
    assert resp.status_code in (302, 303)
    assert "/login" in resp.headers["Location"]


def test_enable_2fa_rejects_invalid_code_then_activates_with_valid_code(test_app):
    client = test_app.test_client()
    _signup_and_login(client)

    get_resp = client.get("/profile/2fa")
    secret = _extract_secret_from_setup_html(get_resp.get_data(as_text=True))
    valid_code = pyotp.TOTP(secret).now()
    wrong_code = "000000" if valid_code != "000000" else "111111"

    bad_resp = client.post("/profile/2fa", data={"code": wrong_code})
    assert bad_resp.status_code == 200
    assert "Invalid verification code" in bad_resp.get_data(as_text=True)

    with test_app.app_context():
        user = User.query.filter_by(email="totp@example.com").first()
        assert user.two_factor_enabled is False
        assert user.two_factor_secret is None

    _enable_2fa_for_client(client, test_app)


def test_login_blocks_access_until_valid_totp_and_respects_remember_me(test_app):
    client = test_app.test_client()
    _signup_and_login(client)
    secret, _ = _enable_2fa_for_client(client, test_app)
    client.get("/logout", follow_redirects=False)

    # Step 1: password accepted, redirected to /login/2fa, NOT authenticated yet.
    step1 = client.post(
        "/login",
        data={"email": "totp@example.com", "password": "password123", "remember_me": "y"},
        follow_redirects=False,
    )
    assert step1.status_code in (302, 303)
    assert "/login/2fa" in step1.headers["Location"]
    assert client.get_cookie("remember_token") is None

    # Protected route still blocks access before 2FA verification.
    protected = client.get("/profile/summary", follow_redirects=False)
    assert protected.status_code in (302, 303)
    assert "/login" in protected.headers["Location"]

    # Step 2: invalid TOTP code is rejected.
    valid_code = pyotp.TOTP(secret).now()
    wrong_code = "000000" if valid_code != "000000" else "111111"
    bad_2fa = client.post("/login/2fa", data={"code": wrong_code}, follow_redirects=False)
    assert bad_2fa.status_code == 200
    assert "Invalid authentication or recovery code" in bad_2fa.get_data(as_text=True)
    assert client.get("/profile/summary", follow_redirects=False).status_code in (302, 303)

    # Step 3: valid TOTP code completes login and issues remember_token.
    ok_2fa = client.post("/login/2fa", data={"code": valid_code}, follow_redirects=False)
    assert ok_2fa.status_code in (302, 303)
    assert client.get("/profile/summary").status_code == 200
    assert client.get_cookie("remember_token") is not None

    # Dropping the session cookie still keeps access via remember_token.
    client.delete_cookie("session")
    assert client.get("/profile/summary").status_code == 200


def test_login_without_remember_me_does_not_issue_remember_cookie(test_app):
    client = test_app.test_client()
    _signup_and_login(client, email="norem@example.com")
    secret, _ = _enable_2fa_for_client(client, test_app, email="norem@example.com")
    client.get("/logout", follow_redirects=False)

    step1 = client.post(
        "/login",
        data={"email": "norem@example.com", "password": "password123"},
        follow_redirects=False,
    )
    assert "/login/2fa" in step1.headers["Location"]

    ok_2fa = client.post("/login/2fa", data={"code": pyotp.TOTP(secret).now()}, follow_redirects=False)
    assert ok_2fa.status_code in (302, 303)
    assert client.get_cookie("remember_token") is None
    assert client.get("/profile/summary").status_code == 200


def test_recovery_code_logs_in_once_and_cannot_be_reused(test_app):
    client = test_app.test_client()
    _signup_and_login(client, email="rescue@example.com")
    _, recovery_codes = _enable_2fa_for_client(client, test_app, email="rescue@example.com")
    first_code = recovery_codes[0]

    # First login with recovery code (lowercase without hyphen also accepted).
    client.get("/logout", follow_redirects=False)
    client.post(
        "/login",
        data={"email": "rescue@example.com", "password": "password123"},
        follow_redirects=False,
    )
    ok_resp = client.post(
        "/login/2fa",
        data={"code": first_code.lower().replace("-", "")},
        follow_redirects=False,
    )
    assert ok_resp.status_code in (302, 303)
    assert client.get("/profile/summary").status_code == 200

    with test_app.app_context():
        user = User.query.filter_by(email="rescue@example.com").first()
        unused = UserRecoveryCode.query.filter(
            UserRecoveryCode.user_id == user.id,
            UserRecoveryCode.used_at.is_(None),
        ).count()
        assert unused == 7

    # Second attempt reusing the same recovery code must fail.
    client.get("/logout", follow_redirects=False)
    client.post(
        "/login",
        data={"email": "rescue@example.com", "password": "password123"},
        follow_redirects=False,
    )
    replay_resp = client.post("/login/2fa", data={"code": first_code}, follow_redirects=False)
    assert replay_resp.status_code == 200
    assert "Invalid authentication or recovery code" in replay_resp.get_data(as_text=True)
    assert client.get("/profile/summary", follow_redirects=False).status_code in (302, 303)


def test_disable_2fa_requires_valid_totp_and_purges_recovery_codes(test_app):
    client = test_app.test_client()
    _signup_and_login(client, email="disable@example.com")
    secret, _ = _enable_2fa_for_client(client, test_app, email="disable@example.com")

    valid_code = pyotp.TOTP(secret).now()
    wrong_code = "000000" if valid_code != "000000" else "111111"

    bad_disable = client.post("/profile/2fa", data={"code": wrong_code})
    assert bad_disable.status_code == 200
    assert "Invalid verification code" in bad_disable.get_data(as_text=True)

    with test_app.app_context():
        user = User.query.filter_by(email="disable@example.com").first()
        assert user.two_factor_enabled is True

    ok_disable = client.post("/profile/2fa", data={"code": valid_code}, follow_redirects=False)
    assert ok_disable.status_code in (302, 303)

    with test_app.app_context():
        user = User.query.filter_by(email="disable@example.com").first()
        assert user.two_factor_enabled is False
        assert user.two_factor_secret is None
        assert UserRecoveryCode.query.filter_by(user_id=user.id).count() == 0

    # Subsequent login skips /login/2fa.
    client.get("/logout", follow_redirects=False)
    direct = client.post(
        "/login",
        data={"email": "disable@example.com", "password": "password123"},
        follow_redirects=False,
    )
    assert direct.status_code in (302, 303)
    assert "/login/2fa" not in direct.headers["Location"]
    assert client.get("/profile/summary").status_code == 200


def test_service_login_refuses_bypass_when_2fa_enabled(test_app):
    client = test_app.test_client()
    _signup_and_login(client, email="service@example.com")
    _enable_2fa_for_client(client, test_app, email="service@example.com")

    with test_app.test_request_context():
        service = AuthenticationService()
        assert service.login("service@example.com", "password123") is False
