#!/usr/bin/env python3
"""
PostgreSQL Setup Script for Alumni Tracking System
This script helps set up PostgreSQL database and run migrations
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def check_postgresql_installed():
    """Check if PostgreSQL is installed and accessible"""
    try:
        result = subprocess.run(['psql', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ PostgreSQL found: {result.stdout.strip()}")
            return True
        else:
            print("❌ PostgreSQL not found in PATH")
            return False
    except FileNotFoundError:
        print("❌ PostgreSQL not installed or not in PATH")
        return False

def install_postgresql_instructions():
    """Provide PostgreSQL installation instructions"""
    system = platform.system().lower()
    
    print("\\n📦 PostgreSQL Installation Instructions:")
    print("=" * 50)
    
    if system == "windows":
        print("For Windows:")
        print("1. Download PostgreSQL installer from: https://www.postgresql.org/download/windows/")
        print("2. Run the installer and follow the setup wizard")
        print("3. During installation, remember the password you set for 'postgres' user")
        print("4. Add PostgreSQL bin directory to your PATH (usually C:\\Program Files\\PostgreSQL\\15\\bin)")
        print("5. Restart your command prompt/PowerShell")
        
    elif system == "darwin":  # macOS
        print("For macOS:")
        print("Option 1 - Using Homebrew:")
        print("  brew install postgresql")
        print("  brew services start postgresql")
        print("\\nOption 2 - Using Postgres.app:")
        print("  Download from: https://postgresapp.com/")
        
    else:  # Linux
        print("For Ubuntu/Debian:")
        print("  sudo apt update")
        print("  sudo apt install postgresql postgresql-contrib")
        print("  sudo systemctl start postgresql")
        print("  sudo systemctl enable postgresql")
        print("\\nFor CentOS/RHEL:")
        print("  sudo yum install postgresql postgresql-server")
        print("  sudo postgresql-setup initdb")
        print("  sudo systemctl start postgresql")

def create_database_and_user():
    """Create database and user for the application"""
    print("\\n🔧 Setting up PostgreSQL database and user...")
    
    commands = [
        "-- Connect to PostgreSQL as superuser and run these commands:",
        "-- psql -U postgres",
        "",
        "CREATE DATABASE alumni_tracking;",
        "CREATE USER alumni_user WITH ENCRYPTED PASSWORD 'alumni_password_123';",
        "GRANT ALL PRIVILEGES ON DATABASE alumni_tracking TO alumni_user;",
        "ALTER USER alumni_user CREATEDB;",  # Allow user to create databases for testing
        "",
        "-- Grant additional permissions",
        "\\c alumni_tracking",
        "GRANT ALL ON SCHEMA public TO alumni_user;",
        "GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO alumni_user;",
        "GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO alumni_user;",
        "",
        "-- Exit PostgreSQL",
        "\\q"
    ]
    
    print("\\n📋 Run these SQL commands in PostgreSQL:")
    print("-" * 40)
    for cmd in commands:
        print(cmd)
    print("-" * 40)

def setup_environment_file():
    """Set up the .env file with PostgreSQL configuration"""
    env_path = Path(".env")
    env_example_path = Path(".env.example")
    
    # Database URL with the created user
    postgresql_url = "postgresql://alumni_user:alumni_password_123@localhost:5432/alumni_tracking"
    
    if env_path.exists():
        print(f"\\n📝 .env file already exists")
        with open(env_path, 'r') as f:
            content = f.read()
        
        if "postgresql://" in content:
            print("✅ PostgreSQL URL already configured in .env")
        else:
            print("⚠️  Updating .env file with PostgreSQL URL")
            # Replace SQLite URL with PostgreSQL URL
            content = content.replace(
                "DATABASE_URL=sqlite:///./alumni_tracking.db",
                f"DATABASE_URL={postgresql_url}"
            )
            with open(env_path, 'w') as f:
                f.write(content)
    else:
        print("\\n📝 Creating .env file from example...")
        if env_example_path.exists():
            with open(env_example_path, 'r') as f:
                content = f.read()
            
            # Replace with actual PostgreSQL URL
            content = content.replace(
                "DATABASE_URL=postgresql://postgres:password@localhost:5432/alumni_tracking",
                f"DATABASE_URL={postgresql_url}"
            )
            
            with open(env_path, 'w') as f:
                f.write(content)
            print("✅ Created .env file with PostgreSQL configuration")
        else:
            print("❌ .env.example file not found")

def run_migrations():
    """Run Alembic migrations"""
    print("\\n🚀 Running database migrations...")
    
    try:
        # Run migrations
        result = subprocess.run(['alembic', 'upgrade', 'head'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Migrations completed successfully")
            print(result.stdout)
        else:
            print("❌ Migration failed:")
            print(result.stderr)
            return False
    except FileNotFoundError:
        print("❌ Alembic not found. Make sure it's installed:")
        print("pip install alembic")
        return False
    
    return True

def test_connection():
    """Test database connection"""
    print("\\n🔌 Testing database connection...")
    
    try:
        import sys
        sys.path.append('.')
        
        from app.core.config import settings
        from sqlalchemy import create_engine, text
        
        engine = create_engine(settings.DATABASE_URL)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.fetchone()[0]
            print(f"✅ Successfully connected to PostgreSQL")
            print(f"Database version: {version}")
        
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🐘 Alumni Tracking System - PostgreSQL Setup")
    print("=" * 50)
    
    # Step 1: Check if PostgreSQL is installed
    if not check_postgresql_installed():
        install_postgresql_instructions()
        print("\\n❗ Please install PostgreSQL first, then run this script again.")
        return
    
    # Step 2: Database setup instructions
    create_database_and_user()
    
    # Wait for user confirmation
    input("\\n⏳ Press Enter after you have created the database and user...")
    
    # Step 3: Set up environment file
    setup_environment_file()
    
    # Step 4: Test connection
    if not test_connection():
        print("\\n❌ Please check your database configuration and try again.")
        return
    
    # Step 5: Run migrations
    if not run_migrations():
        print("\\n❌ Please fix migration errors and try again.")
        return
    
    print("\\n🎉 PostgreSQL setup completed successfully!")
    print("\\n📋 Summary:")
    print("✅ PostgreSQL is installed and accessible")
    print("✅ Database and user created")
    print("✅ Environment file configured") 
    print("✅ Database connection tested")
    print("✅ Migrations applied")
    print("\\n🚀 You can now start the application with PostgreSQL!")
    print("\\n💡 Useful commands:")
    print("  • Start server: python main.py")
    print("  • Connect to DB: psql -U alumni_user -d alumni_tracking")
    print("  • Run migrations: alembic upgrade head")
    print("  • Create new migration: alembic revision --autogenerate -m 'description'")

if __name__ == "__main__":
    main()