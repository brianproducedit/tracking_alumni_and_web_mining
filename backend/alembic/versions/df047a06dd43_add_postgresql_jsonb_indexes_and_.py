"""Add PostgreSQL JSONB indexes and optimizations

Revision ID: df047a06dd43
Revises: 9d17d2349a89
Create Date: 2025-09-19 23:53:33.453536

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'df047a06dd43'
down_revision: Union[str, Sequence[str], None] = '9d17d2349a89'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema with PostgreSQL-specific optimizations."""
    
    # Only apply these changes if we're using PostgreSQL
    connection = op.get_bind()
    if connection.dialect.name == 'postgresql':
        
        # Convert JSON columns to JSONB for better performance
        op.execute("ALTER TABLE alumni ALTER COLUMN skills TYPE JSONB USING skills::jsonb")
        op.execute("ALTER TABLE alumni ALTER COLUMN web_data TYPE JSONB USING web_data::jsonb")
        op.execute("ALTER TABLE events ALTER COLUMN pickup_locations TYPE JSONB USING pickup_locations::jsonb")
        op.execute("ALTER TABLE web_scraping_logs ALTER COLUMN data_extracted TYPE JSONB USING data_extracted::jsonb")
        op.execute("ALTER TABLE alumni_employment ALTER COLUMN skills_used TYPE JSONB USING skills_used::jsonb")
        op.execute("ALTER TABLE alumni_employment ALTER COLUMN achievements TYPE JSONB USING achievements::jsonb")
        op.execute("ALTER TABLE alumni_education ALTER COLUMN activities TYPE JSONB USING activities::jsonb")
        
        # Create GIN indexes for JSONB columns for fast queries
        op.execute("CREATE INDEX IF NOT EXISTS idx_alumni_skills_gin ON alumni USING GIN (skills)")
        op.execute("CREATE INDEX IF NOT EXISTS idx_alumni_web_data_gin ON alumni USING GIN (web_data)")
        op.execute("CREATE INDEX IF NOT EXISTS idx_scraping_data_gin ON web_scraping_logs USING GIN (data_extracted)")
        
        # Create full-text search index for alumni names (PostgreSQL specific)
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_alumni_fulltext 
            ON alumni USING GIN (
                to_tsvector('english', 
                    COALESCE(first_name, '') || ' ' || 
                    COALESCE(last_name, '') || ' ' || 
                    COALESCE(reg_number, '') || ' ' ||
                    COALESCE(current_company, '')
                )
            )
        """)
        
        # Create partial indexes for active records
        op.execute("CREATE INDEX IF NOT EXISTS idx_alumni_active ON alumni (id) WHERE scraping_enabled = true")
        op.execute("CREATE INDEX IF NOT EXISTS idx_vehicles_active ON vehicles (id) WHERE is_active = true")
        
        # Create indexes for geospatial queries on vehicle tracking
        # Note: Requires PostGIS extension for advanced spatial queries
        # For now, using simple coordinate-based index
        op.execute("""
            CREATE INDEX IF NOT EXISTS idx_vehicle_tracking_location_coords 
            ON vehicle_tracking (latitude, longitude)
        """)


def downgrade() -> None:
    """Downgrade schema."""
    
    connection = op.get_bind()
    if connection.dialect.name == 'postgresql':
        
        # Drop PostgreSQL-specific indexes
        op.execute("DROP INDEX IF EXISTS idx_alumni_skills_gin")
        op.execute("DROP INDEX IF EXISTS idx_alumni_web_data_gin")
        op.execute("DROP INDEX IF EXISTS idx_scraping_data_gin")
        op.execute("DROP INDEX IF EXISTS idx_alumni_fulltext")
        op.execute("DROP INDEX IF EXISTS idx_alumni_active")
        op.execute("DROP INDEX IF EXISTS idx_vehicles_active")
        op.execute("DROP INDEX IF EXISTS idx_vehicle_tracking_location_coords")
        
        # Convert JSONB back to JSON
        op.execute("ALTER TABLE alumni ALTER COLUMN skills TYPE JSON USING skills::json")
        op.execute("ALTER TABLE alumni ALTER COLUMN web_data TYPE JSON USING web_data::json")
        op.execute("ALTER TABLE events ALTER COLUMN pickup_locations TYPE JSON USING pickup_locations::json")
        op.execute("ALTER TABLE web_scraping_logs ALTER COLUMN data_extracted TYPE JSON USING data_extracted::json")
        op.execute("ALTER TABLE alumni_employment ALTER COLUMN skills_used TYPE JSON USING skills_used::json")
        op.execute("ALTER TABLE alumni_employment ALTER COLUMN achievements TYPE JSON USING achievements::json")
        op.execute("ALTER TABLE alumni_education ALTER COLUMN activities TYPE JSON USING activities::json")
