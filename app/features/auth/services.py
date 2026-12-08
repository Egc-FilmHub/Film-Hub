import base64
import io
import os
import secrets
from datetime import datetime, timedelta, timezone

import pyotp
import qrcode
from flask import has_request_context, request, session
from flask_login import current_user, login_user, logout_user
from splent_framework.configuration.configuration import uploads_folder_name
from splent_framework.services.BaseService import BaseService

from app.features.auth.models import User, UserRecoveryCode, UserSession
from app.features.auth.repositories import UserRecoveryCodeRepository, UserRepository, UserSessionRepository
from app.features.profile.models import UserProfile
from app.features.profile.repositories import UserProfileRepository

ACTIVITY_THROTTLE_SECONDS = 60
TOTP_ISSUER = "Film-Hub"
RECOVERY_CODE_COUNT = 8
RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def extract_client_ip() -> str | None:
    """Return the client IP, honouring X-Forwarded-For behind reverse proxies."""
    if not has_request_context():
        return None
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.remote_addr
    return ip[:45] if ip else None


def extract_user_agent() -> str | None:
    """Return the request User-Agent truncated to the column limit."""
    if not has_request_context():
        return None
    ua = request.headers.get("User-Agent")
    return ua[:512] if ua else None


class AuthenticationService(BaseService):
    def __init__(self):
        super().__init__(UserRepository())
        self.user_profile_repository = UserProfileRepository()
        self.user_session_repository = UserSessionRepository()
        self.recovery_code_repository = UserRecoveryCodeRepository()

    def start_user_session(self, user: User, remember: bool = True) -> UserSession:
        """Create a persisted UserSession and bind its token before login_user()."""
        token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        user_session = self.user_session_repository.create(
            user_id=user.id,
            session_token=token,
            user_agent=extract_user_agent(),
            ip_address=extract_client_ip(),
            created_at=now,
            last_activity_at=now,
            is_active=True,
        )
        user._active_session_token = token
        if has_request_context():
            session["session_token"] = token
        login_user(user, remember=remember)
        return user_session

    def end_current_session(self) -> None:
        """Revoke the current UserSession in DB and clear Flask-Login state."""
        token = session.pop("session_token", None) if has_request_context() else None
        if token:
            self.user_session_repository.revoke_by_token(token)
        logout_user()

    def validate_and_load_user(self, user_id_str: str) -> User | None:
        """Validate ``<user_id>:<session_token>`` against active UserSession rows."""
        if not user_id_str or ":" not in user_id_str:
            return None

        raw_uid, token = user_id_str.split(":", 1)
        try:
            user_id = int(raw_uid)
        except ValueError:
            return None

        user_session = self.user_session_repository.get_active_by_user_and_token(user_id, token)
        if user_session is None:
            if has_request_context():
                session.pop("session_token", None)
                session["_remember"] = "clear"
            return None

        user = self.repository.session.get(User, user_id)
        if user is None:
            return None

        user._active_session_token = token
        if has_request_context():
            session["session_token"] = token

        now = datetime.now(timezone.utc)
        last_activity = user_session.last_activity_at
        if last_activity.tzinfo is None:
            last_activity = last_activity.replace(tzinfo=timezone.utc)
        if (now - last_activity) >= timedelta(seconds=ACTIVITY_THROTTLE_SECONDS):
            user_session.last_activity_at = now
            self.repository.session.commit()

        return user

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
            self.start_user_session(user, remember=remember)
            return True
        return False

    def change_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
        current_token: str | None = None,
    ) -> tuple[bool, str | None, int]:
        """Update password and revoke all other active sessions."""
        if not user.check_password(current_password):
            return False, "Current password is incorrect.", 0
        user.set_password(new_password)
        self.repository.session.commit()
        revoked_count = self.user_session_repository.revoke_other_sessions(user.id, current_token)
        return True, None, revoked_count

    def get_active_sessions(self, user_id: int, current_token: str | None = None) -> list[UserSession]:
        """Return active sessions ordered with the current session first."""
        sessions = self.user_session_repository.get_active_for_user(user_id)
        if current_token:
            sessions.sort(key=lambda s: 0 if s.session_token == current_token else 1)
        return sessions

    def revoke_session_for_user(
        self,
        user_id: int,
        session_id: int,
        current_token: str | None = None,
    ) -> tuple[bool, bool]:
        """Revoke a session owned by *user_id*. Returns ``(revoked, was_current)``."""
        target = self.user_session_repository.get_by_id_and_user(session_id, user_id)
        if target is None:
            return False, False
        was_current = bool(current_token and target.session_token == current_token)
        self.user_session_repository.revoke_session(target)
        return True, was_current

    def revoke_other_sessions_for_user(self, user_id: int, current_token: str | None = None) -> int:
        return self.user_session_repository.revoke_other_sessions(user_id, current_token)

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
            self.start_user_session(user, remember=remember)
            remaining = self.get_remaining_recovery_codes_count(user.id)
            return True, False, remaining, None

        used, remaining = self._consume_recovery_code(user.id, code)
        if used:
            self.start_user_session(user, remember=remember)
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
