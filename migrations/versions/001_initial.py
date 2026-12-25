"""Initial migration for Zagrosvp Phase 1.

Creates the core tables extended for new VPN cores and DNS services.

Revision ID: 001_initial
Revises: 
Create Date: 2026-01-01 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- Existing tables (simplified - assume they exist from previous Zagros version) ---
    # We'll create the new tables for Phase 1 core configurations
    
    # AmneziaWG configs table
    op.create_table(
        "amneziawg_configs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("core_id", sa.Integer(), nullable=False),
        sa.Column("listen_port", sa.Integer(), nullable=False, server_default="51820"),
        sa.Column("dns", sa.String(), nullable=True, server_default="1.1.1.1"),
        sa.Column("jc", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("jmin", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("jmax", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("s1", sa.String(), nullable=True),
        sa.Column("s2", sa.String(), nullable=True),
        sa.Column("h1", sa.String(), nullable=True),
        sa.Column("h2", sa.String(), nullable=True),
        sa.Column("h3", sa.String(), nullable=True),
        sa.Column("h4", sa.String(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("core_id"),
    )
    
    # Snell configs table
    op.create_table(
        "snell_configs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("core_id", sa.Integer(), nullable=False),
        sa.Column("listen", sa.String(), nullable=False, server_default="0.0.0.0:5000"),
        sa.Column("psk", sa.String(), nullable=False),
        sa.Column("ipv6", sa.Boolean(), nullable=True, server_default=False),
        sa.Column("obfs", sa.String(), nullable=True, server_default="off"),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("core_id"),
    )
    
    # DNSTT configs table
    op.create_table(
        "dnstt_configs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("core_id", sa.Integer(), nullable=False),
        sa.Column("privkey", sa.String(), nullable=True),
        sa.Column("pubkey", sa.String(), nullable=True),
        sa.Column("listen_port", sa.Integer(), nullable=False, server_default="5353"),
        sa.Column("tun_device", sa.String(), nullable=True, server_default="dnstt0"),
        sa.Column("upstream_dns", sa.String(), nullable=True, server_default="8.8.8.8"),
        sa.Column("tld", sa.String(), nullable=True, server_default="zon"),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("core_id"),
    )
    
    # DNS custom configs table (DoH/DoT/Smart DNS)
    op.create_table(
        "dns_custom_configs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("core_id", sa.Integer(), nullable=False),
        sa.Column("enable_doh", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("enable_dot", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("enable_smart_dns", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("doh_port", sa.Integer(), nullable=True, server_default="8053"),
        sa.Column("dot_port", sa.Integer(), nullable=True, server_default="853"),
        sa.Column("smart_dns_port", sa.Integer(), nullable=True, server_default="5353"),
        sa.Column("upstream_dns", sa.String(), nullable=True, server_default="8.8.8.8"),
        sa.Column("domain_rules", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("core_id"),
    )
    
    # Fake site configs table
    op.create_table(
        "fake_site_configs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False, server_default="default"),
        sa.Column("html_content", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    
    # Tunnel routing rules table (smart router)
    op.create_table(
        "tunnel_routing_rules",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("domain_or_ip", sa.String(), nullable=False),
        sa.Column("target_core", sa.String(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("health_check", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("fallback_to", sa.String(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=True, server_default=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    
    # Core metrics/statistics table
    op.create_table(
        "core_statistics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("core_name", sa.String(), nullable=False),
        sa.Column("traffic_up", sa.BigInteger(), nullable=True, server_default="0"),
        sa.Column("traffic_down", sa.BigInteger(), nullable=True, server_default="0"),
        sa.Column("connected_peers", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("last_checked", sa.DateTime(), nullable=True),
        sa.Column("status", sa.String(), nullable=True, server_default="unknown"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("core_name"),
    )
    
    # --- Also ensure users table has necessary fields for core integration ---
    # This migration assumes the users table already exists from previous Zagros version
    # We'll add a note in the comments


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table("core_statistics")
    op.drop_table("tunnel_routing_rules")
    op.drop_table("fake_site_configs")
    op.drop_table("dns_custom_configs")
    op.drop_table("dnstt_configs")
    op.drop_table("snell_configs")
    op.drop_table("amneziawg_configs")

