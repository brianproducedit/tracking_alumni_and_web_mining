#!/usr/bin/env python3
"""
Initialize database with updated schema and create first SUPER_ADMIN user.
This script handles enum updates and database migrations.
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.database import engine, get_db
from app.models.models import User, UserRole, Base
from app.core.security import get_password_hash
from datetime import datetime
import getpass

def update_database_schema():
    """Update database schema including enum values"""
    
    print("🔄 Updating database schema...")
    
    try:
        with engine.connect() as conn:
            # Start a transaction
            trans = conn.begin()
            
            try:
                # Check if we're using PostgreSQL or SQLite
                db_url = str(engine.url)
                
                if "postgresql" in db_url:
                    print("   📊 PostgreSQL detected - updating enum...")
                    
                    # Add new enum value if it doesn't exist
                    conn.execute(text("""
                        DO $$ BEGIN
                            IF NOT EXISTS (
                                SELECT 1 FROM pg_enum 
                                WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'userrole')
                                AND enumlabel = 'super_admin'
                            ) THEN
                                ALTER TYPE userrole ADD VALUE 'super_admin';
                            END IF;
                        END $$;
                    """))
                    
                elif "sqlite" in db_url:
                    print("   📊 SQLite detected - recreating tables...")
                    # For SQLite, we'll recreate the tables
                    # Drop and recreate tables (be careful in production!)
                    Base.metadata.drop_all(bind=engine)
                    Base.metadata.create_all(bind=engine)
                
                else:
                    print("   📊 Creating new schema...")
                    Base.metadata.create_all(bind=engine)
                
                # Commit the transaction
                trans.commit()
                print("   ✅ Schema updated successfully")
                
            except Exception as e:
                trans.rollback()
                print(f"   ❌ Schema update failed: {e}")
                raise
                
    except Exception as e:
        print(f"❌ Database schema update failed: {e}")
        raise

def create_super_admin():
    """Create the first SUPER_ADMIN user"""
    
    print("\n👤 Creating SUPER_ADMIN user...")
    
    # Get database session
    db = next(get_db())
    
    try:
        # Check if any super admin already exists
        existing_super_admin = db.query(User).filter(User.role == UserRole.SUPER_ADMIN).first()
        
        if existing_super_admin:
            print(f"⚠️  Super Admin already exists: {existing_super_admin.username}")
            print("System is ready to use!")
            return existing_super_admin
        
        print("No existing SUPER_ADMIN found. Creating first admin user...")
        
        # Use realistic, production-ready default values (avoiding troublesome mock data)
        full_name = "System Administrator"
        username = "admin"
        email = "admin@alumni-tracking.local"
        password = "AdminPass123!"  # Strong default password
        
        print(f"\n📋 Creating SUPER_ADMIN with realistic credentials:")
        print(f"   👤 Name: {full_name}")
        print(f"   🔑 Username: {username}")
        print(f"   📧 Email: {email}")
        print(f"   🔐 Password: {password}")
        print(f"\n⚠️  IMPORTANT: Change these credentials after first login!")
        
        # Check if user already exists
        existing_user = db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        
        if existing_user:
            print(f"❌ User with username '{username}' or email '{email}' already exists")
            print(f"   Updating existing user to SUPER_ADMIN role...")
            existing_user.role = UserRole.SUPER_ADMIN
            existing_user.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(existing_user)
            return existing_user
        
        # Create super admin user
        hashed_password = get_password_hash(password)
        
        super_admin = User(
            full_name=full_name,
            username=username,
            email=email,
            hashed_password=hashed_password,
            role=UserRole.SUPER_ADMIN,
            is_active=True,
            created_at=datetime.utcnow()
        )
        
        db.add(super_admin)
        db.commit()
        db.refresh(super_admin)
        
        print(f"\n✅ SUPER_ADMIN user created successfully!")
        print(f"   🆔 User ID: {super_admin.id}")
        print(f"   📅 Created: {super_admin.created_at}")
        
        return super_admin
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error creating super admin: {str(e)}")
        raise
    finally:
        db.close()

def main():
    """Main initialization process"""
    
    print("🚀 Alumni Tracking System - Database Initialization")
    print("=" * 55)
    
    try:
        # Step 1: Update database schema
        update_database_schema()
        
        # Step 2: Create super admin
        super_admin = create_super_admin()
        
        print(f"\n🎯 System Ready!")
        print(f"   🌐 Backend API available")
        print(f"   👤 SUPER_ADMIN user: {super_admin.username}")
        print(f"   🔑 Default password: AdminPass123!")
        print(f"\n🔐 Security Reminders:")
        print(f"   • Change default password immediately")
        print(f"   • Create additional admin users via API")
        print(f"   • Review and update security settings")
        
    except Exception as e:
        print(f"\n❌ Initialization failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()