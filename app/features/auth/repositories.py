from datetime import datetime, timezone

from splent_framework.repositories.BaseRepository import BaseRepository

from app.features.auth.models import User, UserRecoveryCode, UserSession


class UserRepository(BaseRepository):
    def __init__(self):
        super().__init__(User)

    def create(self, commit: bool = True, **kwargs):
        password = kwargs.pop("password")
        instance = self.model(**kwargs)
        instance.set_password(password)
        self.session.add(instance)
        if commit:
            self.session.commit()
        else:
            self.session.flush()
        return instance

    def get_by_email(self, email: str):
        return self.model.query.filter_by(email=email).first()

    def get_all_ordered(self):
        return self.model.query.order_by(self.model.id.asc()).all()


class UserSessionRepository(BaseRepository):
    def __init__(self):
        super().__init__(UserSession)

    def get_active_by_user_and_token(self, user_id: int, session_token: str) -> UserSession | None:
        return self.model.query.filter_by(
            user_id=user_id,
            session_token=session_token,
            is_active=True,
        ).first()

    def get_by_id_and_user(self, session_id: int, user_id: int) -> UserSession | None:
        return self.model.query.filter_by(id=session_id, user_id=user_id, is_active=True).first()

    def get_active_for_user(self, user_id: int) -> list[UserSession]:
        return (
            self.model.query.filter_by(user_id=user_id, is_active=True)
            .order_by(self.model.last_activity_at.desc(), self.model.id.desc())
            .all()
        )

    def revoke_session(self, user_session: UserSession) -> UserSession:
        user_session.is_active = False
        user_session.revoked_at = datetime.now(timezone.utc)
        self.session.commit()
        return user_session

    def revoke_by_token(self, session_token: str) -> int:
        now = datetime.now(timezone.utc)
        updated = self.model.query.filter_by(session_token=session_token, is_active=True).update(
            {"is_active": False, "revoked_at": now},
            synchronize_session=False,
        )
        self.session.commit()
        return updated

    def revoke_other_sessions(self, user_id: int, current_token: str | None) -> int:
        now = datetime.now(timezone.utc)
        query = self.model.query.filter(
            self.model.user_id == user_id,
            self.model.is_active.is_(True),
        )
        if current_token:
            query = query.filter(self.model.session_token != current_token)
        updated = query.update({"is_active": False, "revoked_at": now}, synchronize_session=False)
        self.session.commit()
        return updated


class UserRecoveryCodeRepository(BaseRepository):
    """Repository for hashed single-use 2FA recovery codes."""

    def __init__(self):
        super().__init__(UserRecoveryCode)

    def get_unused_for_user(self, user_id: int) -> list[UserRecoveryCode]:
        return (
            self.model.query.filter(
                self.model.user_id == user_id,
                self.model.used_at.is_(None),
            )
            .order_by(self.model.id.asc())
            .all()
        )

    def count_unused_for_user(self, user_id: int) -> int:
        return self.model.query.filter(
            self.model.user_id == user_id,
            self.model.used_at.is_(None),
        ).count()

    def delete_for_user(self, user_id: int) -> int:
        deleted = self.model.query.filter_by(user_id=user_id).delete(synchronize_session=False)
        self.session.commit()
        return deleted
