"""Extend document records for secure storage and extraction.

Revision ID: 0003_document_management
Revises: 0002_auth_domain
Create Date: 2026-08-03
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision = "0003_document_management"
down_revision = "0002_auth_domain"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {column["name"] for column in inspect(bind).get_columns("documents")}
    status_enum = sa.Enum("uploaded", "processing", "extracted", "failed", name="document_status")
    status_enum.create(bind, checkfirst=True)

    if "original_filename" not in columns:
        op.add_column("documents", sa.Column("original_filename", sa.String(length=255), nullable=True))
        op.execute("UPDATE documents SET original_filename = filename")
        op.alter_column("documents", "original_filename", nullable=False)
    if "mime_type" not in columns:
        op.add_column("documents", sa.Column("mime_type", sa.String(length=100), nullable=True))
        op.execute("UPDATE documents SET mime_type = CASE lower(file_type) WHEN 'pdf' THEN 'application/pdf' WHEN 'docx' THEN 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' WHEN 'png' THEN 'image/png' WHEN 'jpg' THEN 'image/jpeg' WHEN 'jpeg' THEN 'image/jpeg' ELSE 'application/octet-stream' END")
        op.alter_column("documents", "mime_type", nullable=False)
    if "size" not in columns:
        op.add_column("documents", sa.Column("size", sa.Integer(), nullable=False, server_default="0"))
    if "text_path" not in columns:
        op.add_column("documents", sa.Column("text_path", sa.String(length=1024), nullable=True))
    if "status" not in columns:
        op.add_column("documents", sa.Column("status", status_enum, nullable=False, server_default="uploaded"))
    if "uploaded_by" not in columns:
        op.add_column("documents", sa.Column("uploaded_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    if "extracted_at" not in columns:
        op.add_column("documents", sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=True))
    if "page_count" not in columns:
        op.add_column("documents", sa.Column("page_count", sa.Integer(), nullable=True))
    if "word_count" not in columns:
        op.add_column("documents", sa.Column("word_count", sa.Integer(), nullable=True))
    if "extraction_confidence" not in columns:
        op.add_column("documents", sa.Column("extraction_confidence", sa.Float(), nullable=True))
    if "extraction_error" not in columns:
        op.add_column("documents", sa.Column("extraction_error", sa.Text(), nullable=True))
    if "ix_documents_filename" not in {index["name"] for index in inspect(bind).get_indexes("documents")}:
        op.create_index("ix_documents_filename", "documents", ["filename"])


def downgrade() -> None:
    bind = op.get_bind()
    indexes = {index["name"] for index in inspect(bind).get_indexes("documents")}
    if "ix_documents_filename" in indexes:
        op.drop_index("ix_documents_filename", table_name="documents")
    for column in ("extraction_error", "extraction_confidence", "word_count", "page_count", "extracted_at", "uploaded_by", "status", "text_path", "size", "mime_type", "original_filename"):
        op.drop_column("documents", column)
    sa.Enum(name="document_status").drop(bind, checkfirst=True)
