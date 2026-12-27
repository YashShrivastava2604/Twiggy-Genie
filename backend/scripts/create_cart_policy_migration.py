"""Create one reviewed migration on the actual repository's single Alembic head."""

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

root = Path(__file__).resolve().parents[1]
config = Config(str(root / "alembic.ini"))
config.set_main_option("script_location", str(root / "alembic"))
scripts = ScriptDirectory.from_config(config)
revision = "cart_policy_v1"
if any(r.revision == revision for r in scripts.walk_revisions()):
    print("Cart policy migration already exists.")
    raise SystemExit(0)
heads = scripts.get_heads()
if len(heads) != 1:
    raise SystemExit(
        f"Expected one migration head. Merge existing branches first: {heads}"
    )
path = root / "alembic" / "versions" / f"{revision}.py"
path.write_text(f'''"""Persist additional cart restrictions."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = {revision!r}
down_revision = {heads[0]!r}
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('carts', sa.Column('restrictions', postgresql.JSONB(), server_default=sa.text("'{{}}'::jsonb"), nullable=False))
    # Pre-release previews lack the new field: deliberately invalidate them.
    op.execute('UPDATE carts SET version = version + 1')


def downgrade():
    op.drop_column('carts', 'restrictions')
''')
print(f"Created {path.name} after {heads[0]}. Review and commit this migration.")
