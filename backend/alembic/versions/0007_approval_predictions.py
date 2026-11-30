"""Add cached, traceable AI approval predictions."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0007_approval_predictions"
down_revision = "0006_prior_auth_drafts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if "approval_predictions" in inspect(op.get_bind()).get_table_names():
        return
    op.create_table(
        "approval_predictions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("patient_id", sa.Integer(), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("draft_id", sa.Integer(), sa.ForeignKey("prior_authorization_drafts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("prediction_json", sa.JSON(), nullable=False),
        sa.Column("approval_probability", sa.Float(), nullable=False),
        sa.Column("confidence", sa.String(length=32), nullable=False),
        sa.Column("risk_level", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
    )
    for name, column in (("ix_approval_predictions_patient_id", "patient_id"), ("ix_approval_predictions_document_id", "document_id"), ("ix_approval_predictions_draft_id", "draft_id"), ("ix_approval_predictions_created_at", "created_at")):
        op.create_index(name, "approval_predictions", [column])


def downgrade() -> None:
    if "approval_predictions" in inspect(op.get_bind()).get_table_names():
        op.drop_table("approval_predictions")
