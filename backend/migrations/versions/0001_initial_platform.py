"""Initial RAILGUARD platform schema.

This baseline deliberately delegates table definitions to the SQLAlchemy metadata so
SQLite and PostgreSQL receive the same normalized platform schema. Follow-on schema
changes should be emitted with ``alembic revision --autogenerate``.
"""
from alembic import op
from app.core.database import Base
import app.models  # noqa: F401

revision = "0001_initial_platform"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())

