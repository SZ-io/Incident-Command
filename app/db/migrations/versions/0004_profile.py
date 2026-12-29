"""The displayed medal, the picture and uploaded pictures

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("medal", sa.String(32), nullable=True))
    op.add_column("users", sa.Column("picture", sa.String(32), nullable=True))
    op.create_table(
        "uploads",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(22), nullable=False),
        sa.Column("content_type", sa.String(10), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.CheckConstraint(
            "content_type IN ('image/png', 'image/jpeg', 'image/webp')",
            name=op.f("ck_uploads_content_type"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_uploads_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_uploads")),
    )
    op.create_index(op.f("ix_uploads_key"), "uploads", ["key"], unique=True)


def downgrade() -> None:
    op.drop_table("uploads")
    # Not batch_alter_table: in SQLite it makes the table again without the index on
    # lower(username).
    op.drop_column("users", "picture")
    op.drop_column("users", "medal")
