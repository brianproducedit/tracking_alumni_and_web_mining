#!/usr/bin/env python3
"""
Upgrade existing admin user to SUPER_ADMIN role.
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
from app.models.models import User, UserRole
from datetime import datetime

def upgrade_admin_to_super_admin():
    """Upgrade existing admin to SUPER_ADMIN"""
    
    print("🚀 Upgrading Admin to SUPER_ADMIN")
    print("=" * 35)
    
    db = next(get_db())
    
    try:
        # Find existing admin user
        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
        
        if not admin_user:
            print("❌ No existing admin user found")
            return
        
        print(f"📋 Found existing admin user:")
        print(f"   👤 Name: {admin_user.full_name}")
        print(f"   🔑 Username: {admin_user.username}")
        print(f"   📧 Email: {admin_user.email}")
        print(f"   🆔 ID: {admin_user.id}")
        
        # Upgrade to SUPER_ADMIN using direct SQL to avoid enum issues
        with engine.connect() as conn:
            result = conn.execute(
                text("UPDATE users SET role = 'super_admin', updated_at = :updated_at WHERE id = :user_id"),
                {"updated_at": datetime.utcnow(), "user_id": admin_user.id}
            )
            conn.commit()
        
        # Refresh the user object
        db.refresh(admin_user)
        
        print(f"\n✅ Successfully upgraded to SUPER_ADMIN!")
        print(f"   🎯 Role: {admin_user.role}")
        print(f"   📅 Updated: {admin_user.updated_at}")
        
        print(f"\n🔐 Login Credentials:")
        print(f"   Username: {admin_user.username}")
        print(f"   Password: [Use existing password]")
        
        print(f"\n🎯 SUPER_ADMIN can now:")
        print(f"   • Create and manage all users")
        print(f"   • Assign roles to other users")
        print(f"   • Access all system functionality")
        print(f"   • Manage GPS consent settings")
        
        return admin_user
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error upgrading admin: {str(e)}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    upgrade_admin_to_super_admin()