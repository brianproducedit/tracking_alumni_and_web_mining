#!/usr/bin/env python3
"""
Database migration script to add audit_logs table
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.core.config import settings
from app.models.models import Base, AuditLog
from app.core.database import engine

def create_audit_tables():
    """Create audit-related database tables"""
    try:
        print("Creating audit_logs table...")
        
        # Create all tables (will skip existing ones)
        Base.metadata.create_all(bind=engine)
        
        print("✅ Audit tables created successfully!")
        
        # Test the table by checking its structure
        with engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM audit_logs"))
            count = result.scalar()
            print(f"✅ Audit logs table is ready (current count: {count})")
            
    except Exception as e:
        print(f"❌ Error creating audit tables: {e}")
        raise

if __name__ == "__main__":
    create_audit_tables()