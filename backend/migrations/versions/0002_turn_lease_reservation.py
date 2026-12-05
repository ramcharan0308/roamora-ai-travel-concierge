"""Add lease-based turn reservation columns to chat_sessions.

Revision ID: 0002_turn_lease_reservation
Revises: 0001_initial_schema
Create Date: 2026-12-05
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0002_turn_lease_reservation"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("chat_sessions", sa.Column("turn_reservation_token", sa.String(length=64), nullable=True))
    op.add_column("chat_sessions", sa.Column("turn_lease_acquired_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("chat_sessions", sa.Column("turn_lease_expires_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("chat_sessions", "turn_lease_expires_at")
    op.drop_column("chat_sessions", "turn_lease_acquired_at")
    op.drop_column("chat_sessions", "turn_reservation_token")
