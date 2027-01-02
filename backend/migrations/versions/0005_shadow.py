"""Record public intake restrictions and editable QA proposal wording."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade():
    op.add_column(
        "projects",
        sa.Column("shadow_intake", sa.JSON(), server_default="{}", nullable=False),
    )
    op.add_column(
        "risk_log_items",
        sa.Column("qualification", sa.Text(), server_default="", nullable=False),
    )


def downgrade():
    op.drop_column("risk_log_items", "qualification")
    op.drop_column("projects", "shadow_intake")
