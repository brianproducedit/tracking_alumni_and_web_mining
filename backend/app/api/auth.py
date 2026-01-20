from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_active_user, require_admin
from app.services.auth_service import AuthService
from app.services.audit_service import AuditService
from app.models.schemas import (
    UserResponse, UserCreate, UserUpdate, Token, LoginRequest, APIResponse
)
from app.models.models import User as UserModel
from typing import List
import logging
from app.core.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=APIResponse)
async def register(user_create: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    auth_service = AuthService(db)
    
    try:
        user = auth_service.create_user(user_create)
        return APIResponse(
            success=True,
            message="User registered successfully",
            data={"user_id": user.id, "username": user.username}
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

logger = logging.getLogger("auth")

@router.post("/login", response_model=Token)
async def login(login_request: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Login and get access token"""
    if settings.DEBUG_REQUEST_LOGS:
        logger.info("login attempt", extra={"username": login_request.username})
    auth_service = AuthService(db)
    try:
        user = auth_service.authenticate_user(login_request.username, login_request.password)
        if not user:
            if settings.DEBUG_REQUEST_LOGS:
                logger.warning("invalid credentials", extra={"username": login_request.username})
            
            # Log failed login attempt
            AuditService.log_authentication(
                db=db,
                action="login_failed",
                username=login_request.username,
                request=request,
                success=False,
                error_message="Invalid credentials"
            )
            
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            if settings.DEBUG_REQUEST_LOGS:
                logger.warning("inactive user", extra={"username": login_request.username, "user_id": user.id})
            
            # Log failed login attempt for inactive user
            AuditService.log_authentication(
                db=db,
                action="login_failed",
                username=login_request.username,
                user=user,
                request=request,
                success=False,
                error_message="Inactive user account"
            )
            
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Inactive user"
            )
        
        token = auth_service.create_access_token_for_user(user)
        
        # Log successful login
        AuditService.log_authentication(
            db=db,
            action="login",
            username=user.username,
            user=user,
            request=request,
            success=True
        )
        
        if settings.DEBUG_REQUEST_LOGS:
            logger.info("login success", extra={"user_id": user.id, "username": user.username})
        return Token(access_token=token, token_type="bearer")
    except HTTPException:
        raise
    except Exception as e:
        # Log unexpected login error
        AuditService.log_authentication(
            db=db,
            action="login_failed",
            username=login_request.username,
            request=request,
            success=False,
            error_message=f"System error: {str(e)}"
        )
        
        logger.exception("login error")
        raise HTTPException(status_code=500, detail="Login failed")

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: UserModel = Depends(get_current_active_user)):
    """Get current user information"""
    return current_user

@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    current_user: UserModel = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update current user information"""
    auth_service = AuthService(db)
    updated_user = auth_service.update_user(current_user.id, user_update)
    return updated_user

@router.post("/change-password", response_model=APIResponse)
async def change_password(
    current_password: str,
    new_password: str,
    current_user: UserModel = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Change current user password"""
    auth_service = AuthService(db)
    
    try:
        auth_service.change_password(current_user.id, current_password, new_password)
        return APIResponse(
            success=True,
            message="Password changed successfully"
        )
    except HTTPException as e:
        raise e

# Admin only endpoints
@router.get("/users", response_model=List[UserResponse])
async def get_all_users(
    skip: int = 0,
    limit: int = 100,
    current_user: UserModel = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get all users (admin only)"""
    users = db.query(UserModel).offset(skip).limit(limit).all()
    return users

@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: int,
    current_user: UserModel = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get user by ID (admin only)"""
    auth_service = AuthService(db)
    user = auth_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user_by_id(
    user_id: int,
    user_update: UserUpdate,
    current_user: UserModel = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update user by ID (admin only)"""
    auth_service = AuthService(db)
    updated_user = auth_service.update_user(user_id, user_update)
    return updated_user

@router.delete("/users/{user_id}", response_model=APIResponse)
async def deactivate_user(
    user_id: int,
    current_user: UserModel = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Deactivate user (admin only)"""
    auth_service = AuthService(db)
    
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    auth_service.deactivate_user(user_id)
    return APIResponse(
        success=True,
        message="User deactivated successfully"
    )