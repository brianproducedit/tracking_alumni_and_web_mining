"""
Audit API endpoints for viewing and managing audit logs
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.auth import get_current_user, require_roles
from app.models.models import User, UserRole, AuditLog
from app.models.schemas import (
    AuditLogResponse, 
    AuditLogFilter, 
    AuditLogsPaginatedResponse,
    AuditActionType
)
from app.services.audit_service import AuditService

router = APIRouter()

@router.get("/logs", response_model=AuditLogsPaginatedResponse)
async def get_audit_logs(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(50, ge=1, le=1000, description="Page size"),
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    username: Optional[str] = Query(None, description="Filter by username"),
    action: Optional[str] = Query(None, description="Filter by action type"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    resource_id: Optional[str] = Query(None, description="Filter by resource ID"),
    success: Optional[bool] = Query(None, description="Filter by success status"),
    ip_address: Optional[str] = Query(None, description="Filter by IP address"),
    start_date: Optional[datetime] = Query(None, description="Filter from date"),
    end_date: Optional[datetime] = Query(None, description="Filter to date"),
    search: Optional[str] = Query(None, description="Search in description, username, or action"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Get audit logs with filtering and pagination (SUPER_ADMIN/ADMIN only)"""
    
    # Create filter object
    filters = AuditLogFilter(
        user_id=user_id,
        username=username,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        success=success,
        ip_address=ip_address,
        start_date=start_date,
        end_date=end_date,
        search=search
    )
    
    # Calculate pagination
    skip = (page - 1) * size
    
    # Get audit logs
    audit_logs, total_count = AuditService.get_audit_logs(
        db=db,
        filters=filters,
        skip=skip,
        limit=size
    )
    
    # Calculate total pages
    total_pages = (total_count + size - 1) // size
    
    # Convert to response models
    log_responses = [AuditLogResponse.from_orm(log) for log in audit_logs]
    
    return AuditLogsPaginatedResponse(
        items=log_responses,
        total=total_count,
        page=page,
        size=size,
        pages=total_pages,
        filters=filters
    )

@router.get("/logs/{log_id}", response_model=AuditLogResponse)
async def get_audit_log(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Get a specific audit log entry (SUPER_ADMIN/ADMIN only)"""
    
    audit_log = db.query(AuditLog).filter(AuditLog.id == log_id).first()
    
    if not audit_log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audit log not found"
        )
    
    return AuditLogResponse.from_orm(audit_log)

@router.get("/users/{user_id}/activity")
async def get_user_activity_summary(
    user_id: int,
    days: int = Query(30, ge=1, le=365, description="Number of days to include"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Get activity summary for a specific user (SUPER_ADMIN/ADMIN only)"""
    
    # Verify target user exists
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Get activity summary
    summary = AuditService.get_user_activity_summary(
        db=db,
        user_id=user_id,
        days=days
    )
    
    # Add user information to the summary
    summary["user"] = {
        "id": target_user.id,
        "username": target_user.username,
        "full_name": target_user.full_name,
        "role": target_user.role
    }
    
    return summary

@router.get("/stats")
async def get_audit_statistics(
    days: int = Query(30, ge=1, le=365, description="Number of days to include"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Get audit statistics and trends (SUPER_ADMIN only)"""
    
    from sqlalchemy import func, and_
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Total actions count
    total_actions = db.query(func.count(AuditLog.id)).filter(
        AuditLog.timestamp >= start_date
    ).scalar()
    
    # Actions by type
    actions_by_type = db.query(
        AuditLog.action,
        func.count(AuditLog.id).label('count')
    ).filter(
        AuditLog.timestamp >= start_date
    ).group_by(AuditLog.action).order_by(func.count(AuditLog.id).desc()).all()
    
    # Actions by user
    actions_by_user = db.query(
        AuditLog.username,
        func.count(AuditLog.id).label('count')
    ).filter(
        and_(
            AuditLog.timestamp >= start_date,
            AuditLog.username.isnot(None)
        )
    ).group_by(AuditLog.username).order_by(func.count(AuditLog.id).desc()).limit(10).all()
    
    # Success/failure rates
    success_stats = db.query(
        AuditLog.success,
        func.count(AuditLog.id).label('count')
    ).filter(
        AuditLog.timestamp >= start_date
    ).group_by(AuditLog.success).all()
    
    # Actions by day (for trending)
    actions_by_day = db.query(
        func.date(AuditLog.timestamp).label('date'),
        func.count(AuditLog.id).label('count')
    ).filter(
        AuditLog.timestamp >= start_date
    ).group_by(func.date(AuditLog.timestamp)).order_by(func.date(AuditLog.timestamp)).all()
    
    # Top IP addresses
    top_ips = db.query(
        AuditLog.ip_address,
        func.count(AuditLog.id).label('count')
    ).filter(
        and_(
            AuditLog.timestamp >= start_date,
            AuditLog.ip_address.isnot(None)
        )
    ).group_by(AuditLog.ip_address).order_by(func.count(AuditLog.id).desc()).limit(10).all()
    
    return {
        "period_days": days,
        "total_actions": total_actions,
        "actions_by_type": [{"action": row.action, "count": row.count} for row in actions_by_type],
        "actions_by_user": [{"username": row.username, "count": row.count} for row in actions_by_user],
        "success_stats": [{"success": row.success, "count": row.count} for row in success_stats],
        "actions_by_day": [{"date": row.date.isoformat(), "count": row.count} for row in actions_by_day],
        "top_ips": [{"ip_address": row.ip_address, "count": row.count} for row in top_ips]
    }

@router.get("/actions")
async def get_available_actions(
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN, UserRole.ADMIN]))
):
    """Get list of available audit action types for filtering"""
    
    return {
        "actions": [action.value for action in AuditActionType],
        "resource_types": ["user", "alumni", "vehicle", "auth", "api", "audit"]
    }

@router.delete("/logs/cleanup")
async def cleanup_old_logs(
    days_to_keep: int = Query(365, ge=30, le=3650, description="Number of days of logs to keep"),
    confirm: bool = Query(False, description="Must be true to confirm deletion"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Clean up old audit logs (SUPER_ADMIN only)"""
    
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must confirm deletion by setting confirm=true"
        )
    
    deleted_count = AuditService.clean_old_logs(db=db, days_to_keep=days_to_keep)
    
    # Log the cleanup action
    AuditService.log_action(
        db=db,
        action="audit_cleanup",
        user=current_user,
        resource_type="audit",
        description=f"Cleaned up {deleted_count} old audit logs (kept {days_to_keep} days)",
        additional_data={"deleted_count": deleted_count, "days_kept": days_to_keep},
        success=True
    )
    
    return {
        "success": True,
        "deleted_count": deleted_count,
        "days_kept": days_to_keep,
        "message": f"Successfully deleted {deleted_count} old audit log entries"
    }

@router.post("/logs/export")
async def export_audit_logs(
    format: str = Query("csv", description="Export format (csv, json)"),
    filters: AuditLogFilter = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPER_ADMIN]))
):
    """Export audit logs (SUPER_ADMIN only)"""
    
    # This is a placeholder for export functionality
    # In a real implementation, you would generate the file and return it
    
    # Log the export action
    AuditService.log_action(
        db=db,
        action="data_export",
        user=current_user,
        resource_type="audit",
        description=f"Exported audit logs in {format} format",
        additional_data={"format": format, "filters": filters.dict() if filters else None},
        success=True
    )
    
    return {
        "success": True,
        "message": f"Audit logs export in {format} format initiated",
        "note": "Export functionality will be implemented in the next phase"
    }