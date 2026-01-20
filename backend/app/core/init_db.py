from sqlalchemy import create_engine
from app.core.config import settings
from app.models.models import Base
from app.core.database import engine
import logging
logger = logging.getLogger("db.migration")

def create_tables():
    """Create all database tables"""
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")

def drop_tables():
    """Drop all database tables"""
    Base.metadata.drop_all(bind=engine)
    logger.warning("Database tables dropped successfully")

if __name__ == "__main__":
    # For development, we'll use SQLite
    logger.info(f"Creating tables with database: {settings.DATABASE_URL}")
    create_tables()