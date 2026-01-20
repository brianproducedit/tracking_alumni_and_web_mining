"""
Web Mining API Routes
Provides endpoints for ethical alumni data mining from public sources
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Path, BackgroundTasks, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, require_roles
from app.models.models import User, Alumni, WebScrapingLog, UserRole
from app.models.schemas import APIResponse
from app.services.web_mining_service import WebMiningService
from app.services.alumni_service import AlumniService
import asyncio
from datetime import datetime

router = APIRouter(prefix="/web-mining", tags=["Web Mining"])


@router.post("/search/alumni/{alumni_id}", response_model=APIResponse)
async def search_alumni_data(
    background_tasks: BackgroundTasks,
    alumni_id: str = Path(..., description="Alumni ID to search for"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.STAFF]))
):
    """
    Initiate comprehensive web mining search for an alumni
    
    Requires Admin or Staff role
    Runs asynchronously in the background
    """
    # Check if alumni exists
    alumni_service = AlumniService(db)
    alumni = alumni_service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check if alumni has consented to data mining
    # Use existing data_consent and scraping_enabled fields as primary check
    if not (alumni.data_consent and alumni.scraping_enabled):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Alumni has not consented to data mining. Please update consent settings first."
        )
    
    # Add background task for web mining
    background_tasks.add_task(
        perform_alumni_web_mining,
        alumni_id,
        db
    )
    
    return APIResponse(
        success=True,
        message=f"Web mining search initiated for alumni {alumni.first_name} {alumni.last_name}",
        data={
            "alumni_id": alumni_id,
            "status": "initiated",
            "estimated_completion": "5-10 minutes"
        }
    )


@router.post("/search/batch", response_model=APIResponse)
async def batch_search_alumni(
    background_tasks: BackgroundTasks,
    alumni_ids: List[str] = Query(..., description="List of alumni IDs to search"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.STAFF]))
):
    """
    Initiate batch web mining search for multiple alumni
    
    Requires Admin or Staff role
    """
    if len(alumni_ids) > 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 10 alumni can be processed in a single batch"
        )
    
    alumni_service = AlumniService(db)
    valid_alumni = []
    invalid_alumni = []
    no_consent_alumni = []
    
    # Validate all alumni IDs and check consent
    for alumni_id in alumni_ids:
        alumni = alumni_service.get_alumni_by_id(alumni_id)
        if not alumni:
            invalid_alumni.append(alumni_id)
            continue
        
        # Use existing data_consent and scraping_enabled fields
        if not (alumni.data_consent and alumni.scraping_enabled):
            no_consent_alumni.append(alumni_id)
            continue
        
        valid_alumni.append(alumni_id)
    
    if not valid_alumni:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid alumni with consent found for batch processing"
        )
    
    # Add background task for batch processing
    background_tasks.add_task(
        perform_batch_web_mining,
        valid_alumni,
        db
    )
    
    return APIResponse(
        success=True,
        message=f"Batch web mining initiated for {len(valid_alumni)} alumni",
        data={
            "processed_count": len(valid_alumni),
            "invalid_alumni": invalid_alumni,
            "no_consent_alumni": no_consent_alumni,
            "status": "initiated",
            "estimated_completion": f"{len(valid_alumni) * 2}-{len(valid_alumni) * 5} minutes"
        }
    )


@router.get("/history/{alumni_id}")
async def get_alumni_mining_history(
    alumni_id: str = Path(..., description="Alumni ID"),
    days: int = Query(30, ge=1, le=365, description="Number of days to look back"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get web mining history for an alumni
    
    Alumni can view their own history, Admin/Staff can view any history
    """
    # Check if alumni exists and permissions
    alumni_service = AlumniService(db)
    alumni = alumni_service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == "Alumni" and 
        alumni.user_id != current_user.user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own mining history"
        )
    
    # Get mining history
    mining_service = WebMiningService(db)
    history = mining_service.get_scraping_history(alumni_id, days)
    
    # Format response
    formatted_history = []
    for log in history:
        formatted_history.append({
            "id": log.id,
            "source_type": log.source_type,
            "source_url": log.source_url,
            "scraping_date": log.scraping_date,
            "success": log.success,
            "error_message": log.error_message,
            "data_extracted": log.data_extracted,
            "requests_made": log.requests_made
        })
    
    return {
        "alumni_id": alumni_id,
        "history_period_days": days,
        "total_attempts": len(formatted_history),
        "successful_attempts": len([h for h in formatted_history if h["success"]]),
        "history": formatted_history
    }


