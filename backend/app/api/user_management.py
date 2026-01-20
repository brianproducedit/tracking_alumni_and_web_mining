from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, Integer, case
from typing import List, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.core.auth import get_current_user, require_roles, require_super_admin
from app.models.models import User, UserRole
from app.models.schemas import UserCreate, UserUpdate, UserResponse, UserRole as UserRoleSchema
from app.core.security import get_password_hash
from app.services.audit_service import AuditService
from datetime import datetime
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# Bulk operation schemas
class BulkUserOperationRequest(BaseModel):
    user_ids: List[int]

class BulkRoleChangeRequest(BaseModel):
    user_ids: List[int]
    role: str

class BulkOperationResponse(BaseModel):
    success: bool
    message: str
    processed_count: int
    failed_count: int = 0
    failed_users: List[dict] = []

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Create a new user (SUPER_ADMIN only)"""
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(
            or_(User.email == user_data.email, User.username == user_data.username)
        ).first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email or username already exists"
            )
        
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        
        # Create user
        # Convert enum role to string value
        role_value = user_data.role.value if hasattr(user_data.role, 'value') else user_data.role
        
        new_user = User(
            email=user_data.email,
            username=user_data.username,
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            role=role_value,
            is_active=user_data.is_active if hasattr(user_data, 'is_active') else True
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        # Log audit event
        AuditService.log_user_action(
            db=db,
            action="user_create",
            user=current_user,
            target_user=new_user,
            new_values={
                "username": new_user.username,
                "email": new_user.email,
                "full_name": new_user.full_name,
                "role": new_user.role,
                "is_active": new_user.is_active
            },
            request=request,
            success=True
        )
        
        logger.info(f"User {new_user.username} created by {current_user.username}")
        return new_user
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        
        # Log failed audit event
        AuditService.log_user_action(
            db=db,
            action="user_create",
            user=current_user,
            description=f"Failed to create user {user_data.username}",
            request=request,
            success=False,
            error_message=str(e)
        )
        
        logger.error(f"Error creating user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user"
        )

@router.get("/", response_model=List[UserResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    role: Optional[UserRole] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """List all users with filtering and pagination"""
    try:
        query = db.query(User)
        
        # Apply filters
        if role:
            # Convert enum role to string for comparison
            role_value = role.value if hasattr(role, 'value') else role
            query = query.filter(User.role == role_value)
        
        if is_active is not None:
            query = query.filter(User.is_active == is_active)
        
        if search:
            search_filter = or_(
                User.full_name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%"),
                User.username.ilike(f"%{search}%")
            )
            query = query.filter(search_filter)
        
        # Role-based access control
        if current_user.role == "admin":
            # Admins can only see non-super-admin users
            query = query.filter(User.role != "super_admin")
        
        # Apply pagination
        users = query.offset(skip).limit(limit).all()
        
        return users
        
    except Exception as e:
        logger.error(f"Error listing users: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )

@router.get("/audit-logs/users")
async def get_user_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Get user management audit logs (SUPER_ADMIN only)"""
    # TODO: Implement audit logging table and functionality
    # For now, return placeholder
    return {
        "message": "Audit logging feature will be implemented in Phase 2",
        "logs": []
    }

