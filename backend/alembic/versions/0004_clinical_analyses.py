"""Add clinical analysis results.

Revision ID: 0004_clinical_analyses
Revises: 0003_document_management
Create Date: 2026-08-03
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0004_clinical_analyses"
down_revision = "0003_document_management"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if "clinical_analyses" not in inspect(bind).get_table_names():
        op.create_table(
            "clinical_analyses",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True),
            sa.Column("summary_json", sa.JSON(), nullable=False),
            sa.Column("model", sa.String(length=255), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("processing_time", sa.Float(), nullable=False),
        )
        op.create_index("ix_clinical_analyses_document_id", "clinical_analyses", ["document_id"])


def downgrade() -> None:
    bind = op.get_bind()
    if "clinical_analyses" in inspect(bind).get_table_names():
        op.drop_table("clinical_analyses")
