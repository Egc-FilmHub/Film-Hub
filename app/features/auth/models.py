from datetime import datetime, timezone

from flask import has_request_context, session
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db

# Role definitions for Role-Based Access Control (RBAC) - Issue #188
# - ROLE_USER: Standard authenticated user with basic platform permissions.
# - ROLE_CURATOR: Responsible for reviewing, curating and validating public film datasets.
# - ROLE_ADMIN: Full administrative privileges, user management and system settings.
ROLE_USER = "user"
ROLE_CURATOR = "curator"
ROLE_ADMIN = "admin"
ROLES = (ROLE_USER, ROLE_CURATOR, ROLE_ADMIN)


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)

    email = db.Column(db.String(256), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    role = db.Column(db.String(20), nullable=False, default=ROLE_USER, server_default=ROLE_USER)
    two_factor_enabled = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    two_factor_secret = db.Column(db.String(64), nullable=True)

    data_sets = db.relationship("DataSet", backref="user", lazy=True)
    profile = db.relationship("UserProfile", backref="user", uselist=False)
    sessions = db.relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    recovery_codes = db.relationship("UserRecoveryCode", back_populates="user", cascade="all, delete-orphan")

    def __init__(self, **kwargs):
        if "role" in kwargs:
            if kwargs["role"] not in ROLES:
                raise ValueError(f"Invalid role '{kwargs['role']}'. Must be one of {ROLES}.")
        else:
            kwargs["role"] = ROLE_USER

        super(User, self).__init__(**kwargs)
        if "password" in kwargs:
            self.set_password(kwargs["password"])

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)

    @property
    def is_admin(self) -> bool:
        """Return True if the user has the 'admin' role."""
        return self.role == ROLE_ADMIN

    @property
    def is_curator(self) -> bool:
        """Return True if the user has the 'curator' role."""
        return self.role == ROLE_CURATOR

    def has_role(self, *roles: str) -> bool:
        """Check if the user holds at least one of the specified roles."""
        return self.role in roles

    def get_id(self) -> str:
        """Encode the active session token into the Flask-Login user ID.

        Using ``<user_id>:<session_token>`` lets ``user_loader`` validate both
        normal session cookies and ``remember_token`` cookies against the
        ``user_session`` table so revoking a session takes effect immediately.
        """
        token = getattr(self, "_active_session_token", None)
        if token is None and has_request_context():
            token = session.get("session_token")
        if token:
            return f"{self.id}:{token}"
        return str(self.id)

    def temp_folder(self) -> str:
        from app.features.auth.services import AuthenticationService

        return AuthenticationService().temp_folder_by_user(self)


class UserSession(db.Model):
    """Persisted login session for concurrent session tracking and revocation."""

    __tablename__ = "user_session"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_agent = db.Column(db.String(512), nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    last_activity_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    revoked_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User", back_populates="sessions")

    @property
    def browser_name(self) -> str:
        ua = self.user_agent or ""
        if "Edg/" in ua or "Edge/" in ua:
            return "Edge"
        if "OPR/" in ua or "Opera/" in ua:
            return "Opera"
        if "Chrome/" in ua or "CriOS/" in ua:
            return "Chrome"
        if "Firefox/" in ua or "FxiOS/" in ua:
            return "Firefox"
        if "Safari/" in ua and "Chrome/" not in ua:
            return "Safari"
        if "curl/" in ua.lower():
            return "curl"
        return "Unknown browser"

    @property
    def os_name(self) -> str:
        ua = self.user_agent or ""
        if "Android" in ua:
            return "Android"
        if "iPhone" in ua or "iPad" in ua or "iOS" in ua:
            return "iOS"
        if "Windows" in ua:
            return "Windows"
        if "Macintosh" in ua or "Mac OS" in ua:
            return "macOS"
        if "Linux" in ua:
            return "Linux"
        return "Unknown OS"

    @property
    def device_summary(self) -> str:
        browser = self.browser_name
        os_name = self.os_name
        if browser != "Unknown browser" or os_name != "Unknown OS":
            return f"{browser} on {os_name}"
        if self.user_agent:
            ua = self.user_agent.strip()
            return f"{ua[:45]}..." if len(ua) > 48 else ua
        return "Unknown device"

    def __repr__(self) -> str:
        return f"<UserSession id={self.id} user_id={self.user_id} active={self.is_active}>"


class UserRecoveryCode(db.Model):
    """Single-use hashed recovery codes for two-factor authentication (WI-200)."""

    __tablename__ = "user_recovery_code"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True)
    code_hash = db.Column(db.String(256), nullable=False)
    used_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", back_populates="recovery_codes")

    def set_code(self, raw_code: str) -> None:
        self.code_hash = generate_password_hash(raw_code)

    def check_code(self, raw_code: str) -> bool:
        return check_password_hash(self.code_hash, raw_code)

    def __repr__(self) -> str:
        return f"<UserRecoveryCode id={self.id} user_id={self.user_id} used={self.used_at is not None}>"