@router.get("/security-review")
async def get_security_review(
    days: int = Query(7, ge=1, le=30, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin)
):
    """Get security review for user management"""
    from app.models.models import AuditLog
    from sqlalchemy import func, desc
    from datetime import timedelta
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Users with failed login attempts
    failed_logins = db.query(
        User.id,
        User.username,
        User.full_name,
        func.count(AuditLog.id).label('failed_attempts')
    ).join(AuditLog, User.id == AuditLog.user_id).filter(
        AuditLog.action == "LOGIN",
        AuditLog.success == False,
        AuditLog.timestamp >= start_date
    ).group_by(User.id, User.username, User.full_name).order_by(desc('failed_attempts')).all()
    
    # Users with multiple IP addresses
    multi_ip_users = db.query(
        User.id,
        User.username,
        User.full_name,
        func.count(func.distinct(AuditLog.ip_address)).label('unique_ips')
    ).join(AuditLog, User.id == AuditLog.user_id).filter(
        AuditLog.timestamp >= start_date
    ).group_by(User.id, User.username, User.full_name).having(
        func.count(func.distinct(AuditLog.ip_address)) > 3
    ).order_by(desc('unique_ips')).all()
    
    # Recent role changes - simplified query to avoid casting issues
    role_changes = db.query(AuditLog).filter(
        AuditLog.action == "USER_UPDATE",
        AuditLog.timestamp >= start_date,
        AuditLog.old_values.isnot(None),
        AuditLog.resource_type == "user"
    ).order_by(desc(AuditLog.timestamp)).limit(20).all()
    
    # Convert role_changes to include user info by fetching users separately
    role_changes_with_users = []
    for change in role_changes:
        try:
            user_id = int(change.resource_id) if change.resource_id else None
            if user_id:
                user = db.query(User).filter(User.id == user_id).first()
                if user:
                    role_changes_with_users.append({
                        "user": user,
                        "change": change
                    })
        except (ValueError, TypeError):
            # Skip entries where resource_id can't be converted to int
            continue
    
    # Inactive users (no activity in specified period)
    active_user_ids = db.query(AuditLog.user_id).filter(
        AuditLog.timestamp >= start_date
    ).distinct().subquery()
    
    inactive_users = db.query(User).filter(
        User.is_active == True,
        ~User.id.in_(db.query(active_user_ids.c.user_id))
    ).order_by(User.created_at).all()
    
    # Users with high error rates
    high_error_users = db.query(
        User.id,
        User.username,
        User.full_name,
        func.count(AuditLog.id).label('total_actions'),
        func.sum(case((AuditLog.success == False, 1), else_=0)).label('errors')
    ).join(AuditLog, User.id == AuditLog.user_id).filter(
        AuditLog.timestamp >= start_date
    ).group_by(User.id, User.username, User.full_name).having(
        func.count(AuditLog.id) > 10  # Only users with more than 10 actions
    ).all()
    
    # Calculate error rates
    high_error_list = []
    for user in high_error_users:
        error_rate = (user.errors / user.total_actions) * 100 if user.total_actions > 0 else 0
        if error_rate > 20:  # More than 20% error rate
            high_error_list.append({
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "total_actions": user.total_actions,
                "errors": user.errors,
                "error_rate": round(error_rate, 2)
            })
    
    return {
        "period_days": days,
        "failed_logins": [
            {
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "failed_attempts": user.failed_attempts
            }
            for user in failed_logins
        ],
        "multi_ip_users": [
            {
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "unique_ips": user.unique_ips
            }
            for user in multi_ip_users
        ],
        "recent_role_changes": [
            {
                "id": item["user"].id,
                "username": item["user"].username,
                "full_name": item["user"].full_name,
                "current_role": item["user"].role,
                "change_timestamp": item["change"].timestamp.isoformat() if item["change"].timestamp else None,
                "old_values": item["change"].old_values,
                "new_values": item["change"].new_values
            }
            for item in role_changes_with_users
        ],
        "inactive_users": [
            {
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role,
                "created_at": user.created_at.isoformat() if user.created_at else None
            }
            for user in inactive_users
        ],
        "high_error_rate_users": high_error_list
    }

