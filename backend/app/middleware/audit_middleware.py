"""
Audit Middleware for automatically logging API requests and responses
"""

import time
import json
from typing import Callable, Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.audit_service import AuditService
from app.core.security import verify_token


class AuditMiddleware(BaseHTTPMiddleware):
    """Middleware to log API requests and responses for audit purposes"""
    
    def __init__(self, app, exclude_paths: Optional[list] = None):
        super().__init__(app)
        # Paths to exclude from audit logging (to avoid noise)
        self.exclude_paths = exclude_paths or [
            "/docs",
            "/redoc", 
            "/openapi.json",
            "/favicon.ico",
            "/static",
            "/health",
            "/ping"
        ]
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip audit logging for excluded paths
        if any(request.url.path.startswith(path) for path in self.exclude_paths):
            return await call_next(request)
        
        # Record start time
        start_time = time.time()
        
        # Extract user information if available
        user = None
        try:
            # Try to get current user from token
            authorization = request.headers.get("Authorization")
            if authorization and authorization.startswith("Bearer "):
                token = authorization.split(" ")[1]
                # Create a temporary database session to get user
                db_gen = get_db()
                db = next(db_gen)
                try:
                    # Verify token and get user
                    payload = verify_token(token)
                    username = payload.get("sub")
                    if username:
                        from app.models.models import User
                        user = db.query(User).filter(User.username == username).first()
                except:
                    pass  # User not authenticated or token invalid
                finally:
                    db.close()
        except Exception:
            pass  # Continue without user context
        
        # Process the request
        response = await call_next(request)
        
        # Calculate duration
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Log the API access
        try:
            # Create a new database session for audit logging
            db_gen = get_db()
            db = next(db_gen)
            try:
                # Determine if this is a significant action to log
                if self._should_log_request(request, response):
                    action = self._determine_action(request, response)
                    description = f"{request.method} {request.url.path}"
                    
                    # Extract additional context
                    additional_data = {
                        "query_params": dict(request.query_params),
                        "path_params": dict(request.path_params) if hasattr(request, 'path_params') else {}
                    }
                    
                    # Log the audit event
                    AuditService.log_action(
                        db=db,
                        action=action,
                        user=user,
                        resource_type=self._extract_resource_type(request),
                        description=description,
                        additional_data=additional_data,
                        request=request,
                        success=response.status_code < 400,
                        response_status=response.status_code,
                        duration_ms=duration_ms,
                        error_message=None if response.status_code < 400 else f"HTTP {response.status_code}"
                    )
            finally:
                db.close()
        except Exception as e:
            # Don't let audit logging break the actual request
            print(f"Audit logging error: {e}")
        
        return response
    
    def _should_log_request(self, request: Request, response: Response) -> bool:
        """Determine if this request should be logged"""
        
        # Always log authentication requests
        if "/auth/" in request.url.path:
            return True
        
        # Always log user management operations
        if "/users" in request.url.path:
            return True
        
        # Always log failed requests
        if response.status_code >= 400:
            return True
        
        # Log state-changing operations (POST, PUT, DELETE, PATCH)
        if request.method in ["POST", "PUT", "DELETE", "PATCH"]:
            return True
        
        # Skip most GET requests unless they're for sensitive data
        if request.method == "GET":
            sensitive_paths = ["/users", "/alumni", "/audit"]
            return any(path in request.url.path for path in sensitive_paths)
        
        return False
    
    def _determine_action(self, request: Request, response: Response) -> str:
        """Determine the audit action type based on request"""
        
        path = request.url.path.lower()
        method = request.method.upper()
        
        # Authentication actions
        if "/auth/login" in path:
            return "login" if response.status_code == 200 else "login_failed"
        elif "/auth/logout" in path:
            return "logout"
        
        # User management actions
        elif "/users" in path:
            if method == "POST":
                if "/bulk/" in path:
                    if "deactivate" in path:
                        return "bulk_user_deactivate"
                    elif "delete/permanent" in path:
                        return "bulk_user_permanent_delete"
                    elif "delete" in path:
                        return "bulk_user_delete"
                    elif "role" in path:
                        return "bulk_user_role_change"
                    else:
                        return "bulk_user_operation"
                else:
                    return "user_create"
            elif method == "PUT":
                if "/role" in path:
                    return "user_role_change"
                else:
                    return "user_update"
            elif method == "DELETE":
                if "/permanent" in path:
                    return "user_permanent_delete"
                else:
                    return "user_delete"
            elif method == "GET":
                return "user_access"
        
        # Alumni management actions
        elif "/alumni" in path:
            if method == "POST":
                return "alumni_create"
            elif method == "PUT":
                return "alumni_update"
            elif method == "DELETE":
                return "alumni_delete"
            elif method == "GET":
                return "alumni_access"
        
        # Default action
        return "api_access"
    
    def _extract_resource_type(self, request: Request) -> Optional[str]:
        """Extract the resource type from the request path"""
        
        path = request.url.path.lower()
        
        if "/users" in path:
            return "user"
        elif "/alumni" in path:
            return "alumni"
        elif "/vehicles" in path:
            return "vehicle"
        elif "/auth" in path:
            return "auth"
        elif "/audit" in path:
            return "audit"
        
        return "api"


# Utility function to add audit middleware to FastAPI app
def add_audit_middleware(app, exclude_paths: Optional[list] = None):
    """Add audit middleware to FastAPI application"""
    app.add_middleware(AuditMiddleware, exclude_paths=exclude_paths)
    return app