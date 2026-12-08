"""add two-factor auth fields and recovery codes table (#200)

Revision ID: c4e8a2f1d901
Revises: ac0193c9dea6
Create Date: 2026-12-08 18:45:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "c4e8a2f1d901"
down_revision = "ac0193c9dea6"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("user", schema=None) as batch_op:
        batch_op.add_column(sa.Column("two_factor_enabled", sa.Boolean(), server_default=sa.false(), nullable=False))
        batch_op.add_column(sa.Column("two_factor_secret", sa.String(length=64), nullable=True))

    op.create_table(
        "user_recovery_code",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("code_hash", sa.String(length=256), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_user_recovery_code_user_id"), "user_recovery_code", ["user_id"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_user_recovery_code_user_id"), table_name="user_recovery_code")
    op.drop_table("user_recovery_code")
    with op.batch_alter_table("user", schema=None) as batch_op:
        batch_op.drop_column("two_factor_secret")
        batch_op.drop_column("two_factor_enabled")
