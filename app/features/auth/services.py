import base64
import io
import os
import secrets
from datetime import datetime, timezone

import pyotp
import qrcode
from flask_login import current_user, login_user
from splent_framework.configuration.configuration import uploads_folder_name
from splent_framework.services.BaseService import BaseService

from app.features.auth.models import User, UserRecoveryCode
from app.features.auth.repositories import UserRecoveryCodeRepository, UserRepository
from app.features.profile.models import UserProfile
from app.features.profile.repositories import UserProfileRepository

TOTP_ISSUER = "Film-Hub"
RECOVERY_CODE_COUNT = 8
RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class AuthenticationService(BaseService):
    def __init__(self):
        super().__init__(UserRepository())
        self.user_profile_repository = UserProfileRepository()
        self.recovery_code_repository = UserRecoveryCodeRepository()

    def authenticate_credentials(self, email: str, password: str) -> User | None:
        """Validate email/password credentials without starting a session."""
        user = self.repository.get_by_email(email)
        if user is not None and user.check_password(password):
            return user
        return None

    def login(self, email, password, remember=True):
        """Authenticate a user without 2FA enabled and start their session."""
        user = self.authenticate_credentials(email, password)
        if user is not None and not user.two_factor_enabled:
            login_user(user, remember=remember)
            return True
        return False

    def generate_totp_secret(self) -> str:
        """Generate a random RFC 6238 base32 TOTP secret."""
        return pyotp.random_base32()

    def build_totp_qr_data_uri(self, email: str, secret: str) -> tuple[str, str]:
        """Return ``(otpauth_uri, png_data_uri)`` for authenticator app enrollment."""
        provisioning_uri = pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=TOTP_ISSUER)
        qr_img = qrcode.make(provisioning_uri)
        buffer = io.BytesIO()
        qr_img.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return provisioning_uri, f"data:image/png;base64,{encoded}"

    def verify_totp_code(self, secret: str | None, code: str | None) -> bool:
        """Verify a 6-digit TOTP code against *secret* with +/-1 step tolerance."""
        if not secret or not code:
            return False
        clean_code = code.strip().replace(" ", "")
        if not clean_code.isdigit() or len(clean_code) != 6:
            return False
        return bool(pyotp.TOTP(secret).verify(clean_code, valid_window=1))

    @staticmethod
    def _normalize_recovery_code(raw_code: str | None) -> str:
        if not raw_code:
            return ""
        return raw_code.strip().replace("-", "").replace(" ", "").upper()

    def generate_recovery_codes_for_user(self, user: User, count: int = RECOVERY_CODE_COUNT) -> list[str]:
        """Replace user's recovery codes with *count* freshly hashed single-use codes."""
        self.recovery_code_repository.delete_for_user(user.id)
        plaintext_codes: list[str] = []
        for _ in range(count):
            raw = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(8))
            formatted = f"{raw[:4]}-{raw[4:]}"
            plaintext_codes.append(formatted)
            record = UserRecoveryCode(user_id=user.id)
            record.set_code(raw)
            self.repository.session.add(record)
        self.repository.session.commit()
        return plaintext_codes

    def enable_two_factor(self, user: User, secret: str | None, code: str | None) -> tuple[bool, list[str], str | None]:
        """Confirm initial TOTP code, persist secret, and generate recovery codes."""
        if not secret:
            return False, [], "Two-factor setup session expired. Please try again."
        if not self.verify_totp_code(secret, code):
            return False, [], "Invalid verification code. Enter the current 6-digit code from your app."

        user.two_factor_secret = secret
        user.two_factor_enabled = True
        self.repository.session.commit()
        recovery_codes = self.generate_recovery_codes_for_user(user)
        return True, recovery_codes, None

    def disable_two_factor(self, user: User, code: str | None) -> tuple[bool, str | None]:
        """Disable 2FA after verifying a current TOTP code and purge recovery codes."""
        if not user.two_factor_enabled:
            return False, "Two-factor authentication is not currently enabled."
        if not self.verify_totp_code(user.two_factor_secret, code):
            return False, "Invalid verification code. A valid 6-digit code is required to disable 2FA."

        user.two_factor_enabled = False
        user.two_factor_secret = None
        self.recovery_code_repository.delete_for_user(user.id)
        self.repository.session.commit()
        return True, None

    def _consume_recovery_code(self, user_id: int, raw_code: str | None) -> tuple[bool, int]:
        normalized = self._normalize_recovery_code(raw_code)
        if not normalized:
            return False, 0

        unused = self.recovery_code_repository.get_unused_for_user(user_id)
        for index, record in enumerate(unused):
            if record.check_code(normalized):
                record.used_at = datetime.now(timezone.utc)
                self.repository.session.commit()
                remaining = len(unused) - 1
                return True, remaining
        return False, len(unused)

    def complete_two_factor_login(
        self,
        user: User,
        code: str | None,
        remember: bool = False,
    ) -> tuple[bool, bool, int, str | None]:
        """Verify TOTP or single-use recovery code and complete Flask-Login."""
        if not user.two_factor_enabled:
            return False, False, 0, "Two-factor authentication is not enabled for this account."

        if self.verify_totp_code(user.two_factor_secret, code):
            login_user(user, remember=remember)
            remaining = self.get_remaining_recovery_codes_count(user.id)
            return True, False, remaining, None

        used, remaining = self._consume_recovery_code(user.id, code)
        if used:
            login_user(user, remember=remember)
            return True, True, remaining, None

        return False, False, 0, "Invalid authentication or recovery code."

    def get_remaining_recovery_codes_count(self, user_id: int) -> int:
        return self.recovery_code_repository.count_unused_for_user(user_id)

    def is_email_available(self, email: str) -> bool:
        return self.repository.get_by_email(email) is None

    def create_with_profile(self, **kwargs):
        try:
            email = kwargs.pop("email", None)
            password = kwargs.pop("password", None)
            name = kwargs.pop("name", None)
            surname = kwargs.pop("surname", None)

            if not email:
                raise ValueError("Email is required.")
            if not password:
                raise ValueError("Password is required.")
            if not name:
                raise ValueError("Name is required.")
            if not surname:
                raise ValueError("Surname is required.")

            user_data = {"email": email, "password": password}

            profile_data = {
                "name": name,
                "surname": surname,
            }

            user = self.create(commit=False, **user_data)
            profile_data["user_id"] = user.id
            self.user_profile_repository.create(**profile_data)
            self.repository.session.commit()
        except Exception as exc:
            self.repository.session.rollback()
            raise exc
        return user

    def get_authenticated_user(self) -> User | None:
        if current_user.is_authenticated:
            return current_user
        return None

    def get_authenticated_user_profile(self) -> UserProfile | None:
        if current_user.is_authenticated:
            return current_user.profile
        return None

    def temp_folder_by_user(self, user: User) -> str:
        return os.path.join(uploads_folder_name(), "temp", str(user.id))

    def get_all_users(self):
        return self.repository.get_all_ordered()

    def update_role(self, user: User, role: str) -> User:
        user.role = role
        self.repository.session.commit()
        return user
