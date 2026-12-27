"""merge conversation migration heads

Revision ID: 9a53d057ee2e
Revises: 0002, bac0d98daa16
Create Date: 2026-12-26 19:43:05.285012

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "9a53d057ee2e"
down_revision: str | Sequence[str] | None = ("0002", "bac0d98daa16")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
