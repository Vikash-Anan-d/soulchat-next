from alembic import op
from sqlalchemy import inspect

from migrations.initial import groups, metadata, seeds

revision = "001"
down_revision = None


def upgrade():
    conn = op.get_bind()
    if inspect(conn).has_table("users"):
        raise RuntimeError(
            "Legacy schema detected. Preserve the old DB and use a clean database. See DEPLOYMENT.md."
        )
    metadata.create_all(conn)
    op.bulk_insert(groups, [dict(name=n, topic=t, description=d) for n, t, d in seeds])


def downgrade():
    raise RuntimeError("Restore the previous backup instead")
