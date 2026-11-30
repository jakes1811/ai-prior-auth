"""Add versioned prior authorization drafts."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect
revision = "0006_prior_auth_drafts"; down_revision = "0005_rag"; branch_labels = None; depends_on = None
def upgrade() -> None:
    if "prior_authorization_drafts" not in inspect(op.get_bind()).get_table_names(): op.create_table("prior_authorization_drafts", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("patient_id", sa.Integer(), sa.ForeignKey("patients.id", ondelete="CASCADE"), nullable=False), sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False), sa.Column("analysis_id", sa.Integer(), sa.ForeignKey("clinical_analyses.id", ondelete="RESTRICT"), nullable=False), sa.Column("rag_analysis_id", sa.Integer(), sa.ForeignKey("rag_analyses.id", ondelete="RESTRICT"), nullable=False), sa.Column("draft_json", sa.JSON(), nullable=False), sa.Column("version", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False))
def downgrade() -> None:
    if "prior_authorization_drafts" in inspect(op.get_bind()).get_table_names(): op.drop_table("prior_authorization_drafts")
