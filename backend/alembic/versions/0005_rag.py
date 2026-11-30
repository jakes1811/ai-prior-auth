"""Add policy chunks and RAG analyses."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect
revision = "0005_rag"; down_revision = "0004_clinical_analyses"; branch_labels = None; depends_on = None
def upgrade() -> None:
    tables = inspect(op.get_bind()).get_table_names()
    if "policy_chunks" not in tables: op.create_table("policy_chunks", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("policy_id", sa.Integer(), sa.ForeignKey("policies.id", ondelete="SET NULL")), sa.Column("search_key", sa.String(64), unique=True, nullable=False), sa.Column("payer", sa.String(255), nullable=False), sa.Column("policy_name", sa.String(500), nullable=False), sa.Column("content", sa.Text(), nullable=False), sa.Column("page_number", sa.Integer(), nullable=False), sa.Column("section", sa.String(255), nullable=False), sa.Column("effective_date", sa.String(32)), sa.Column("category", sa.String(255), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    if "rag_analyses" not in tables: op.create_table("rag_analyses", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="CASCADE"), unique=True, nullable=False), sa.Column("payer", sa.String(255), nullable=False), sa.Column("response_json", sa.JSON(), nullable=False), sa.Column("retrieved_chunks", sa.JSON(), nullable=False), sa.Column("processing_time", sa.Float(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
def downgrade() -> None:
    tables = inspect(op.get_bind()).get_table_names()
    if "rag_analyses" in tables: op.drop_table("rag_analyses")
    if "policy_chunks" in tables: op.drop_table("policy_chunks")
