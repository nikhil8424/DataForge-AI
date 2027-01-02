from alembic import op
from db import provider_requests

revision = "0002"
down_revision = "0001"


def upgrade():
    # A new database already has this table, because 0001 creates every table in db.py.
    provider_requests.create(op.get_bind(), checkfirst=True)


def downgrade():
    op.drop_table("provider_requests")
