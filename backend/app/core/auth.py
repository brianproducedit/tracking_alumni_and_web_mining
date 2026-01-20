from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_token
from app.models.models import User, UserRole
from app.models.schemas import TokenData
from typing import Optional

# Security scheme
security = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """Get the current authenticated user"""
    token = credentials.credentials
    payload = verify_token(token)
    
    username: str = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )
    
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    return user

def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Get current active user"""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def require_roles(allowed_roles: list):
    """Dependency factory for multi-role access control with SUPER_ADMIN override"""
    def role_checker(current_user: User = Depends(get_current_active_user)) -> User:
        # SUPER_ADMIN has access to everything
        if current_user.role == "super_admin":
            return current_user
            
        # Convert enum roles to string values for comparison
        allowed_role_strings = []
        for role in allowed_roles:
            if hasattr(role, 'value'):
                allowed_role_strings.append(role.value)
            else:
                allowed_role_strings.append(str(role))
        
        if current_user.role not in allowed_role_strings:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(allowed_role_strings)}"
            )
        return current_user
    return role_checker

def require_role(required_role: UserRole):
    """Dependency factory for role-based access control with SUPER_ADMIN override"""
    def role_checker(current_user: User = Depends(get_current_active_user)) -> User:
        # SUPER_ADMIN has access to everything
        if current_user.role == "super_admin":
            return current_user
        
        # Convert enum role to string value for comparison    
        required_role_string = required_role.value if hasattr(required_role, 'value') else str(required_role)
        if current_user.role != required_role_string:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        return current_user
    return role_checker

def require_admin_or_super_admin(current_user: User = Depends(get_current_active_user)) -> User:
    """Require admin or super admin role"""
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

def require_super_admin(current_user: User = Depends(get_current_active_user)) -> User:
    """Require super admin role only"""
    if current_user.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin access required"
        )
    return current_user

def require_admin(current_user: User = Depends(get_current_active_user)) -> User:
    """Require admin role (includes SUPER_ADMIN)"""
    if current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

def require_staff_or_admin(current_user: User = Depends(get_current_active_user)) -> User:
    """Require staff, admin, or super admin role"""
    if current_user.role not in ["staff", "admin", "super_admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff or admin access required"
        )
    return current_user

# Optional authentication (for public endpoints that can benefit from user context)
def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Get current user if authenticated, None otherwise"""
    if not credentials:
        return None
    
    try:
        return get_current_user(credentials, db)
    except HTTPException:
        return None