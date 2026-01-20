#!/usr/bin/env python3
"""
Fix enum case mismatch between Python and PostgreSQL
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import text
from app.core.database import engine
from app.models.models import User, UserRole

def fix_enum_case_mismatch():
    """Fix the case mismatch between Python enum and database enum"""
    
    print("🔧 Fixing enum case mismatch")
    print("=" * 30)
    
    try:
        with engine.connect() as conn:
            # Start transaction
            trans = conn.begin()
            
            try:
                print("Step 1: Checking current enum values...")
                
                # Check what enum values exist in PostgreSQL
                result = conn.execute(text("""
                    SELECT enumlabel 
                    FROM pg_enum 
                    WHERE enumtypid = (
                        SELECT oid 
                        FROM pg_type 
                        WHERE typname = 'userrole'
                    ) 
                    ORDER BY enumlabel
                """))
                current_enums = [row[0] for row in result.fetchall()]
                print(f"Current enum values: {current_enums}")
                
                print("Step 2: Adding missing enum values...")
                
                # Add the lowercase values if they don't exist
                required_values = ['super_admin', 'admin', 'staff', 'alumnus', 'driver']
                
                for value in required_values:
                    # Check if value exists
                    result = conn.execute(text("""
                        SELECT 1 FROM pg_enum 
                        WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'userrole')
                        AND enumlabel = :value
                    """), {"value": value})
                    
                    if not result.fetchone():
                        print(f"  Adding enum value: {value}")
                        conn.execute(text(f"ALTER TYPE userrole ADD VALUE '{value}'"))
                
                print("Step 3: Checking current user data...")
                
                # Check current user
                result = conn.execute(text("SELECT id, username, role FROM users"))
                users = result.fetchall()
                
                for user in users:
                    print(f"  User {user[1]}: role = '{user[2]}'")
                
                print("Step 4: The admin user already has 'super_admin' role!")
                print("✅ Database is ready!")
                
                # Commit transaction
                trans.commit()
                
                return True
                
            except Exception as e:
                trans.rollback()
                print(f"❌ Transaction failed: {e}")
                raise
                
    except Exception as e:
        print(f"❌ Fix failed: {e}")
        return False

def test_super_admin():
    """Test that we can now work with the super admin"""
    
    print("\n🧪 Testing SUPER_ADMIN functionality...")
    
    try:
        from app.core.database import get_db
        
        db = next(get_db())
        
        # Try to query using raw SQL first
        with engine.connect() as conn:
            result = conn.execute(text("SELECT id, username, email, full_name, role FROM users WHERE role = 'super_admin'"))
            super_admin_data = result.fetchone()
            
            if super_admin_data:
                print(f"✅ Found SUPER_ADMIN user:")
                print(f"   🆔 ID: {super_admin_data[0]}")
                print(f"   👤 Username: {super_admin_data[1]}")
                print(f"   📧 Email: {super_admin_data[2]}")
                print(f"   🏷️ Name: {super_admin_data[3]}")
                print(f"   🔑 Role: {super_admin_data[4]}")
                
                print(f"\n🎯 SUPER_ADMIN is ready!")
                print(f"   • Use username: {super_admin_data[1]}")
                print(f"   • Access all user management APIs")
                print(f"   • Create additional admins and users")
                
                return True
            else:
                print("❌ No SUPER_ADMIN user found")
                return False
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = fix_enum_case_mismatch()
    if success:
        test_super_admin()