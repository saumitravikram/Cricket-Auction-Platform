"""Add per-event bid increment brackets

Revision ID: add_bid_increments
Revises: add_player_stats
Create Date: 2026-11-30

"""
from alembic import op
import sqlalchemy as sa


revision = "add_bid_increments"
down_revision = "add_player_stats"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # [{"from": <rupees>, "step": <rupees>}, ...]; NULL = built-in default rule
    op.add_column("auction_events", sa.Column("bid_increments", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("auction_events", "bid_increments")
