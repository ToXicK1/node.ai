"""create control plane tables

Revision ID: 20260608_0001
Revises:
Create Date: 2026-06-08
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260608_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", "version", name="uq_agents_name_version"),
    )
    op.create_index(op.f("ix_agents_id"), "agents", ["id"], unique=False)
    op.create_index(op.f("ix_agents_name"), "agents", ["name"], unique=False)

    op.create_table(
        "nodes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=False),
        sa.Column("hostname", sa.String(length=255), nullable=False),
        sa.Column("platform", sa.String(length=255), nullable=False),
        sa.Column("architecture", sa.String(length=128), nullable=False),
        sa.Column("cpu_count", sa.Integer(), nullable=False),
        sa.Column("gpu_count", sa.Integer(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_nodes_agent_id"), "nodes", ["agent_id"], unique=False)
    op.create_index(op.f("ix_nodes_hostname"), "nodes", ["hostname"], unique=True)
    op.create_index(op.f("ix_nodes_id"), "nodes", ["id"], unique=False)

    op.create_table(
        "heartbeats",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=False),
        sa.Column("node_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"]),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_heartbeats_agent_id"), "heartbeats", ["agent_id"], unique=False)
    op.create_index(op.f("ix_heartbeats_id"), "heartbeats", ["id"], unique=False)
    op.create_index(op.f("ix_heartbeats_node_id"), "heartbeats", ["node_id"], unique=False)
    op.create_index(op.f("ix_heartbeats_observed_at"), "heartbeats", ["observed_at"], unique=False)

    op.create_table(
        "metrics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agent_id", sa.Integer(), nullable=False),
        sa.Column("node_id", sa.Integer(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cpu_percent", sa.Float(), nullable=False),
        sa.Column("memory_percent", sa.Float(), nullable=False),
        sa.Column("disk_percent", sa.Float(), nullable=False),
        sa.Column("network_bytes_sent", sa.Integer(), nullable=False),
        sa.Column("network_bytes_recv", sa.Integer(), nullable=False),
        sa.Column("gpu_percent", sa.Float(), nullable=True),
        sa.Column("gpu_memory_used_mb", sa.Float(), nullable=True),
        sa.Column("gpu_memory_total_mb", sa.Float(), nullable=True),
        sa.Column("gpu_temperature_celsius", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"]),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_metrics_agent_id"), "metrics", ["agent_id"], unique=False)
    op.create_index(op.f("ix_metrics_id"), "metrics", ["id"], unique=False)
    op.create_index(op.f("ix_metrics_node_id"), "metrics", ["node_id"], unique=False)
    op.create_index(op.f("ix_metrics_observed_at"), "metrics", ["observed_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_metrics_observed_at"), table_name="metrics")
    op.drop_index(op.f("ix_metrics_node_id"), table_name="metrics")
    op.drop_index(op.f("ix_metrics_id"), table_name="metrics")
    op.drop_index(op.f("ix_metrics_agent_id"), table_name="metrics")
    op.drop_table("metrics")
    op.drop_index(op.f("ix_heartbeats_observed_at"), table_name="heartbeats")
    op.drop_index(op.f("ix_heartbeats_node_id"), table_name="heartbeats")
    op.drop_index(op.f("ix_heartbeats_id"), table_name="heartbeats")
    op.drop_index(op.f("ix_heartbeats_agent_id"), table_name="heartbeats")
    op.drop_table("heartbeats")
    op.drop_index(op.f("ix_nodes_id"), table_name="nodes")
    op.drop_index(op.f("ix_nodes_hostname"), table_name="nodes")
    op.drop_index(op.f("ix_nodes_agent_id"), table_name="nodes")
    op.drop_table("nodes")
    op.drop_index(op.f("ix_agents_name"), table_name="agents")
    op.drop_index(op.f("ix_agents_id"), table_name="agents")
    op.drop_table("agents")