@router.get("/roles/permissions")
async def get_role_permissions(
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Get role-based permissions matrix"""
    
    permissions_matrix = {
        "super_admin": {
            "users": {"create": True, "read": True, "update": True, "delete": True},
            "alumni": {"create": True, "read": True, "update": True, "delete": True},
            "vehicles": {"create": True, "read": True, "update": True, "delete": True},
            "events": {"create": True, "read": True, "update": True, "delete": True},
            "audit_logs": {"read": True, "export": True},
            "analytics": {"read": True, "export": True},
            "system": {"configure": True, "backup": True, "restore": True}
        },
        "admin": {
            "users": {"create": False, "read": True, "update": True, "delete": False},
            "alumni": {"create": True, "read": True, "update": True, "delete": True},
            "vehicles": {"create": True, "read": True, "update": True, "delete": True},
            "events": {"create": True, "read": True, "update": True, "delete": True},
            "audit_logs": {"read": True, "export": False},
            "analytics": {"read": True, "export": False},
            "system": {"configure": False, "backup": False, "restore": False}
        },
        "staff": {
            "users": {"create": False, "read": False, "update": False, "delete": False},
            "alumni": {"create": True, "read": True, "update": True, "delete": False},
            "vehicles": {"create": False, "read": True, "update": False, "delete": False},
            "events": {"create": True, "read": True, "update": True, "delete": False},
            "audit_logs": {"read": False, "export": False},
            "analytics": {"read": False, "export": False},
            "system": {"configure": False, "backup": False, "restore": False}
        },
        "alumnus": {
            "users": {"create": False, "read": False, "update": False, "delete": False},
            "alumni": {"create": False, "read": False, "update": False, "delete": False},
            "vehicles": {"create": False, "read": False, "update": False, "delete": False},
            "events": {"create": False, "read": True, "update": False, "delete": False},
            "audit_logs": {"read": False, "export": False},
            "analytics": {"read": False, "export": False},
            "system": {"configure": False, "backup": False, "restore": False}
        },
        "driver": {
            "users": {"create": False, "read": False, "update": False, "delete": False},
            "alumni": {"create": False, "read": False, "update": False, "delete": False},
            "vehicles": {"create": False, "read": True, "update": True, "delete": False},
            "events": {"create": False, "read": True, "update": True, "delete": False},
            "audit_logs": {"read": False, "export": False},
            "analytics": {"read": False, "export": False},
            "system": {"configure": False, "backup": False, "restore": False}
        }
    }
    
    return {
        "permissions_matrix": permissions_matrix,
        "current_user_role": current_user.role,
        "current_user_permissions": permissions_matrix.get(current_user.role, {})
    }

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Get user details by ID"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Role-based access control
        if current_user.role == "admin" and user.role == "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to view this user"
            )
        
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user"
        )

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Update user information"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Role-based access control
        if current_user.role == "admin":
            if user.role == "super_admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions to modify this user"
                )
            
            # Admins cannot promote users to SUPER_ADMIN
            if hasattr(user_update, 'role') and user_update.role.value == "super_admin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot promote user to SUPER_ADMIN role"
                )
        
        # Update fields
        update_data = user_update.dict(exclude_unset=True)
        
        for field, value in update_data.items():
            if hasattr(user, field):
                if field == 'password' and value:
                    # Hash new password
                    setattr(user, 'hashed_password', get_password_hash(value))
                elif field == 'role' and value:
                    # Convert enum role to string value
                    role_value = value.value if hasattr(value, 'value') else value
                    setattr(user, field, role_value)
                else:
                    setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(user)
        
        logger.info(f"User {user.username} updated by {current_user.username}")
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user"
        )

@router.delete("/{user_id}")
async def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Deactivate user (SUPER_ADMIN only) - soft delete"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent self-deactivation
        if user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate your own account"
            )
        
        # Soft delete - just deactivate
        user.is_active = False
        user.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"User {user.username} deactivated by {current_user.username}")
        return {"message": "User deactivated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error deactivating user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to deactivate user"
        )

@router.delete("/{user_id}/permanent")
async def delete_user_permanent(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Permanently delete user (SUPER_ADMIN only) - hard delete"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent self-deletion
        if user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete your own account"
            )
        
        # Check if user is a super admin (extra protection)
        if user.role == "super_admin":
            # Count remaining super admins
            super_admin_count = db.query(User).filter(
                and_(User.role == "super_admin", User.is_active == True, User.id != user_id)
            ).count()
            
            if super_admin_count == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot delete the last active super admin"
                )
        
        username = user.username  # Store for logging
        
        # Hard delete - permanently remove from database
        db.delete(user)
        db.commit()
        
        logger.warning(f"User {username} permanently deleted by {current_user.username}")
        return {"message": "User permanently deleted"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error permanently deleting user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to permanently delete user"
        )

@router.put("/{user_id}/role")
async def change_user_role(
    user_id: int,
    new_role: UserRoleSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Change user role (SUPER_ADMIN only)"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Prevent changing own role
        if user.id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot change your own role"
            )
        
        old_role = user.role
        user.role = new_role.value
        user.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"User {user.username} role changed from {old_role} to {new_role.value} by {current_user.username}")
        return {"message": f"User role changed to {new_role.value}"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error changing role for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to change user role"
        )

# Bulk Operations Endpoints

@router.post("/bulk/deactivate", response_model=BulkOperationResponse)
async def bulk_deactivate_users(
    request: BulkUserOperationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Bulk deactivate users (SUPER_ADMIN/ADMIN only)"""
    try:
        if not request.user_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No user IDs provided"
            )

        processed_count = 0
        failed_count = 0
        failed_users = []

        for user_id in request.user_ids:
            try:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    failed_users.append({"id": user_id, "reason": "User not found"})
                    failed_count += 1
                    continue

                # Prevent self-deactivation
                if user.id == current_user.id:
                    failed_users.append({"id": user_id, "reason": "Cannot deactivate yourself"})
                    failed_count += 1
                    continue

                # Don't deactivate other super admins unless current user is super admin
                if user.role == UserRole.SUPER_ADMIN.value and current_user.role != UserRole.SUPER_ADMIN.value:
                    failed_users.append({"id": user_id, "reason": "Cannot deactivate super admin"})
                    failed_count += 1
                    continue

                user.is_active = False
                user.updated_at = datetime.utcnow()
                processed_count += 1
                logger.info(f"User {user.username} (ID: {user.id}) deactivated by {current_user.username}")

            except Exception as e:
                logger.error(f"Failed to deactivate user {user_id}: {str(e)}")
                failed_users.append({"id": user_id, "reason": str(e)})
                failed_count += 1

        db.commit()
        
        return BulkOperationResponse(
            success=True,
            message=f"Bulk deactivation completed. {processed_count} users deactivated.",
            processed_count=processed_count,
            failed_count=failed_count,
            failed_users=failed_users
        )

    except Exception as e:
        db.rollback()
        logger.error(f"Bulk deactivate error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform bulk deactivation"
        )

