"""hardening_and_timestamps

Revision ID: b58710217090
Revises: 20260608_0001
Create Date: 2026-06-08 15:26:55.787244
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



revision: str = 'b58710217090'
down_revision: Union[str, None] = '20260608_0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Update agents table constraints and add timestamps
    op.drop_constraint("uq_agents_name_version", "agents", type_="unique")
    op.create_unique_constraint("uq_agents_name", "agents", ["name"])
    
    op.add_column("agents", sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.add_column("agents", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    
    # 2. Add timestamps to heartbeats table
    op.add_column("heartbeats", sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.add_column("heartbeats", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    
    # 3. Add timestamps to metrics table
    op.add_column("metrics", sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.add_column("metrics", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))


def downgrade() -> None:
    # 1. Remove timestamps from metrics table
    op.drop_column("metrics", "updated_at")
    op.drop_column("metrics", "created_at")
    
    # 2. Remove timestamps from heartbeats table
    op.drop_column("heartbeats", "updated_at")
    op.drop_column("heartbeats", "created_at")
    
    # 3. Revert agents table constraints and remove timestamps
    op.drop_column("agents", "updated_at")
    op.drop_column("agents", "created_at")
    op.drop_constraint("uq_agents_name", "agents", type_="unique")
    op.create_unique_constraint("uq_agents_name_version", "agents", ["name", "version"])

