#!/usr/bin/env python3
"""
Create the first SUPER_ADMIN user for the system.
Run this script once to bootstrap the admin hierarchy.
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.orm import Session
from app.core.database import engine, get_db
from app.models.models import User, UserRole, Base
from app.core.security import get_password_hash
from datetime import datetime
import getpass

def create_super_admin():
    """Create the first SUPER_ADMIN user"""
    
    print("🚀 Alumni Tracking System - Super Admin Setup")
    print("=" * 50)
    
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)
    
    # Get database session
    db = next(get_db())
    
    try:
        # Check if any super admin already exists
        existing_super_admin = db.query(User).filter(User.role == UserRole.SUPER_ADMIN).first()
        
        if existing_super_admin:
            print(f"⚠️  Super Admin already exists: {existing_super_admin.username}")
            print("If you need to create another super admin, use the user management API.")
            return
        
        print("Creating the first SUPER_ADMIN user...")
        print()
        
        # Get user input
        full_name = input("Full Name: ").strip()
        if not full_name:
            print("❌ Full name is required")
            return
        
        username = input("Username: ").strip()
        if not username:
            print("❌ Username is required")
            return
        
        email = input("Email: ").strip()
        if not email or "@" not in email:
            print("❌ Valid email is required")
            return
        
        # Check if user already exists
        existing_user = db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        
        if existing_user:
            print(f"❌ User with username '{username}' or email '{email}' already exists")
            return
        
        # Get password securely
        password = getpass.getpass("Password (min 8 characters): ")
        if len(password) < 8:
            print("❌ Password must be at least 8 characters")
            return
        
        password_confirm = getpass.getpass("Confirm Password: ")
        if password != password_confirm:
            print("❌ Passwords do not match")
            return
        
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
        
        print()
        print("✅ SUPER_ADMIN user created successfully!")
        print(f"   👤 Name: {full_name}")
        print(f"   🔑 Username: {username}")
        print(f"   📧 Email: {email}")
        print(f"   🆔 User ID: {super_admin.id}")
        print()
        print("🎯 You can now:")
        print("   • Log in to the system with these credentials")
        print("   • Create other admins and users via the API")
        print("   • Access all system functionality")
        print()
        print("🔐 Keep these credentials secure!")
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error creating super admin: {str(e)}")
    finally:
        db.close()

if __name__ == "__main__":
    create_super_admin()