@router.post("/bulk/delete", response_model=BulkOperationResponse)
async def bulk_delete_users(
    request: BulkUserOperationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Bulk soft delete users (deactivate) (SUPER_ADMIN/ADMIN only)"""
    # For now, this is the same as deactivate - "soft delete"
    return await bulk_deactivate_users(request, db, current_user)

@router.post("/bulk/delete/permanent", response_model=BulkOperationResponse)
async def bulk_permanent_delete_users(
    request: BulkUserOperationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Bulk permanently delete users (SUPER_ADMIN only)"""
    try:
        if not request.user_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No user IDs provided"
            )

        processed_count = 0
        failed_count = 0
        failed_users = []

        # Check if trying to delete self
        if current_user.id in request.user_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete yourself"
            )

        # Get all super admins to ensure we don't delete the last one
        super_admin_count = db.query(User).filter(
            User.role == UserRole.SUPER_ADMIN.value,
            User.is_active == True
        ).count()

        super_admins_to_delete = db.query(User).filter(
            User.id.in_(request.user_ids),
            User.role == UserRole.SUPER_ADMIN.value
        ).count()

        if super_admin_count - super_admins_to_delete < 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete all super administrators"
            )

        for user_id in request.user_ids:
            try:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    failed_users.append({"id": user_id, "reason": "User not found"})
                    failed_count += 1
                    continue

                username = user.username
                db.delete(user)
                processed_count += 1
                logger.warning(f"User {username} (ID: {user_id}) permanently deleted by {current_user.username}")

            except Exception as e:
                logger.error(f"Failed to permanently delete user {user_id}: {str(e)}")
                failed_users.append({"id": user_id, "reason": str(e)})
                failed_count += 1

        db.commit()
        
        return BulkOperationResponse(
            success=True,
            message=f"Bulk permanent deletion completed. {processed_count} users permanently deleted.",
            processed_count=processed_count,
            failed_count=failed_count,
            failed_users=failed_users
        )

    except Exception as e:
        db.rollback()
        logger.error(f"Bulk permanent delete error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform bulk permanent deletion"
        )

