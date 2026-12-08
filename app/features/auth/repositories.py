from splent_framework.repositories.BaseRepository import BaseRepository

from app.features.auth.models import User, UserRecoveryCode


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
