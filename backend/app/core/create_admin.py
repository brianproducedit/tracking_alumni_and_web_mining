from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.models import User, UserRole
from app.core.security import get_password_hash
import logging
logger = logging.getLogger("bootstrap")

def create_default_admin():
    """Create default admin user"""
    db = SessionLocal()
    
    try:
        # First, let's just create a regular admin user
        admin_user = db.query(User).filter(User.username == "admin").first()
        if not admin_user:
            # Create admin user
            admin_user = User(
                email="admin@university.edu.zw",
                username="admin",
                hashed_password=get_password_hash("admin123"),
                full_name="System Administrator",
                role=UserRole.ADMIN,
                is_active=True
            )
            db.add(admin_user)
            logger.info("Admin user created")
            logger.info("Username: admin, Password: admin123 (change immediately)")
        else:
            logger.info("Admin user already exists")
        
        db.commit()
        logger.info("Default admin user setup completed")
        
    except Exception as e:
        logger.exception("Error creating admin user")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_default_admin()