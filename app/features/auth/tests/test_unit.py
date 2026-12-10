"""Unit tests for the auth feature — pure logic, no Flask app, no DB."""

import pyotp
import pytest

from app.features.auth.models import User, UserRecoveryCode, UserSession
from app.features.auth.services import AuthenticationService

pytestmark = pytest.mark.unit


def test_set_password_hashes_value():
    user = User(email="alice@example.com")
    user.set_password("secret")
    assert user.password != "secret"
    assert user.check_password("secret") is True


def test_check_password_rejects_wrong_value():
    user = User(email="alice@example.com")
    user.set_password("secret")
    assert user.check_password("nope") is False


def test_user_get_id_encodes_active_session_token():
    user = User(id=7, email="alice@example.com")
    assert user.get_id() == "7"
    user._active_session_token = "tok_abc"
    assert user.get_id() == "7:tok_abc"


@pytest.mark.parametrize(
    ("ua", "expected_summary"),
    [
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36",
            "Chrome on Windows",
        ),
        (
            "Mozilla/5.0 (X11; Linux x86_64; rv:131.0) Gecko/20100101 Firefox/131.0",
            "Firefox on Linux",
        ),
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 Version/17.0 Safari/605.1.15",
            "Safari on macOS",
        ),
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0 Safari/537.36 Edg/130.0.0.0",
            "Edge on Windows",
        ),
        (
            "Mozilla/5.0 (Linux; Android 14; Pixel 8) Chrome/130.0.0.0 Mobile Safari/537.36",
            "Chrome on Android",
        ),
        (None, "Unknown device"),
    ],
)
def test_user_session_device_summary(ua, expected_summary):
    session_obj = UserSession(user_id=1, session_token="tok", user_agent=ua)
    assert session_obj.device_summary == expected_summary


def test_recovery_code_hashing_verifies_and_rejects():
    record = UserRecoveryCode(user_id=1)
    record.set_code("AB12CD34")
    assert record.code_hash != "AB12CD34"
    assert record.check_code("AB12CD34") is True
    assert record.check_code("WRONG999") is False


def test_totp_qr_generation_contains_issuer_and_png_data_uri():
    service = AuthenticationService()
    secret = service.generate_totp_secret()
    uri, data_uri = service.build_totp_qr_data_uri("alice@example.com", secret)

    assert uri.startswith("otpauth://totp/Film-Hub:alice%40example.com")
    assert f"secret={secret}" in uri
    assert data_uri.startswith("data:image/png;base64,")

    valid_code = pyotp.TOTP(secret).now()
    wrong_code = "000000" if valid_code != "000000" else "111111"
    assert service.verify_totp_code(secret, valid_code) is True
    assert service.verify_totp_code(secret, f" {valid_code[:3]} {valid_code[3:]} ") is True
    assert service.verify_totp_code(secret, wrong_code) is False


@pytest.mark.parametrize(
    ("secret_override", "code"),
    [
        (False, None),
        (False, ""),
        (False, "12345"),
        (False, "1234567"),
        (False, "abcdef"),
        (True, "123456"),
    ],
    ids=[
        "none-code",
        "empty-code",
        "too-short-5-digits",
        "too-long-7-digits",
        "non-numeric-6-chars",
        "missing-secret",
    ],
)
def test_verify_totp_code_rejects_boundary_and_malformed_inputs(secret_override, code):
    service = AuthenticationService()
    secret = None if secret_override else service.generate_totp_secret()
    assert service.verify_totp_code(secret, code) is False


@pytest.mark.parametrize(
    ("raw_code", "expected"),
    [
        (" ab12-cd34 ", "AB12CD34"),
        ("ab 12 cd 34", "AB12CD34"),
        ("", ""),
        (None, ""),
    ],
    ids=["trimmed-hyphen", "spaces-lowercase", "empty", "none"],
)
def test_normalize_recovery_code_handles_dashes_spaces_and_case(raw_code, expected):
    assert AuthenticationService._normalize_recovery_code(raw_code) == expected
