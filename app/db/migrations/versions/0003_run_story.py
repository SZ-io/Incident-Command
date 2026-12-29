"""The story of a saved run

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import context, op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

RULE = "(mode = 'offline') = (story_id IS NOT NULL)"


def upgrade() -> None:
    # Look first: in SQLite, a rule that fails on an old row leaves a half-made table.
    if not context.is_offline_mode():  # `--sql` has no database to ask
        old = sa.text("SELECT count(*) FROM runs WHERE mode = 'offline'")
        if count := op.get_bind().scalar(old):
            raise RuntimeError(
                f"{count} offline runs have no story ID. Nothing was changed. "
                "Delete them and run this again."
            )
    with op.batch_alter_table("runs") as batch:
        batch.add_column(sa.Column("story_id", sa.String(64), nullable=True))
        batch.create_check_constraint(op.f("ck_runs_story_id"), RULE)


def downgrade() -> None:
    with op.batch_alter_table("runs") as batch:
        batch.drop_constraint(op.f("ck_runs_story_id"), type_="check")
        batch.drop_column("story_id")
