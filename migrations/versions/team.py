"""Several people per company. Safe to run on databases created by either schema."""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"


def upgrade():
    look = sa.inspect(op.get_bind())
    have = {c["name"] for c in look.get_columns("users")}
    if "role" not in have:
        op.add_column("users", sa.Column("role", sa.String, server_default="owner"))
    if "joined" not in have:
        op.add_column("users", sa.Column("joined", sa.Float))
    for item in look.get_unique_constraints("users"):
        if item["column_names"] == ["company"]:
            op.drop_constraint(item["name"], "users", type_="unique")
    if "email" not in {c["name"] for c in look.get_columns("sessions")}:
        op.add_column("sessions", sa.Column("email", sa.String))
    # Every existing company has exactly one user, so old sessions can be attributed.
    op.execute(
        "UPDATE sessions SET email=(SELECT email FROM users WHERE users.company=sessions.company) WHERE email IS NULL"
    )


def downgrade():
    op.drop_column("sessions", "email")
    op.drop_column("users", "joined")
    op.drop_column("users", "role")
