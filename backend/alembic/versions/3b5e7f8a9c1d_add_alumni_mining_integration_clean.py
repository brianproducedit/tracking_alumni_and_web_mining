"""add_alumni_mining_integration_clean

Revision ID: 3b5e7f8a9c1d
Revises: fc063267e0db
Create Date: 2025-09-21 12:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '3b5e7f8a9c1d'
down_revision: Union[str, Sequence[str], None] = 'fc063267e0db'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - Add alumni mining integration."""
    
    # Create mining activities table
    op.create_table('mining_activities',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('alumni_id', sa.Integer(), nullable=False),
        sa.Column('activity_id', sa.String(length=100), nullable=False),
        sa.Column('status', sa.Enum('PENDING', 'IN_PROGRESS', 'COMPLETED', 'FAILED', 'CANCELLED', name='miningactivitystatus'), nullable=True),
        sa.Column('sources_requested', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('total_sources', sa.Integer(), nullable=False),
        sa.Column('completed_sources', sa.Integer(), nullable=True),
        sa.Column('successful_sources', sa.Integer(), nullable=True),
        sa.Column('failed_sources', sa.Integer(), nullable=True),
        sa.Column('source_progress', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('total_results_found', sa.Integer(), nullable=True),
        sa.Column('data_quality_score', sa.Float(), nullable=True),
        sa.Column('mining_results', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('estimated_completion', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=True),
        sa.Column('max_retries', sa.Integer(), nullable=True),
        sa.Column('mining_config', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('priority', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['alumni_id'], ['alumni.id'], ),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('activity_id')
    )
    
    # Create indexes for mining activities
    op.create_index('idx_mining_activities_activity_id', 'mining_activities', ['activity_id'], unique=False)
    op.create_index('idx_mining_activities_alumni_status', 'mining_activities', ['alumni_id', 'status'], unique=False)
    op.create_index('idx_mining_activities_created_at', 'mining_activities', [sa.text('created_at DESC')], unique=False)
    op.create_index('idx_mining_activities_status_priority', 'mining_activities', ['status', sa.text('priority DESC')], unique=False)
    op.create_index('ix_mining_activities_id', 'mining_activities', ['id'], unique=False)
    
    # Add new columns to alumni table for mining integration
    op.add_column('alumni', sa.Column('mining_status', sa.String(length=50), nullable=True))
    op.add_column('alumni', sa.Column('last_mining_activity_id', sa.String(length=100), nullable=True))
    op.add_column('alumni', sa.Column('mining_results_count', sa.Integer(), nullable=True))
    op.add_column('alumni', sa.Column('mining_data_quality_score', sa.Float(), nullable=True))
    op.add_column('alumni', sa.Column('mining_summary', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('alumni', sa.Column('mining_enabled', sa.Boolean(), nullable=True))
    op.add_column('alumni', sa.Column('preferred_mining_frequency', sa.String(length=50), nullable=True))
    op.add_column('alumni', sa.Column('excluded_sources', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('alumni', sa.Column('mining_priority', sa.Integer(), nullable=True))
    op.add_column('alumni', sa.Column('last_mining_attempt', sa.DateTime(timezone=True), nullable=True))
    op.add_column('alumni', sa.Column('last_successful_mining', sa.DateTime(timezone=True), nullable=True))
    op.add_column('alumni', sa.Column('consecutive_mining_failures', sa.Integer(), nullable=True))
    op.add_column('alumni', sa.Column('mining_consent_granted', sa.Boolean(), nullable=True))
    op.add_column('alumni', sa.Column('mining_consent_date', sa.DateTime(timezone=True), nullable=True))
    op.add_column('alumni', sa.Column('data_retention_days', sa.Integer(), nullable=True))
    
    # Create indexes for new alumni mining fields
    op.create_index('idx_alumni_last_mining_attempt', 'alumni', ['last_mining_attempt'], unique=False)
    op.create_index('idx_alumni_mining_enabled', 'alumni', ['mining_enabled'], unique=False)
    op.create_index('idx_alumni_mining_priority', 'alumni', ['mining_priority'], unique=False)
    op.create_index('idx_alumni_mining_status', 'alumni', ['mining_status'], unique=False)
    
    # Set default values for new alumni fields
    op.execute("UPDATE alumni SET mining_status = 'never_mined' WHERE mining_status IS NULL")
    op.execute("UPDATE alumni SET mining_results_count = 0 WHERE mining_results_count IS NULL")
    op.execute("UPDATE alumni SET mining_enabled = true WHERE mining_enabled IS NULL")
    op.execute("UPDATE alumni SET preferred_mining_frequency = 'monthly' WHERE preferred_mining_frequency IS NULL")
    op.execute("UPDATE alumni SET mining_priority = 1 WHERE mining_priority IS NULL")
    op.execute("UPDATE alumni SET consecutive_mining_failures = 0 WHERE consecutive_mining_failures IS NULL")
    op.execute("UPDATE alumni SET mining_consent_granted = false WHERE mining_consent_granted IS NULL")
    op.execute("UPDATE alumni SET data_retention_days = 365 WHERE data_retention_days IS NULL")


def downgrade() -> None:
    """Downgrade schema - Remove alumni mining integration."""
    
    # Drop indexes for alumni mining fields
    op.drop_index('idx_alumni_mining_status', table_name='alumni')
    op.drop_index('idx_alumni_mining_priority', table_name='alumni')
    op.drop_index('idx_alumni_mining_enabled', table_name='alumni')
    op.drop_index('idx_alumni_last_mining_attempt', table_name='alumni')
    
    # Remove new alumni columns
    op.drop_column('alumni', 'data_retention_days')
    op.drop_column('alumni', 'mining_consent_date')
    op.drop_column('alumni', 'mining_consent_granted')
    op.drop_column('alumni', 'consecutive_mining_failures')
    op.drop_column('alumni', 'last_successful_mining')
    op.drop_column('alumni', 'last_mining_attempt')
    op.drop_column('alumni', 'mining_priority')
    op.drop_column('alumni', 'excluded_sources')
    op.drop_column('alumni', 'preferred_mining_frequency')
    op.drop_column('alumni', 'mining_enabled')
    op.drop_column('alumni', 'mining_summary')
    op.drop_column('alumni', 'mining_data_quality_score')
    op.drop_column('alumni', 'mining_results_count')
    op.drop_column('alumni', 'last_mining_activity_id')
    op.drop_column('alumni', 'mining_status')
    
    # Drop mining activities table and its indexes
    op.drop_index('ix_mining_activities_id', table_name='mining_activities')
    op.drop_index('idx_mining_activities_status_priority', table_name='mining_activities')
    op.drop_index('idx_mining_activities_created_at', table_name='mining_activities')
    op.drop_index('idx_mining_activities_alumni_status', table_name='mining_activities')
    op.drop_index('idx_mining_activities_activity_id', table_name='mining_activities')
    op.drop_table('mining_activities')
    
    # Drop the enum type
    op.execute("DROP TYPE IF EXISTS miningactivitystatus")