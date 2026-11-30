"""Add cricket stats to users: matches, runs, wickets, speciality

Revision ID: add_player_stats
Revises: add_user_deleted_at
Create Date: 2026-11-30

"""
from alembic import op
import sqlalchemy as sa


revision = "add_player_stats"
down_revision = "add_user_deleted_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("matches_played", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("users", sa.Column("runs_scored", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("users", sa.Column("wickets_taken", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("users", sa.Column("speciality", sa.String(30), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "speciality")
    op.drop_column("users", "wickets_taken")
    op.drop_column("users", "runs_scored")
    op.drop_column("users", "matches_played")
