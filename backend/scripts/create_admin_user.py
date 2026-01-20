"""
Create admin user for testing
"""
import sys
import os
# Add the parent directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import asyncio
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.models import User, UserRole
from sqlalchemy.exc import IntegrityError

def create_admin_user():
    db = SessionLocal()
    try:
        # Check if admin user already exists
        existing_user = db.query(User).filter(User.username == "admin@university.edu").first()
        if existing_user:
            print("Admin user already exists!")
            return existing_user
        
        # Create admin user
        admin_user = User(
            username="admin@university.edu",
            email="admin@university.edu", 
            hashed_password=get_password_hash("admin123"),
            full_name="Admin User",
            role=UserRole.ADMIN.value,
            is_active=True
        )
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print(f"✅ Admin user created successfully!")
        print(f"Username: {admin_user.username}")
        print(f"Email: {admin_user.email}")
        print(f"Role: {admin_user.role}")
        print(f"ID: {admin_user.id}")
        
        return admin_user
        
    except IntegrityError as e:
        db.rollback()
        print(f"❌ Error creating admin user: {e}")
        return None
    except Exception as e:
        db.rollback()
        print(f"❌ Unexpected error: {e}")
        return None
    finally:
        db.close()

if __name__ == "__main__":
    create_admin_user()