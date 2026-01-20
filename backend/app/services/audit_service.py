"""
Audit Service for logging user activities and system events
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from typing import Optional, Dict, Any, List
from datetime import datetime
from fastapi import Request
import json
import time

from app.models.models import AuditLog, User
from app.models.schemas import AuditLogCreate, AuditLogResponse, AuditLogFilter
from app.core.database import get_db


class AuditService:
    """Service for handling audit logging operations"""
    
    @staticmethod
    def log_action(
        db: Session,
        action: str,
        user: Optional[User] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        description: Optional[str] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        additional_data: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        response_status: Optional[int] = None,
        duration_ms: Optional[int] = None
    ) -> AuditLog:
        """
        Log an audit event
        
        Args:
            db: Database session
            action: Action type performed
            user: User who performed the action
            resource_type: Type of resource affected (user, alumni, etc.)
            resource_id: ID of the affected resource
            description: Human-readable description
            old_values: Previous state for updates
            new_values: New state for creates/updates
            metadata: Additional context
            request: FastAPI request object for extracting context
            success: Whether the action succeeded
            error_message: Error message if failed
            response_status: HTTP response status
            duration_ms: Request duration
        
        Returns:
            Created AuditLog instance
        """
        
        # Extract request context if available
        ip_address = None
        user_agent = None
        request_method = None
        request_path = None
        
        if request:
            ip_address = AuditService._get_client_ip(request)
            user_agent = request.headers.get("user-agent")
            request_method = request.method
            request_path = str(request.url.path)
            if request.url.query:
                request_path += f"?{request.url.query}"
        
        # Create audit log entry
        audit_log = AuditLog(
            user_id=user.id if user else None,
            username=user.username if user else None,
            user_role=user.role if user else None,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id else None,
            description=description,
            old_values=old_values,
            new_values=new_values,
            additional_data=additional_data,
            ip_address=ip_address,
            user_agent=user_agent,
            request_method=request_method,
            request_path=request_path,
            response_status=response_status,
            success=success,
            error_message=error_message,
            duration_ms=duration_ms,
            timestamp=datetime.utcnow()
        )
        
        db.add(audit_log)
        db.commit()
        db.refresh(audit_log)
        
        return audit_log
    
    @staticmethod
    def log_user_action(
        db: Session,
        action: str,
        user: User,
        target_user: Optional[User] = None,
        description: Optional[str] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        request: Optional[Request] = None,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> AuditLog:
        """Convenience method for logging user management actions"""
        
        resource_id = target_user.id if target_user else None
        
        # Auto-generate description if not provided
        if not description and target_user:
            action_desc = {
                "user_create": f"Created user {target_user.username}",
                "user_update": f"Updated user {target_user.username}",
                "user_delete": f"Deactivated user {target_user.username}",
                "user_permanent_delete": f"Permanently deleted user {target_user.username}",
                "user_role_change": f"Changed role of user {target_user.username}",
                "user_activate": f"Activated user {target_user.username}",
                "user_deactivate": f"Deactivated user {target_user.username}",
            }
            description = action_desc.get(action, f"Performed {action} on user {target_user.username}")
        
        return AuditService.log_action(
            db=db,
            action=action,
            user=user,
            resource_type="user",
            resource_id=resource_id,
            description=description,
            old_values=old_values,
            new_values=new_values,
            request=request,
            success=success,
            error_message=error_message
        )
    
    @staticmethod
    def log_bulk_action(
        db: Session,
        action: str,
        user: User,
        affected_count: int,
        failed_count: int = 0,
        affected_users: Optional[List[str]] = None,
        request: Optional[Request] = None,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> AuditLog:
        """Convenience method for logging bulk operations"""
        
        description = f"Bulk {action}: {affected_count} users processed"
        if failed_count > 0:
            description += f", {failed_count} failed"
        
        metadata = {
            "affected_count": affected_count,
            "failed_count": failed_count,
            "affected_users": affected_users or []
        }
        
        return AuditService.log_action(
            db=db,
            action=f"bulk_{action}",
            user=user,
            resource_type="user",
            description=description,
            additional_data=metadata,
            request=request,
            success=success,
            error_message=error_message
        )
    
    @staticmethod
    def log_authentication(
        db: Session,
        action: str,  # login, logout, login_failed
        username: str,
        user: Optional[User] = None,
        request: Optional[Request] = None,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> AuditLog:
        """Convenience method for logging authentication events"""
        
        action_desc = {
            "login": f"User {username} logged in",
            "logout": f"User {username} logged out",
            "login_failed": f"Failed login attempt for {username}"
        }
        
        return AuditService.log_action(
            db=db,
            action=action,
            user=user,
            resource_type="auth",
            resource_id=username,
            description=action_desc.get(action, f"Authentication {action} for {username}"),
            request=request,
            success=success,
            error_message=error_message
        )
    
    @staticmethod
    def get_audit_logs(
        db: Session,
        filters: AuditLogFilter,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[AuditLog], int]:
        """
        Retrieve audit logs with filtering and pagination
        
        Returns:
            Tuple of (audit_logs, total_count)
        """
        
        query = db.query(AuditLog)
        
        # Apply filters
        if filters.user_id:
            query = query.filter(AuditLog.user_id == filters.user_id)
        
        if filters.username:
            query = query.filter(AuditLog.username.ilike(f"%{filters.username}%"))
        
        if filters.action:
            query = query.filter(AuditLog.action == filters.action)
        
        if filters.resource_type:
            query = query.filter(AuditLog.resource_type == filters.resource_type)
        
        if filters.resource_id:
            query = query.filter(AuditLog.resource_id == filters.resource_id)
        
        if filters.success is not None:
            query = query.filter(AuditLog.success == filters.success)
        
        if filters.ip_address:
            query = query.filter(AuditLog.ip_address == filters.ip_address)
        
        if filters.start_date:
            query = query.filter(AuditLog.timestamp >= filters.start_date)
        
        if filters.end_date:
            query = query.filter(AuditLog.timestamp <= filters.end_date)
        
        if filters.search:
            search_term = f"%{filters.search}%"
            query = query.filter(
                or_(
                    AuditLog.description.ilike(search_term),
                    AuditLog.username.ilike(search_term),
                    AuditLog.action.ilike(search_term),
                    AuditLog.error_message.ilike(search_term)
                )
            )
        
        # Get total count before pagination
        total_count = query.count()
        
        # Apply pagination and ordering
        audit_logs = query.order_by(desc(AuditLog.timestamp)).offset(skip).limit(limit).all()
        
        return audit_logs, total_count
    
    @staticmethod
    def get_user_activity_summary(
        db: Session,
        user_id: int,
        days: int = 30
    ) -> Dict[str, Any]:
        """Get activity summary for a specific user"""
        
        from sqlalchemy import func
        from datetime import timedelta
        
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Get activity counts by action type
        activity_counts = db.query(
            AuditLog.action,
            func.count(AuditLog.id).label('count')
        ).filter(
            and_(
                AuditLog.user_id == user_id,
                AuditLog.timestamp >= start_date
            )
        ).group_by(AuditLog.action).all()
        
        # Get success/failure rates
        success_stats = db.query(
            AuditLog.success,
            func.count(AuditLog.id).label('count')
        ).filter(
            and_(
                AuditLog.user_id == user_id,
                AuditLog.timestamp >= start_date
            )
        ).group_by(AuditLog.success).all()
        
        return {
            "user_id": user_id,
            "period_days": days,
            "activity_counts": {row.action: row.count for row in activity_counts},
            "success_stats": {row.success: row.count for row in success_stats},
            "total_actions": sum(row.count for row in activity_counts)
        }
    
    @staticmethod
    def _get_client_ip(request: Request) -> Optional[str]:
        """Extract client IP address from request headers"""
        
        # Check for forwarded headers first (for load balancers/proxies)
        x_forwarded_for = request.headers.get("x-forwarded-for")
        if x_forwarded_for:
            # X-Forwarded-For can contain multiple IPs, take the first one
            return x_forwarded_for.split(",")[0].strip()
        
        x_real_ip = request.headers.get("x-real-ip")
        if x_real_ip:
            return x_real_ip
        
        # Fallback to client host
        if hasattr(request, "client") and request.client:
            return request.client.host
        
        return None

    @staticmethod
    def clean_old_logs(db: Session, days_to_keep: int = 365) -> int:
        """
        Clean up old audit logs to prevent database bloat
        
        Args:
            db: Database session
            days_to_keep: Number of days of logs to retain
        
        Returns:
            Number of deleted records
        """
        from datetime import timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
        
        deleted_count = db.query(AuditLog).filter(
            AuditLog.timestamp < cutoff_date
        ).delete()
        
        db.commit()
        
        return deleted_count