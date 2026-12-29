"""Persist revocable executive grants and revision comparisons inside tenant policy."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade():
    for col in ("executive_access", "quantity_history"):
        op.add_column(
            "projects", sa.Column(col, sa.JSON, server_default="{}", nullable=False)
        )


def downgrade():
    for col in ("executive_access", "quantity_history"):
        op.drop_column("projects", col)