@router.get("/statistics", response_model=Dict[str, Any])
async def get_mining_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "staff"]))
):
    """
    Get web mining statistics
    
    Requires Admin or Staff role
    """
    mining_service = WebMiningService(db)
    stats = mining_service.get_scraping_statistics()
    
    return stats


@router.get("/sources/status")
async def get_sources_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "staff"]))
):
    """
    Get status of different mining sources
    
    Requires Admin or Staff role
    """
    mining_service = WebMiningService(db)
    
    sources_status = {
        "google_scholar": {
            "available": True,
            "daily_limit": mining_service.daily_request_limit,
            "requests_today": 0,
            "rate_limit": f"{mining_service.min_delay}-{mining_service.max_delay} seconds"
        },
        "university_directory": {
            "available": True,
            "daily_limit": mining_service.daily_request_limit,
            "requests_today": 0,
            "rate_limit": f"{mining_service.min_delay}-{mining_service.max_delay} seconds"
        },
        "researchgate": {
            "available": True,
            "daily_limit": mining_service.daily_request_limit,
            "requests_today": 0,
            "rate_limit": f"{mining_service.min_delay}-{mining_service.max_delay} seconds"
        },
        "linkedin": {
            "available": True,
            "daily_limit": mining_service.daily_request_limit,
            "requests_today": 0,
            "rate_limit": f"{mining_service.min_delay}-{mining_service.max_delay} seconds",
            "note": "Limited functionality due to LinkedIn's restrictions"
        },
        "company_websites": {
            "available": True,
            "daily_limit": mining_service.daily_request_limit,
            "requests_today": 0,
            "rate_limit": f"{mining_service.min_delay}-{mining_service.max_delay} seconds"
        }
    }
    
    # Update actual request counts for today
    today = datetime.utcnow().date()
    for source_type in sources_status.keys():
        count = db.query(WebScrapingLog).filter(
            WebScrapingLog.source_type == source_type,
            WebScrapingLog.scraping_date >= today
        ).count()
        sources_status[source_type]["requests_today"] = count
        sources_status[source_type]["remaining_today"] = (
            mining_service.daily_request_limit - count
        )
    
    return {
        "last_updated": datetime.utcnow(),
        "sources": sources_status,
        "ethical_guidelines": {
            "rate_limiting": "Implemented to respect website policies",
            "robots_txt": "Respected for all automated requests",
            "consent_required": "Alumni must consent to data mining",
            "data_retention": "Only publicly available information is collected",
            "privacy_compliance": "GDPR and similar privacy laws compliant"
        }
    }


