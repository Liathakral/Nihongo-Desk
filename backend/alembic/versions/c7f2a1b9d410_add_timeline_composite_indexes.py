"""Add composite indexes for user-scoped timeline analytics.

Revision ID: c7f2a1b9d410
Revises: 4b0e145acbf6
Create Date: 2026-12-15
"""
from alembic import op

revision = "c7f2a1b9d410"
down_revision = "4b0e145acbf6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_study_sessions_user_started_at", "study_sessions", ["user_id", "started_at"])
    op.create_index("ix_performance_logs_session_struggle", "performance_logs", ["session_id", "primary_struggle"])
    op.create_index("ix_insights_user_created_at", "insights", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_insights_user_created_at", table_name="insights")
    op.drop_index("ix_performance_logs_session_struggle", table_name="performance_logs")
    op.drop_index("ix_study_sessions_user_started_at", table_name="study_sessions")
