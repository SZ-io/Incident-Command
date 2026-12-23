"""Users and runs

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(20), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
    )
    op.create_index(
        "uq_users_username_lower", "users", [sa.text("lower(username)")], unique=True
    )
    op.create_table(
        "runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("path", sa.String(3), nullable=False),
        sa.Column("uptime", sa.Integer(), nullable=False),
        sa.Column("exposure", sa.Integer(), nullable=False),
        sa.Column("evidence", sa.Integer(), nullable=False),
        sa.Column("speed", sa.Integer(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("rank", sa.String(1), nullable=False),
        sa.Column("mode", sa.String(7), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_runs"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_runs_user_id_users"
        ),
        sa.CheckConstraint("length(path) = 3", name=op.f("ck_runs_path")),
        sa.CheckConstraint("uptime BETWEEN 0 AND 100", name=op.f("ck_runs_uptime")),
        sa.CheckConstraint("exposure BETWEEN 0 AND 100", name=op.f("ck_runs_exposure")),
        sa.CheckConstraint("evidence BETWEEN 0 AND 100", name=op.f("ck_runs_evidence")),
        sa.CheckConstraint("speed BETWEEN 0 AND 100", name=op.f("ck_runs_speed")),
        sa.CheckConstraint("score BETWEEN 0 AND 100", name=op.f("ck_runs_score")),
        sa.CheckConstraint("rank IN ('S', 'A', 'B', 'C')", name=op.f("ck_runs_rank")),
        sa.CheckConstraint("mode IN ('live', 'offline')", name=op.f("ck_runs_mode")),
    )
    op.create_index("ix_runs_user_id", "runs", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_runs_user_id", table_name="runs")
    op.drop_table("runs")
    op.drop_index("uq_users_username_lower", table_name="users")
    op.drop_table("users")
