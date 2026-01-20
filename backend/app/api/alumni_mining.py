"""
Alumni Mining API endpoints
Handles alumni-specific mining operations and data integration
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Dict, List, Optional, Any
from pydantic import BaseModel
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.models import User
from app.services.alumni_mining_service import AlumniMiningService

router = APIRouter(prefix="/alumni-mining", tags=["Alumni Mining"])

# Request/Response models
class StartMiningRequest(BaseModel):
    sources: Optional[List[str]] = None
    priority: Optional[int] = 1

class MiningFilters(BaseModel):
    mining_status: Optional[str] = None
    department: Optional[str] = None
    graduation_year: Optional[int] = None
    needs_mining: Optional[bool] = None

class UpdateMiningPreferencesRequest(BaseModel):
    mining_enabled: Optional[bool] = None
    mining_consent_granted: Optional[bool] = None
    preferred_mining_frequency: Optional[str] = None
    excluded_sources: Optional[List[str]] = None
    mining_priority: Optional[int] = None

# Alumni mining endpoints
@router.get("/alumni", summary="Get alumni with mining data")
async def get_alumni_with_mining_data(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    mining_status: Optional[str] = Query(None, description="Filter by mining status"),
    department: Optional[str] = Query(None, description="Filter by department"),
    graduation_year: Optional[int] = Query(None, description="Filter by graduation year"),
    needs_mining: Optional[bool] = Query(None, description="Filter alumni that need mining"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get alumni with their mining status and summary data"""
    service = AlumniMiningService(db)
    
    filters = {}
    if mining_status:
        filters["mining_status"] = mining_status
    if department:
        filters["department"] = department
    if graduation_year:
        filters["graduation_year"] = graduation_year
    if needs_mining is not None:
        filters["needs_mining"] = needs_mining
    
    return service.get_alumni_with_mining_data(
        page=page, 
        per_page=per_page, 
        filters=filters
    )

@router.get("/alumni/{alumni_id}", summary="Get alumni mining details")
async def get_alumni_mining_details(
    alumni_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get detailed mining information for a specific alumni"""
    try:
        service = AlumniMiningService(db)
        return service.get_alumni_mining_details(alumni_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/alumni/{alumni_id}/start-mining", summary="Start mining for alumni")
async def start_mining_for_alumni(
    alumni_id: int,
    request: StartMiningRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Start a new mining activity for a specific alumni"""
    try:
        service = AlumniMiningService(db)
        activity_id = await service.start_mining_for_alumni(
            alumni_id=alumni_id,
            sources=request.sources,
            priority=request.priority,
            user_id=current_user.id
        )
        
        return {
            "message": "Mining activity started successfully",
            "activity_id": activity_id,
            "alumni_id": alumni_id
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start mining: {str(e)}")

@router.get("/activities/{activity_id}", summary="Get mining activity status")
async def get_mining_activity_status(
    activity_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get real-time status of a mining activity"""
    try:
        service = AlumniMiningService(db)
        return service.get_mining_activity_status(activity_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.put("/alumni/{alumni_id}/preferences", summary="Update mining preferences")
async def update_mining_preferences(
    alumni_id: int,
    request: UpdateMiningPreferencesRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update mining preferences for an alumni"""
    try:
        from app.models.models import Alumni
        
        alumni = db.query(Alumni).filter(Alumni.id == alumni_id).first()
        if not alumni:
            raise HTTPException(status_code=404, detail="Alumni not found")
        
        # Update preferences
        if request.mining_enabled is not None:
            alumni.mining_enabled = request.mining_enabled
        if request.mining_consent_granted is not None:
            alumni.mining_consent_granted = request.mining_consent_granted
            if request.mining_consent_granted:
                alumni.mining_consent_date = datetime.utcnow()
        if request.preferred_mining_frequency is not None:
            alumni.preferred_mining_frequency = request.preferred_mining_frequency
        if request.excluded_sources is not None:
            alumni.excluded_sources = request.excluded_sources
        if request.mining_priority is not None:
            alumni.mining_priority = request.mining_priority
        
        db.commit()
        
        return {
            "message": "Mining preferences updated successfully",
            "alumni_id": alumni_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update preferences: {str(e)}")

@router.post("/queue-eligible", summary="Queue mining for eligible alumni")
async def queue_mining_for_eligible_alumni(
    max_queue_size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Queue mining activities for alumni that need mining"""
    try:
        service = AlumniMiningService(db)
        activity_ids = service.queue_mining_for_eligible_alumni(max_queue_size)
        
        return {
            "message": f"Queued mining for {len(activity_ids)} alumni",
            "activity_ids": activity_ids,
            "total_queued": len(activity_ids)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to queue mining: {str(e)}")

# Statistics and analytics endpoints
@router.get("/statistics", summary="Get mining statistics")
async def get_mining_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get overall mining statistics"""
    try:
        from app.models.models import Alumni, MiningActivity, MiningActivityStatus
        from sqlalchemy import func, desc
        
        # Basic counts
        total_alumni = db.query(Alumni).filter(Alumni.is_active == True).count()
        mining_enabled = db.query(Alumni).filter(
            Alumni.is_active == True,
            Alumni.mining_enabled == True
        ).count()
        mining_consented = db.query(Alumni).filter(
            Alumni.is_active == True,
            Alumni.mining_consent_granted == True
        ).count()
        
        # Mining status distribution
        status_counts = db.query(
            Alumni.mining_status,
            func.count(Alumni.id)
        ).filter(Alumni.is_active == True).group_by(Alumni.mining_status).all()
        
        # Recent activity stats
        recent_activities = db.query(MiningActivity).filter(
            MiningActivity.created_at >= datetime.utcnow() - timedelta(days=30)
        ).count()
        
        successful_activities = db.query(MiningActivity).filter(
            MiningActivity.status == MiningActivityStatus.COMPLETED,
            MiningActivity.created_at >= datetime.utcnow() - timedelta(days=30)
        ).count()
        
        # Quality score statistics
        avg_quality_score = db.query(func.avg(Alumni.mining_data_quality_score)).filter(
            Alumni.mining_data_quality_score != None
        ).scalar()
        
        return {
            "total_alumni": total_alumni,
            "mining_enabled": mining_enabled,
            "mining_consented": mining_consented,
            "status_distribution": dict(status_counts),
            "recent_activities_30_days": recent_activities,
            "successful_activities_30_days": successful_activities,
            "average_quality_score": round(avg_quality_score, 3) if avg_quality_score else 0,
            "success_rate": round((successful_activities / recent_activities) * 100, 1) if recent_activities > 0 else 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")

@router.get("/sources/performance", summary="Get source performance metrics")
async def get_source_performance(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get performance metrics for each mining source"""
    try:
        from app.models.models import WebScrapingLog
        from sqlalchemy import func
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        # Source performance stats
        source_stats = db.query(
            WebScrapingLog.source_type,
            func.count(WebScrapingLog.id).label('total_attempts'),
            func.sum(func.cast(WebScrapingLog.success, db.Integer)).label('successful_attempts'),
            func.avg(func.cast(WebScrapingLog.success, db.Float)).label('success_rate')
        ).filter(
            WebScrapingLog.scraping_date >= cutoff_date
        ).group_by(WebScrapingLog.source_type).all()
        
        return {
            "period_days": days,
            "source_performance": [
                {
                    "source_type": stat.source_type,
                    "total_attempts": stat.total_attempts,
                    "successful_attempts": stat.successful_attempts,
                    "success_rate": round(stat.success_rate * 100, 1) if stat.success_rate else 0
                }
                for stat in source_stats
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get source performance: {str(e)}")