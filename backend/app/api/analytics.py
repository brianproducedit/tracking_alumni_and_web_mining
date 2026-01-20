from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, case, desc, asc, extract
from datetime import datetime, timedelta, date
from typing import Optional, List, Dict, Any
import calendar

from app.core.database import get_db
from app.core.auth import get_current_active_user, require_admin
from app.models.models import (
    User, Alumni, Vehicle, AuditLog, WebScrapingLog, 
    UserAuditLog, EventRegistration, Event
)
from app.models.schemas import UserResponse

router = APIRouter()

@router.get("/overview")
async def get_system_overview(
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get high-level system overview statistics"""
    
    # Total counts
    total_users = db.query(User).count()
    total_alumni = db.query(Alumni).count()
    total_vehicles = db.query(Vehicle).count()
    total_events = db.query(Event).count()
    
    # Active users (logged in within last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    active_users = db.query(AuditLog).filter(
        AuditLog.action == "LOGIN",
        AuditLog.timestamp >= thirty_days_ago
    ).distinct(AuditLog.user_id).count()
    
    # Recent activity (last 7 days)
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_actions = db.query(AuditLog).filter(
        AuditLog.timestamp >= seven_days_ago
    ).count()
    
    # Alumni with verified contact info
    verified_alumni = db.query(Alumni).filter(
        Alumni.email.isnot(None),
        Alumni.phone.isnot(None)
    ).count()
    
    # Web scraping success rate (last 30 days)
    scraping_stats = db.query(
        func.count(WebScrapingLog.id).label('total'),
        func.sum(case((WebScrapingLog.success == True, 1), else_=0)).label('successful')
    ).filter(
        WebScrapingLog.scraping_date >= thirty_days_ago
    ).first()
    
    scraping_success_rate = 0
    if scraping_stats.total and scraping_stats.total > 0:
        scraping_success_rate = (scraping_stats.successful / scraping_stats.total) * 100
    
    return {
        "totals": {
            "users": total_users,
            "alumni": total_alumni,
            "vehicles": total_vehicles,
            "events": total_events
        },
        "activity": {
            "active_users_30d": active_users,
            "recent_actions_7d": recent_actions,
            "verified_alumni": verified_alumni,
            "scraping_success_rate": round(scraping_success_rate, 2)
        },
        "system_health": {
            "database_connected": True,
            "last_updated": datetime.utcnow().isoformat()
        }
    }

@router.get("/user-activity")
async def get_user_activity_analytics(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get user activity analytics for the specified period"""
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Daily login counts
    daily_logins = db.query(
        func.date(AuditLog.timestamp).label('date'),
        func.count(func.distinct(AuditLog.user_id)).label('unique_logins')
    ).filter(
        AuditLog.action == "LOGIN",
        AuditLog.timestamp >= start_date
    ).group_by(func.date(AuditLog.timestamp)).order_by('date').all()
    
    # User role distribution
    role_distribution = db.query(
        User.role,
        func.count(User.id).label('count')
    ).filter(User.is_active == True).group_by(User.role).all()
    
    # Most active users
    most_active = db.query(
        User.username,
        User.full_name,
        func.count(AuditLog.id).label('action_count')
    ).join(AuditLog, User.id == AuditLog.user_id).filter(
        AuditLog.timestamp >= start_date
    ).group_by(User.id, User.username, User.full_name).order_by(
        desc('action_count')
    ).limit(10).all()
    
    # Action type breakdown
    action_breakdown = db.query(
        AuditLog.action,
        func.count(AuditLog.id).label('count')
    ).filter(
        AuditLog.timestamp >= start_date
    ).group_by(AuditLog.action).order_by(desc('count')).all()
    
    return {
        "period_days": days,
        "daily_logins": [
            {"date": row.date.isoformat(), "unique_logins": row.unique_logins}
            for row in daily_logins
        ],
        "role_distribution": [
            {"role": row.role, "count": row.count}
            for row in role_distribution
        ],
        "most_active_users": [
            {
                "username": row.username,
                "full_name": row.full_name,
                "action_count": row.action_count
            }
            for row in most_active
        ],
        "action_breakdown": [
            {"action": row.action, "count": row.count}
            for row in action_breakdown
        ]
    }

@router.get("/alumni-analytics")
async def get_alumni_analytics(
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get comprehensive alumni analytics"""
    
    # Graduation year distribution
    graduation_years = db.query(
        Alumni.graduation_year,
        func.count(Alumni.id).label('count')
    ).group_by(Alumni.graduation_year).order_by(Alumni.graduation_year).all()
    
    # Department distribution
    departments = db.query(
        Alumni.department,
        func.count(Alumni.id).label('count')
    ).group_by(Alumni.department).order_by(desc('count')).all()
    
    # Geographic distribution
    geographic = db.query(
        Alumni.country,
        Alumni.city,
        func.count(Alumni.id).label('count')
    ).filter(
        Alumni.country.isnot(None)
    ).group_by(Alumni.country, Alumni.city).order_by(desc('count')).limit(20).all()
    
    # Industry distribution
    industries = db.query(
        Alumni.industry,
        func.count(Alumni.id).label('count')
    ).filter(
        Alumni.industry.isnot(None)
    ).group_by(Alumni.industry).order_by(desc('count')).all()
    
    # Contact completeness
    contact_stats = db.query(
        func.sum(case((Alumni.email.isnot(None), 1), else_=0)).label('has_email'),
        func.sum(case((Alumni.phone.isnot(None), 1), else_=0)).label('has_phone'),
        func.sum(case((Alumni.address.isnot(None), 1), else_=0)).label('has_address'),
        func.sum(case((Alumni.linkedin_url.isnot(None), 1), else_=0)).label('has_linkedin'),
        func.count(Alumni.id).label('total')
    ).first()
    
    # Recent additions (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    recent_additions = db.query(Alumni).filter(
        Alumni.created_at >= thirty_days_ago
    ).count()
    
    return {
        "graduation_years": [
            {"year": row.graduation_year, "count": row.count}
            for row in graduation_years
        ],
        "departments": [
            {"department": row.department, "count": row.count}
            for row in departments
        ],
        "geographic_distribution": [
            {
                "country": row.country,
                "city": row.city,
                "count": row.count
            }
            for row in geographic
        ],
        "industries": [
            {"industry": row.industry, "count": row.count}
            for row in industries if row.industry
        ],
        "contact_completeness": {
            "total_alumni": contact_stats.total,
            "has_email": contact_stats.has_email,
            "has_phone": contact_stats.has_phone,
            "has_address": contact_stats.has_address,
            "has_linkedin": contact_stats.has_linkedin,
            "email_percentage": round((contact_stats.has_email / contact_stats.total) * 100, 2) if contact_stats.total > 0 else 0,
            "phone_percentage": round((contact_stats.has_phone / contact_stats.total) * 100, 2) if contact_stats.total > 0 else 0,
            "address_percentage": round((contact_stats.has_address / contact_stats.total) * 100, 2) if contact_stats.total > 0 else 0,
            "linkedin_percentage": round((contact_stats.has_linkedin / contact_stats.total) * 100, 2) if contact_stats.total > 0 else 0
        },
        "recent_additions_30d": recent_additions
    }

@router.get("/web-mining-analytics")
async def get_web_mining_analytics(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get web mining performance analytics"""
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Success rate by source type
    source_stats = db.query(
        WebScrapingLog.source_type,
        func.count(WebScrapingLog.id).label('total_attempts'),
        func.sum(case((WebScrapingLog.success == True, 1), else_=0)).label('successful')
    ).filter(
        WebScrapingLog.scraping_date >= start_date
    ).group_by(WebScrapingLog.source_type).all()
    
    # Daily scraping volume
    daily_volume = db.query(
        func.date(WebScrapingLog.scraping_date).label('date'),
        func.count(WebScrapingLog.id).label('attempts'),
        func.sum(case((WebScrapingLog.success == True, 1), else_=0)).label('successful')
    ).filter(
        WebScrapingLog.scraping_date >= start_date
    ).group_by(func.date(WebScrapingLog.scraping_date)).order_by('date').all()
    
    # Error analysis
    error_analysis = db.query(
        WebScrapingLog.error_message,
        func.count(WebScrapingLog.id).label('count')
    ).filter(
        WebScrapingLog.scraping_date >= start_date,
        WebScrapingLog.success == False,
        WebScrapingLog.error_message.isnot(None)
    ).group_by(WebScrapingLog.error_message).order_by(desc('count')).limit(10).all()
    
    # Alumni with recent successful scraping
    recently_updated = db.query(Alumni).join(
        WebScrapingLog, Alumni.id == WebScrapingLog.alumni_id
    ).filter(
        WebScrapingLog.scraping_date >= start_date,
        WebScrapingLog.success == True
    ).distinct().count()
    
    return {
        "period_days": days,
        "source_performance": [
            {
                "source_type": row.source_type,
                "total_attempts": row.total_attempts,
                "successful": row.successful,
                "success_rate": round((row.successful / row.total_attempts) * 100, 2) if row.total_attempts > 0 else 0
            }
            for row in source_stats
        ],
        "daily_volume": [
            {
                "date": row.date.isoformat(),
                "attempts": row.attempts,
                "successful": row.successful,
                "success_rate": round((row.successful / row.attempts) * 100, 2) if row.attempts > 0 else 0
            }
            for row in daily_volume
        ],
        "error_analysis": [
            {"error_message": row.error_message, "count": row.count}
            for row in error_analysis
        ],
        "recently_updated_alumni": recently_updated
    }

@router.get("/system-performance")
async def get_system_performance(
    hours: int = Query(24, ge=1, le=168, description="Number of hours to analyze"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get system performance metrics"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    # API response times
    response_times = db.query(
        func.avg(AuditLog.duration_ms).label('avg_response_time'),
        func.max(AuditLog.duration_ms).label('max_response_time'),
        func.min(AuditLog.duration_ms).label('min_response_time'),
        func.count(AuditLog.id).label('total_requests')
    ).filter(
        AuditLog.timestamp >= start_time,
        AuditLog.duration_ms.isnot(None)
    ).first()
    
    # Error rates by status code
    status_codes = db.query(
        AuditLog.response_status,
        func.count(AuditLog.id).label('count')
    ).filter(
        AuditLog.timestamp >= start_time,
        AuditLog.response_status.isnot(None)
    ).group_by(AuditLog.response_status).order_by(AuditLog.response_status).all()
    
    # Most accessed endpoints
    endpoints = db.query(
        AuditLog.request_path,
        func.count(AuditLog.id).label('hits'),
        func.avg(AuditLog.duration_ms).label('avg_response_time')
    ).filter(
        AuditLog.timestamp >= start_time,
        AuditLog.request_path.isnot(None)
    ).group_by(AuditLog.request_path).order_by(desc('hits')).limit(10).all()
    
    # Hourly request volume
    hourly_volume = db.query(
        func.date_trunc('hour', AuditLog.timestamp).label('hour'),
        func.count(AuditLog.id).label('requests')
    ).filter(
        AuditLog.timestamp >= start_time
    ).group_by(func.date_trunc('hour', AuditLog.timestamp)).order_by('hour').all()
    
    return {
        "period_hours": hours,
        "response_times": {
            "avg_ms": round(response_times.avg_response_time, 2) if response_times.avg_response_time else 0,
            "max_ms": response_times.max_response_time or 0,
            "min_ms": response_times.min_response_time or 0,
            "total_requests": response_times.total_requests
        },
        "status_codes": [
            {"status_code": row.response_status, "count": row.count}
            for row in status_codes
        ],
        "top_endpoints": [
            {
                "path": row.request_path,
                "hits": row.hits,
                "avg_response_time": round(row.avg_response_time, 2) if row.avg_response_time else 0
            }
            for row in endpoints
        ],
        "hourly_volume": [
            {
                "hour": row.hour.isoformat(),
                "requests": row.requests
            }
            for row in hourly_volume
        ]
    }

@router.get("/security-analytics")
async def get_security_analytics(
    days: int = Query(7, ge=1, le=30, description="Number of days to analyze"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Get security-related analytics"""
    
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Failed login attempts
    failed_logins = db.query(
        AuditLog.ip_address,
        func.count(AuditLog.id).label('failed_attempts')
    ).filter(
        AuditLog.action == "LOGIN",
        AuditLog.success == False,
        AuditLog.timestamp >= start_date
    ).group_by(AuditLog.ip_address).order_by(desc('failed_attempts')).limit(10).all()
    
    # Unusual activity patterns
    unusual_activity = db.query(
        AuditLog.user_id,
        User.username,
        func.count(AuditLog.id).label('action_count'),
        func.count(func.distinct(AuditLog.ip_address)).label('unique_ips')
    ).join(User, AuditLog.user_id == User.id).filter(
        AuditLog.timestamp >= start_date
    ).group_by(AuditLog.user_id, User.username).having(
        func.count(func.distinct(AuditLog.ip_address)) > 3  # Users with more than 3 different IPs
    ).order_by(desc('unique_ips')).all()
    
    # Administrative actions
    admin_actions = db.query(
        User.username,
        AuditLog.action,
        func.count(AuditLog.id).label('count')
    ).join(User, AuditLog.user_id == User.id).filter(
        AuditLog.timestamp >= start_date,
        AuditLog.action.in_(["USER_CREATE", "USER_UPDATE", "USER_DELETE", "ROLE_CHANGE"])
    ).group_by(User.username, AuditLog.action).order_by(desc('count')).all()
    
    # Error rates by user
    user_errors = db.query(
        User.username,
        func.count(AuditLog.id).label('error_count')
    ).join(User, AuditLog.user_id == User.id).filter(
        AuditLog.timestamp >= start_date,
        AuditLog.success == False
    ).group_by(User.username).order_by(desc('error_count')).limit(10).all()
    
    return {
        "period_days": days,
        "failed_logins_by_ip": [
            {"ip_address": row.ip_address, "failed_attempts": row.failed_attempts}
            for row in failed_logins
        ],
        "unusual_activity": [
            {
                "username": row.username,
                "action_count": row.action_count,
                "unique_ips": row.unique_ips
            }
            for row in unusual_activity
        ],
        "admin_actions": [
            {
                "username": row.username,
                "action": row.action,
                "count": row.count
            }
            for row in admin_actions
        ],
        "user_errors": [
            {"username": row.username, "error_count": row.error_count}
            for row in user_errors
        ]
    }