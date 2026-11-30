"""Add authentication and Phase 2 domain schema.

Revision ID: 0002_auth_domain
Revises: 0001_initial
Create Date: 2026-08-03
"""

from alembic import op

from app.db.base import Base
import app.models  # noqa: F401

revision = "0002_auth_domain"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
