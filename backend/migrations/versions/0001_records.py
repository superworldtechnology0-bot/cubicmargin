import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.create_table(
        "cm_records",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("org", sa.String(80), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("revision", sa.Integer, nullable=False),
    )
    for field in ("org", "kind"):
        op.create_index("ix_cm_records_" + field, "cm_records", [field])


def downgrade():
    op.drop_table("cm_records")
