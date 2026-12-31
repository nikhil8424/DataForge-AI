from alembic import op
from sqlalchemy import Column, String, Float

revision = "0002"
down_revision = "0001"


def upgrade():
    op.create_table(
        "provider_requests",
        Column("id", String, primary_key=True),
        Column("provider", String, index=True),
        Column("at", Float),
        Column("status", String),
    )


def downgrade():
    op.drop_table("provider_requests")
