"""Unit tests for the auth feature — pure logic, no Flask app, no DB."""

import pyotp
import pytest

from app.features.auth.models import User, UserRecoveryCode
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


def test_recovery_code_hashing_verifies_and_rejects():
    record = UserRecoveryCode(user_id=1)
    record.set_code("AB12CD34")
    assert record.code_hash != "AB12CD34"
    assert record.check_code("AB12CD34") is True
    assert record.check_code("WRONG999") is False


def test_totp_qr_and_verification_helpers():
    service = AuthenticationService()
    secret = service.generate_totp_secret()
    uri, data_uri = service.build_totp_qr_data_uri("alice@example.com", secret)

    assert uri.startswith("otpauth://totp/Film-Hub:alice%40example.com")
    assert f"secret={secret}" in uri
    assert data_uri.startswith("data:image/png;base64,")

    valid_code = pyotp.TOTP(secret).now()
    assert service.verify_totp_code(secret, valid_code) is True
    assert service.verify_totp_code(secret, "000000" if valid_code != "000000" else "111111") is False
    assert service.verify_totp_code(secret, "12345") is False
    assert service.verify_totp_code(secret, "abcdef") is False
    assert service.verify_totp_code(None, valid_code) is False


def test_normalize_recovery_code_handles_dashes_spaces_and_case():
    assert AuthenticationService._normalize_recovery_code(" ab12-cd34 ") == "AB12CD34"
    assert AuthenticationService._normalize_recovery_code(None) == ""
