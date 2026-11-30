"""Add authorization workflow, history, comments, and notifications.

The enum is created by PostgreSQL catalog-guarded DDL.  The SQLAlchemy enum
used by table definitions has ``create_type=False`` so Alembic never attempts
to emit duplicate CREATE TYPE statements while creating dependent tables.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision = "0008_workflows"
down_revision = "0007_approval_predictions"
branch_labels = None
depends_on = None

WORKFLOW_VALUES = ("uploaded", "extracted", "clinical_analyzed", "policy_analyzed", "draft_generated", "ai_reviewed", "under_clinician_review", "ready_for_submission", "submitted", "under_payer_review", "approved", "denied", "appeal_in_progress", "appeal_approved", "appeal_denied", "cancelled")


def _workflow_status() -> postgresql.ENUM:
    return postgresql.ENUM(*WORKFLOW_VALUES, name="workflow_status", create_type=False)


def _create_postgresql_types(bind) -> None:
    if bind.dialect.name != "postgresql":
        return
    labels = ", ".join(f"'{value}'" for value in WORKFLOW_VALUES)
    op.execute(f"""
    DO $$ BEGIN
      IF to_regtype('workflow_status') IS NULL THEN
        CREATE TYPE workflow_status AS ENUM ({labels});
      END IF;
    END $$;
    """)
    op.execute("ALTER TYPE role ADD VALUE IF NOT EXISTS 'auditor'")


def upgrade() -> None:
    bind = op.get_bind()
    _create_postgresql_types(bind)
    tables = set(inspect(bind).get_table_names())
    status = _workflow_status()

    if "authorization_workflows" not in tables:
        op.create_table("authorization_workflows", sa.Column("id", sa.Integer, primary_key=True), sa.Column("authorization_id", sa.Integer, sa.ForeignKey("prior_authorizations.id", ondelete="CASCADE"), nullable=False, unique=True), sa.Column("current_status", status, nullable=False), sa.Column("previous_status", status), sa.Column("assigned_reviewer_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    if "workflow_events" not in tables:
        op.create_table("workflow_events", sa.Column("id", sa.Integer, primary_key=True), sa.Column("workflow_id", sa.Integer, sa.ForeignKey("authorization_workflows.id", ondelete="CASCADE"), nullable=False), sa.Column("previous_status", status), sa.Column("current_status", status, nullable=False), sa.Column("actor_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("actor_role", sa.String(32), nullable=False), sa.Column("notes", sa.Text), sa.Column("reason", sa.Text), sa.Column("metadata_json", sa.JSON, nullable=False), sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    if "workflow_comments" not in tables:
        op.create_table("workflow_comments", sa.Column("id", sa.Integer, primary_key=True), sa.Column("workflow_id", sa.Integer, sa.ForeignKey("authorization_workflows.id", ondelete="CASCADE"), nullable=False), sa.Column("author_id", sa.Integer, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("author_role", sa.String(32), nullable=False), sa.Column("comment", sa.Text, nullable=False), sa.Column("workflow_stage", status, nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    if "notification_events" not in tables:
        op.create_table("notification_events", sa.Column("id", sa.Integer, primary_key=True), sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("authorization_id", sa.Integer, sa.ForeignKey("prior_authorizations.id", ondelete="CASCADE")), sa.Column("event_type", sa.String(64), nullable=False), sa.Column("message", sa.String(500), nullable=False), sa.Column("is_read", sa.Boolean, nullable=False, server_default=sa.false()), sa.Column("metadata_json", sa.JSON, nullable=False, server_default=sa.text("'{}'::json" if bind.dialect.name == "postgresql" else "'{}'")), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))

    inspector = inspect(bind)
    for table, column in (("authorization_workflows", "authorization_id"), ("authorization_workflows", "current_status"), ("authorization_workflows", "assigned_reviewer_id"), ("workflow_events", "workflow_id"), ("workflow_events", "timestamp"), ("workflow_comments", "workflow_id"), ("notification_events", "user_id"), ("notification_events", "authorization_id"), ("notification_events", "created_at")):
        name = f"ix_{table}_{column}"
        if name not in {item["name"] for item in inspector.get_indexes(table)}:
            op.create_index(name, table, [column])


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    for table in ("notification_events", "workflow_comments", "workflow_events", "authorization_workflows"):
        if table in tables:
            op.drop_table(table)
    if bind.dialect.name == "postgresql":
        op.execute("DROP TYPE IF EXISTS workflow_status")