@router.post("/bulk/role", response_model=BulkOperationResponse)
async def bulk_change_user_roles(
    request: BulkRoleChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Bulk change user roles (SUPER_ADMIN only)"""
    try:
        if not request.user_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No user IDs provided"
            )

        # Validate the new role
        valid_roles = [role.value for role in UserRole]
        if request.role not in valid_roles:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role. Must be one of: {valid_roles}"
            )

        processed_count = 0
        failed_count = 0
        failed_users = []

        # If changing to/from super_admin, check constraints
        if request.role == UserRole.SUPER_ADMIN.value:
            # Additional validation for super admin promotion could go here
            pass
        
        # Check if demoting super admins
        current_super_admins = db.query(User).filter(
            User.role == UserRole.SUPER_ADMIN.value,
            User.is_active == True
        ).count()

        super_admins_to_demote = db.query(User).filter(
            User.id.in_(request.user_ids),
            User.role == UserRole.SUPER_ADMIN.value
        ).count()

        if (current_super_admins - super_admins_to_demote < 1 and 
            request.role != UserRole.SUPER_ADMIN.value):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot demote all super administrators"
            )

        for user_id in request.user_ids:
            try:
                user = db.query(User).filter(User.id == user_id).first()
                if not user:
                    failed_users.append({"id": user_id, "reason": "User not found"})
                    failed_count += 1
                    continue

                old_role = user.role
                user.role = request.role
                user.updated_at = datetime.utcnow()
                processed_count += 1
                logger.info(f"User {user.username} (ID: {user.id}) role changed from {old_role} to {request.role} by {current_user.username}")

            except Exception as e:
                logger.error(f"Failed to change role for user {user_id}: {str(e)}")
                failed_users.append({"id": user_id, "reason": str(e)})
                failed_count += 1

        db.commit()
        
        return BulkOperationResponse(
            success=True,
            message=f"Bulk role change completed. {processed_count} users updated to {request.role}.",
            processed_count=processed_count,
            failed_count=failed_count,
            failed_users=failed_users
        )

    except Exception as e:
        db.rollback()
        logger.error(f"Bulk role change error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform bulk role change"
        )

@router.get("/{user_id}/activity")
async def get_user_activity(
    user_id: int,
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Get detailed user activity analytics"""
    from app.models.models import AuditLog
    from sqlalchemy import func, desc
    from datetime import timedelta
    
    # Verify user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Get user activity statistics
    activity_stats = db.query(
        func.count(AuditLog.id).label('total_actions'),
        func.count(func.distinct(func.date(AuditLog.timestamp))).label('active_days'),
        func.count(func.distinct(AuditLog.ip_address)).label('unique_ips'),
        func.min(AuditLog.timestamp).label('first_action'),
        func.max(AuditLog.timestamp).label('last_action')
    ).filter(
        AuditLog.user_id == user_id,
        AuditLog.timestamp >= start_date
    ).first()
    
    # Get action breakdown
    action_breakdown = db.query(
        AuditLog.action,
        func.count(AuditLog.id).label('count')
    ).filter(
        AuditLog.user_id == user_id,
        AuditLog.timestamp >= start_date
    ).group_by(AuditLog.action).order_by(desc('count')).all()
    
    # Get daily activity
    daily_activity = db.query(
        func.date(AuditLog.timestamp).label('date'),
        func.count(AuditLog.id).label('actions'),
        func.count(func.distinct(AuditLog.action)).label('unique_actions')
    ).filter(
        AuditLog.user_id == user_id,
        AuditLog.timestamp >= start_date
    ).group_by(func.date(AuditLog.timestamp)).order_by('date').all()
    
    # Get IP addresses used
    ip_addresses = db.query(
        AuditLog.ip_address,
        func.count(AuditLog.id).label('usage_count'),
        func.min(AuditLog.timestamp).label('first_seen'),
        func.max(AuditLog.timestamp).label('last_seen')
    ).filter(
        AuditLog.user_id == user_id,
        AuditLog.timestamp >= start_date,
        AuditLog.ip_address.isnot(None)
    ).group_by(AuditLog.ip_address).order_by(desc('usage_count')).all()
    
    # Get error rate
    error_stats = db.query(
        func.count(AuditLog.id).label('total'),
        func.sum(case((AuditLog.success == False, 1), else_=0)).label('errors')
    ).filter(
        AuditLog.user_id == user_id,
        AuditLog.timestamp >= start_date
    ).first()
    
    error_rate = 0
    if error_stats.total and error_stats.total > 0:
        error_rate = (error_stats.errors / error_stats.total) * 100
    
    return {
        "user_info": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat() if user.created_at else None
        },
        "activity_summary": {
            "period_days": days,
            "total_actions": activity_stats.total_actions or 0,
            "active_days": activity_stats.active_days or 0,
            "unique_ip_addresses": activity_stats.unique_ips or 0,
            "first_action": activity_stats.first_action.isoformat() if activity_stats.first_action else None,
            "last_action": activity_stats.last_action.isoformat() if activity_stats.last_action else None,
            "error_rate": round(error_rate, 2)
        },
        "action_breakdown": [
            {"action": row.action, "count": row.count}
            for row in action_breakdown
        ],
        "daily_activity": [
            {
                "date": row.date.isoformat(),
                "actions": row.actions,
                "unique_actions": row.unique_actions
            }
            for row in daily_activity
        ],
        "ip_addresses": [
            {
                "ip_address": row.ip_address,
                "usage_count": row.usage_count,
                "first_seen": row.first_seen.isoformat() if row.first_seen else None,
                "last_seen": row.last_seen.isoformat() if row.last_seen else None
            }
            for row in ip_addresses
        ]
    }

@router.post("/{user_id}/reset-password")
async def reset_user_password(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Reset a user's password (SUPER_ADMIN only)"""
    import secrets
    import string
    
    # Get the target user
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Generate temporary password
    alphabet = string.ascii_letters + string.digits
    temp_password = ''.join(secrets.choice(alphabet) for _ in range(12))
    
    # Update user password
    target_user.hashed_password = get_password_hash(temp_password)
    
    try:
        # Log the password reset
        audit_service = AuditService(db)
        await audit_service.log_user_action(
            user_id=current_user.id,
            action="PASSWORD_RESET",
            resource_type="user",
            resource_id=str(target_user.id),
            description=f"Password reset for user {target_user.username}",
            request=request
        )
        
        db.commit()
        
        return {
            "success": True,
            "message": "Password reset successfully",
            "temporary_password": temp_password,
            "username": target_user.username
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"Password reset error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset password"
        )