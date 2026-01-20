#!/usr/bin/env python3
"""
Database inspection and user role fix
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import text, inspect
from app.core.database import engine, get_db
from app.models.models import User, UserRole

def inspect_database():
    """Inspect database structure"""
    
    print("🔍 Database Inspection")
    print("=" * 25)
    
    print(f"Database URL: {engine.url}")
    
    inspector = inspect(engine)
    
    # Check if users table exists
    tables = inspector.get_table_names()
    print(f"Tables: {tables}")
    
    if 'users' in tables:
        # Get column info for users table
        columns = inspector.get_columns('users')
        print(f"\nUsers table columns:")
        for col in columns:
            print(f"  {col['name']}: {col['type']}")
    
    # Check existing users
    db = next(get_db())
    try:
        users = db.query(User).all()
        print(f"\nExisting users ({len(users)}):")
        for user in users:
            print(f"  {user.id}: {user.username} ({user.role}) - {user.email}")
    except Exception as e:
        print(f"Error querying users: {e}")
    finally:
        db.close()

def simple_role_update():
    """Simple approach to update user role"""
    
    print("\n🔧 Updating user role...")
    
    try:
        # Direct SQL approach
        with engine.connect() as conn:
            # First, let's see what's in the database
            result = conn.execute(text("SELECT id, username, role FROM users WHERE username = 'admin'"))
            admin_data = result.fetchone()
            
            if admin_data:
                print(f"Found admin user: ID={admin_data[0]}, Role={admin_data[2]}")
                
                # Update using the exact enum value
                update_result = conn.execute(
                    text("UPDATE users SET role = 'SUPER_ADMIN' WHERE username = 'admin'")
                )
                conn.commit()
                
                # Verify update
                result = conn.execute(text("SELECT id, username, role FROM users WHERE username = 'admin'"))
                updated_data = result.fetchone()
                print(f"Updated admin user: ID={updated_data[0]}, Role={updated_data[2]}")
                
                return True
            else:
                print("No admin user found")
                return False
                
    except Exception as e:
        print(f"SQL update error: {e}")
        return False

if __name__ == "__main__":
    inspect_database()
    simple_role_update()