"""allow zero spice level

Revision ID: bac0d98daa16
Revises: 0001
Create Date: 2026-12-26 15:48:12.344724

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "bac0d98daa16"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade():
    op.drop_constraint(
        op.f("ck_dishes_spice"),
        "dishes",
        type_="check",
    )

    op.create_check_constraint(
        op.f("ck_dishes_spice"),
        "dishes",
        "spice_level BETWEEN 0 AND 5",
    )


def downgrade():
    op.drop_constraint(
        op.f("ck_dishes_spice"),
        "dishes",
        type_="check",
    )

    op.create_check_constraint(
        op.f("ck_dishes_spice"),
        "dishes",
        "spice_level BETWEEN 1 AND 5",
    )
