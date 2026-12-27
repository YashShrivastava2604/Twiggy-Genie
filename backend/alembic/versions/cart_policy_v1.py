"""Persist additional cart restrictions."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "cart_policy_v1"
down_revision = "9a53d057ee2e"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "carts",
        sa.Column(
            "restrictions",
            postgresql.JSONB(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )
    # Pre-release previews lack the new field: deliberately invalidate them.
    op.execute("UPDATE carts SET version = version + 1")


def downgrade():
    op.drop_column("carts", "restrictions")
