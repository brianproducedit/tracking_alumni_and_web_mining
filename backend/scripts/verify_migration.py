#!/usr/bin/env python3
"""
PostgreSQL Migration Verification Script
Verifies that the migration setup is working correctly
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))

def test_imports():
    """Test that all imports work correctly"""
    print("🔍 Testing imports...")
    try:
        from app.models.models import Base, Alumni, Vehicle, VehicleTracking
        from app.core.config import settings
        from app.core.database import get_db
        print("✅ All imports successful")
        return True
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

def test_configuration():
    """Test configuration settings"""
    print("\\n🔧 Testing configuration...")
    try:
        from app.core.config import settings
        
        print(f"Database URL: {settings.DATABASE_URL}")
        
        if settings.DATABASE_URL.startswith('postgresql'):
            print("✅ PostgreSQL configuration detected")
        elif settings.DATABASE_URL.startswith('sqlite'):
            print("⚠️  SQLite configuration detected")
        else:
            print("❌ Unknown database configuration")
            return False
        
        return True
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_models():
    """Test model definitions"""
    print("\\n📊 Testing models...")
    try:
        from app.models.models import Base, Alumni, JsonType
        
        # Check that JsonType function works
        json_type = JsonType()
        print(f"JSON type: {json_type}")
        
        # Check table definitions
        tables = Base.metadata.tables.keys()
        print(f"Defined tables: {list(tables)}")
        
        expected_tables = ['users', 'alumni', 'vehicles', 'vehicle_tracking', 'events', 'event_registrations', 'web_scraping_logs']
        
        for table in expected_tables:
            if table in tables:
                print(f"✅ {table} table defined")
            else:
                print(f"❌ {table} table missing")
                return False
        
        return True
    except Exception as e:
        print(f"❌ Model test failed: {e}")
        return False

def test_alembic():
    """Test Alembic setup"""
    print("\\n🔄 Testing Alembic setup...")
    try:
        import subprocess
        
        # Check if alembic.ini exists
        if Path("alembic.ini").exists():
            print("✅ alembic.ini found")
        else:
            print("❌ alembic.ini not found")
            return False
        
        # Check if alembic directory exists
        if Path("alembic").exists():
            print("✅ alembic directory found")
        else:
            print("❌ alembic directory not found")
            return False
        
        # Check migrations directory
        versions_dir = Path("alembic/versions")
        if versions_dir.exists():
            migrations = list(versions_dir.glob("*.py"))
            print(f"✅ Found {len(migrations)} migration files")
            for migration in migrations:
                print(f"  - {migration.name}")
        else:
            print("❌ Versions directory not found")
            return False
        
        return True
    except Exception as e:
        print(f"❌ Alembic test failed: {e}")
        return False

def main():
    """Main verification function"""
    print("🐘 PostgreSQL Migration Verification")
    print("=" * 50)
    
    tests = [
        ("Imports", test_imports),
        ("Configuration", test_configuration), 
        ("Models", test_models),
        ("Alembic", test_alembic)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        if test_func():
            passed += 1
        print()
    
    print("📋 Summary")
    print("-" * 20)
    print(f"Passed: {passed}/{total}")
    
    if passed == total:
        print("\\n🎉 All tests passed! Migration setup is ready.")
        print("\\n📋 Next steps:")
        print("1. Install PostgreSQL if not already installed")
        print("2. Run: python setup_postgresql.py")
        print("3. Or manually create database and run: alembic upgrade head")
    else:
        print("\\n❌ Some tests failed. Please fix the issues above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)