#!/usr/bin/env python3
"""
Data Migration Script: SQLite to PostgreSQL
Migrates existing data from SQLite database to PostgreSQL
"""

import os
import sys
import sqlite3
import psycopg2
import json
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings
from app.models.models import Base

def create_postgresql_database():
    """Create PostgreSQL database if it doesn't exist"""
    # Parse database URL to get connection details
    db_url = settings.DATABASE_URL
    if not db_url.startswith('postgresql'):
        print("Database URL is not PostgreSQL. Skipping database creation.")
        return False
    
    # Extract database name and connection details
    # Format: postgresql://user:password@host:port/database
    import urllib.parse
    parsed = urllib.parse.urlparse(db_url)
    
    # Connect to PostgreSQL server (not to specific database)
    server_url = f"postgresql://{parsed.username}:{parsed.password}@{parsed.hostname}:{parsed.port}/postgres"
    
    try:
        engine = create_engine(server_url)
        with engine.connect() as conn:
            # Terminate existing connections to the database
            conn.execute(text(f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '{parsed.path[1:]}' AND pid <> pg_backend_pid()"))
            conn.commit()
            
            # Create database if it doesn't exist
            result = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname = '{parsed.path[1:]}'"))
            if not result.fetchone():
                conn.execute(text(f"CREATE DATABASE {parsed.path[1:]}"))
                conn.commit()
                print(f"Created PostgreSQL database: {parsed.path[1:]}")
            else:
                print(f"PostgreSQL database already exists: {parsed.path[1:]}")
        
        return True
        
    except Exception as e:
        print(f"Error creating PostgreSQL database: {e}")
        return False

def migrate_data():
    """Migrate data from SQLite to PostgreSQL"""
    
    # Check if SQLite database exists
    sqlite_path = "alumni_tracking.db"
    if not os.path.exists(sqlite_path):
        print(f"SQLite database not found: {sqlite_path}")
        print("No existing data to migrate.")
        return True
    
    try:
        # Create PostgreSQL database
        if not create_postgresql_database():
            return False
        
        # Create PostgreSQL engine and tables
        pg_engine = create_engine(settings.DATABASE_URL)
        Base.metadata.create_all(bind=pg_engine)
        print("Created PostgreSQL tables")
        
        # Connect to SQLite
        sqlite_conn = sqlite3.connect(sqlite_path)
        sqlite_conn.row_factory = sqlite3.Row  # Enable column access by name
        
        # Connect to PostgreSQL
        pg_session = sessionmaker(bind=pg_engine)()
        
        # Tables to migrate (in dependency order)
        tables_to_migrate = [
            'users',
            'alumni', 
            'vehicles',
            'vehicle_tracking',
            'events',
            'event_registrations',
            'web_scraping_logs',
            'alumni_contacts',
            'alumni_employment',
            'alumni_education'
        ]
        
        for table_name in tables_to_migrate:
            try:
                print(f"Migrating table: {table_name}")
                
                # Get data from SQLite
                cursor = sqlite_conn.execute(f"SELECT * FROM {table_name}")
                rows = cursor.fetchall()
                
                if not rows:
                    print(f"  No data found in {table_name}")
                    continue
                
                # Get column names
                columns = [description[0] for description in cursor.description]
                
                # Prepare PostgreSQL insert statement
                placeholders = ', '.join(['%s'] * len(columns))
                column_names = ', '.join(columns)
                insert_sql = f"INSERT INTO {table_name} ({column_names}) VALUES ({placeholders})"
                
                # Convert and insert data
                migrated_count = 0
                for row in rows:
                    # Convert row to list and handle JSON fields
                    row_data = []
                    for i, value in enumerate(row):
                        # Convert JSON strings to proper format
                        if columns[i] in ['skills', 'web_data', 'pickup_locations', 'data_extracted', 'skills_used', 'achievements', 'activities']:
                            if value and isinstance(value, str):
                                try:
                                    # Parse JSON string
                                    value = json.loads(value)
                                except json.JSONDecodeError:
                                    # If not valid JSON, keep as is
                                    pass
                        row_data.append(value)
                    
                    # Insert into PostgreSQL
                    pg_session.execute(text(insert_sql), row_data)
                    migrated_count += 1
                
                pg_session.commit()
                print(f"  Migrated {migrated_count} records from {table_name}")
                
            except Exception as e:
                print(f"  Error migrating {table_name}: {e}")
                pg_session.rollback()
                continue
        
        sqlite_conn.close()
        pg_session.close()
        
        print("\\nData migration completed successfully!")
        print(f"SQLite database backed up as: {sqlite_path}.backup")
        
        # Backup SQLite database
        import shutil
        shutil.copy2(sqlite_path, f"{sqlite_path}.backup")
        
        return True
        
    except Exception as e:
        print(f"Migration failed: {e}")
        return False

def main():
    """Main migration function"""
    print("Alumni Tracking System - Database Migration")
    print("=" * 50)
    print(f"Source: SQLite (alumni_tracking.db)")
    print(f"Target: {settings.DATABASE_URL}")
    print()
    
    # Check if we're actually migrating to PostgreSQL
    if not settings.DATABASE_URL.startswith('postgresql'):
        print("Database URL is not PostgreSQL. No migration needed.")
        return
    
    print("Starting data migration...")
    
    if migrate_data():
        print("\\n✅ Migration completed successfully!")
        print("\\nNext steps:")
        print("1. Run: alembic upgrade head")
        print("2. Test the application with PostgreSQL")
        print("3. Update your .env file to use PostgreSQL URL")
    else:
        print("\\n❌ Migration failed. Please check the errors above.")

if __name__ == "__main__":
    main()