@router.get("/activities")
async def get_recent_activities(
    limit: int = Query(20, ge=1, le=100, description="Number of recent activities to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "staff"]))
):
    """
    Get recent web mining activities
    
    Requires Admin or Staff role
    """
    # Get recent web scraping logs
    recent_logs = (
        db.query(WebScrapingLog)
        .order_by(WebScrapingLog.scraping_date.desc())
        .limit(limit)
        .all()
    )
    
    activities = []
    for log in recent_logs:
        # Get alumni info for context
        alumni = db.query(Alumni).filter(Alumni.alumni_id == log.alumni_id).first()
        alumni_name = f"{alumni.first_name} {alumni.last_name}" if alumni else "Unknown"
        
        activity = {
            "id": log.id,
            "alumni_id": log.alumni_id,
            "alumni_name": alumni_name,
            "source": log.source_type,
            "status": "success" if log.success else "failed",
            "description": f"Mining {log.source_type} for {alumni_name}",
            "timestamp": log.scraping_date.isoformat() if log.scraping_date else None,
            "duration": None,  # response_time field doesn't exist in model
            "results_count": len(log.data_extracted) if log.data_extracted else 0,
            "error_message": log.error_message if not log.success else None
        }
        activities.append(activity)
    
    return {
        "activities": activities,
        "total_count": len(activities),
        "limit": limit
    }


@router.post("/alumni/{alumni_id}/consent", response_model=APIResponse)
async def update_mining_consent(
    alumni_id: str = Path(..., description="Alumni ID"),
    consent: bool = Query(..., description="Consent status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update alumni consent for data mining
    
    Alumni can update their own consent, Admin/Staff can update any consent
    """
    alumni_service = AlumniService(db)
    alumni = alumni_service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == "Alumni" and 
        alumni.user_id != current_user.user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own consent settings"
        )
    
    # Update privacy settings
    privacy_settings = alumni.privacy_settings or {}
    privacy_settings["data_mining_consent"] = consent
    privacy_settings["consent_updated_at"] = datetime.utcnow().isoformat()
    privacy_settings["consent_updated_by"] = current_user.user_id
    
    # Update alumni record
    from app.models.schemas import AlumniUpdate
    alumni_data = AlumniUpdate(privacy_settings=privacy_settings)
    updated_alumni = alumni_service.update_alumni(alumni_id, alumni_data, current_user.user_id)
    
    return APIResponse(
        success=True,
        message=f"Data mining consent {'granted' if consent else 'revoked'} for alumni {alumni.first_name} {alumni.last_name}",
        data={
            "alumni_id": alumni_id,
            "consent_status": consent,
            "updated_at": privacy_settings["consent_updated_at"]
        }
    )


# Background tasks
async def perform_alumni_web_mining(alumni_id: str, db: Session):
    """Background task to perform web mining for a single alumni"""
    try:
        mining_service = WebMiningService(db)
        alumni_service = AlumniService(db)
        
        alumni = alumni_service.get_alumni_by_id(alumni_id)
        if not alumni:
            return
        
        # Perform comprehensive search
        results = await mining_service.comprehensive_alumni_search(alumni)
        
        # Update alumni record with new data if found
        if results.get("data_found"):
            # Extract useful information to update alumni profile
            updated_data = {}
            
            # From Google Scholar
            scholar_data = results["data_found"].get("google_scholar", {})
            if scholar_data and "error" not in scholar_data:
                achievements = alumni.achievements or []
                if scholar_data.get("citations", 0) > 0:
                    achievements.append(f"Google Scholar Citations: {scholar_data['citations']}")
                if scholar_data.get("h_index", 0) > 0:
                    achievements.append(f"H-Index: {scholar_data['h_index']}")
                
                updated_data["achievements"] = achievements
                
                # Update research interests as skills
                interests = scholar_data.get("research_interests", [])
                if interests:
                    skills = alumni.skills or []
                    for interest in interests:
                        if interest not in skills:
                            skills.append(interest)
                    updated_data["skills"] = skills
            
            # From University Directory
            uni_data = results["data_found"].get("university_directory", {})
            if uni_data and "error" not in uni_data and uni_data.get("profile_url"):
                social_links = alumni.social_media_links or {}
                social_links["university_profile"] = uni_data["profile_url"]
                updated_data["social_media_links"] = social_links
            
            # Update alumni if we have new data
            if updated_data:
                from app.models.schemas import AlumniUpdate
                alumni_update = AlumniUpdate(**updated_data)
                alumni_service.update_alumni(alumni_id, alumni_update, "web_mining_service")
        
    except Exception as e:
        import logging
        from app.core.config import settings
        logger = logging.getLogger("web_mining")
        if settings.DEBUG_REQUEST_LOGS:
            logger.exception("web mining failed", extra={"alumni_id": alumni_id})


async def perform_batch_web_mining(alumni_ids: List[str], db: Session):
    """Background task to perform web mining for multiple alumni"""
    for alumni_id in alumni_ids:
        try:
            await perform_alumni_web_mining(alumni_id, db)
            # Add delay between each alumni to be respectful
            await asyncio.sleep(10)
        except Exception as e:
            import logging
            from app.core.config import settings
            logger = logging.getLogger("web_mining")
            if settings.DEBUG_REQUEST_LOGS:
                logger.exception("batch web mining failed", extra={"alumni_id": alumni_id})
            continue