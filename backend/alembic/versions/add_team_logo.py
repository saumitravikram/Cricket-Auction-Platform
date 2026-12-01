"""Add logo to teams

Revision ID: add_team_logo
Revises: add_bid_increments
Create Date: 2026-12-01

"""
from alembic import op
import sqlalchemy as sa


revision = "add_team_logo"
down_revision = "add_bid_increments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("teams", sa.Column("logo", sa.String(500), nullable=True))


def downgrade() -> None:
    op.drop_column("teams", "logo")
