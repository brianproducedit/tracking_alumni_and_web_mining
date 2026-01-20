"""
Alumni Mining Integration Service
Handles the connection between alumni profiles and web mining activities
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_
import uuid
import json
import asyncio
import logging

from app.models.models import Alumni, MiningActivity, MiningActivityStatus, WebScrapingLog
from app.services.web_mining_service import WebMiningService

logger = logging.getLogger(__name__)


class AlumniMiningService:
    """Service to manage alumni-mining integration and operations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.web_mining_service = WebMiningService(db)
    
    # Alumni-specific mining operations
    async def start_mining_for_alumni(self, alumni_id: int, sources: List[str] = None, 
                                    priority: int = 1, user_id: int = None) -> str:
        """Start a new mining activity for a specific alumni"""
        alumni = self.db.query(Alumni).filter(Alumni.id == alumni_id).first()
        if not alumni:
            raise ValueError(f"Alumni with ID {alumni_id} not found")
        
        if not alumni.can_be_mined():
            raise ValueError(f"Alumni {alumni.full_name} cannot be mined due to restrictions")
        
        # Default sources if none specified
        if not sources:
            sources = ["google_scholar", "linkedin", "researchgate", "university_directory", "company_websites"]
        
        # Filter out excluded sources
        if alumni.excluded_sources:
            sources = [s for s in sources if s not in alumni.excluded_sources]
        
        # Create mining activity
        activity_id = str(uuid.uuid4())
        mining_activity = MiningActivity(
            alumni_id=alumni_id,
            activity_id=activity_id,
            sources_requested=sources,
            total_sources=len(sources),
            priority=priority,
            created_by=user_id,
            started_at=datetime.utcnow(),
            status=MiningActivityStatus.IN_PROGRESS
        )
        
        self.db.add(mining_activity)
        
        # Update alumni status
        alumni.update_mining_status("in_progress", activity_id)
        
        self.db.commit()
        
        # Start the actual mining process (async)
        # This would typically be queued for background processing
        await self._execute_mining_activity(mining_activity)
        
        return activity_id
    
    async def _execute_mining_activity(self, activity: MiningActivity):
        """Execute the mining activity for all requested sources"""
        alumni = activity.alumni
        
        for source_type in activity.sources_requested:
            try:
                # Update source status to in_progress
                activity.update_source_progress(source_type, "in_progress")
                self.db.commit()
                
                # Perform mining for this source
                results = await self._mine_source_for_alumni(alumni, source_type)
                
                # Update source status to completed
                results_count = len(results.get("data", [])) if results and "data" in results else 0
                activity.update_source_progress(source_type, "completed", results_count)
                
                # Store detailed results in mining_results
                if not activity.mining_results:
                    activity.mining_results = {}
                activity.mining_results[source_type] = results
                
            except Exception as e:
                # Update source status to failed
                activity.update_source_progress(source_type, "failed", 0, str(e))
            
            self.db.commit()
        
        # Calculate overall quality score and create summary
        quality_score = self._calculate_data_quality_score(activity)
        activity.data_quality_score = quality_score
        
        # Create mining summary for alumni
        summary = self._create_mining_summary(activity)
        alumni.update_mining_status(
            "completed" if activity.successful_sources > 0 else "failed",
            activity.activity_id,
            activity.total_results_found,
            quality_score,
            summary
        )
        
        self.db.commit()
    
    async def _mine_source_for_alumni(self, alumni: Alumni, source_type: str) -> Dict[str, Any]:
        """Mine a specific source for an alumni"""
        try:
            if source_type == "google_scholar":
                return await self.web_mining_service.search_google_scholar(
                    alumni.full_name, 
                    alumni.department
                )
            elif source_type == "linkedin":
                return await self.web_mining_service.search_linkedin(alumni.full_name)
            elif source_type == "researchgate":
                return await self.web_mining_service.search_researchgate(alumni.full_name)
            elif source_type == "university_directory":
                # Assuming we have university domain from alumni data
                university_domain = "university.edu"  # This should come from config or alumni data
                return self.web_mining_service.search_university_directory(
                    alumni.full_name, 
                    university_domain
                )
            elif source_type == "company_websites":
                if alumni.current_company:
                    return await self.web_mining_service.search_company_websites(
                        alumni.full_name, 
                        alumni.current_company
                    )
            
            return {"error": f"Unknown source type: {source_type}"}
            
        except Exception as e:
            return {"error": str(e)}
    
    def _calculate_data_quality_score(self, activity: MiningActivity) -> float:
        """Calculate overall data quality score for a mining activity"""
        if not activity.mining_results:
            return 0.0
        
        total_score = 0.0
        source_count = 0
        
        for source_type, results in activity.mining_results.items():
            if "error" not in results:
                # Base score on successful completion
                score = 0.5
                
                # Add points for data richness
                if "data" in results and results["data"]:
                    score += 0.3
                    
                    # Add points for specific data types
                    data = results["data"]
                    if isinstance(data, dict):
                        if data.get("publications"):
                            score += 0.1
                        if data.get("current_position"):
                            score += 0.1
                        if data.get("contact_info"):
                            score += 0.1
                
                total_score += min(score, 1.0)
                source_count += 1
        
        return total_score / source_count if source_count > 0 else 0.0
    
    def _create_mining_summary(self, activity: MiningActivity) -> Dict[str, Any]:
        """Create a mining summary for UI display"""
        sources_summary = {}
        latest_findings = []
        
        for source_type in activity.sources_requested:
            progress = activity.source_progress.get(source_type, {})
            sources_summary[source_type] = {
                "status": progress.get("status", "pending"),
                "results_count": progress.get("results_count", 0),
                "completed_at": progress.get("completed_at"),
                "error": progress.get("error")
            }
            
            # Extract latest findings
            if activity.mining_results and source_type in activity.mining_results:
                results = activity.mining_results[source_type]
                if "data" in results and results["data"]:
                    # Extract key information for quick display
                    data = results["data"]
                    if isinstance(data, dict):
                        if data.get("current_position"):
                            latest_findings.append({
                                "source": source_type,
                                "type": "position",
                                "value": data["current_position"],
                                "found_at": progress.get("completed_at")
                            })
                        if data.get("publications"):
                            latest_findings.append({
                                "source": source_type,
                                "type": "publications",
                                "value": f"{len(data['publications'])} publications found",
                                "found_at": progress.get("completed_at")
                            })
        
        return {
            "sources": sources_summary,
            "latest_findings": latest_findings[:5],  # Keep only latest 5
            "total_sources": activity.total_sources,
            "successful_sources": activity.successful_sources,
            "total_results": activity.total_results_found,
            "quality_score": activity.data_quality_score
        }
    
    # Query methods for UI
    def get_alumni_with_mining_data(self, page: int = 1, per_page: int = 50, 
                                  filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get alumni with their mining status and summary data"""
        query = self.db.query(Alumni).filter(Alumni.is_active == True)
        
        # Apply filters
        if filters:
            if filters.get("mining_status"):
                query = query.filter(Alumni.mining_status == filters["mining_status"])
            if filters.get("department"):
                query = query.filter(Alumni.department == filters["department"])
            if filters.get("graduation_year"):
                query = query.filter(Alumni.graduation_year == filters["graduation_year"])
            if filters.get("needs_mining"):
                # Filter for alumni that need mining
                query = query.filter(and_(
                    Alumni.mining_enabled == True,
                    Alumni.mining_consent_granted == True,
                    or_(
                        Alumni.last_successful_mining == None,
                        Alumni.last_successful_mining < datetime.utcnow() - timedelta(days=30)
                    )
                ))
        
        # Pagination
        total = query.count()
        alumni_list = query.offset((page - 1) * per_page).limit(per_page).all()
        
        # Add mining summary data
        alumni_data = []
        for alumni in alumni_list:
            alumni_dict = {
                "id": alumni.id,
                "full_name": alumni.full_name,
                "email": alumni.email,
                "graduation_year": alumni.graduation_year,
                "department": alumni.department,
                "current_company": alumni.current_company,
                "current_position": alumni.current_job_title,
                "mining_status": alumni.mining_status,
                "mining_summary": alumni.get_mining_summary_display(),
                "can_be_mined": alumni.can_be_mined(),
                "needs_mining": alumni.needs_mining()
            }
            alumni_data.append(alumni_dict)
        
        return {
            "alumni": alumni_data,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page
        }
    
    def get_alumni_mining_details(self, alumni_id: int) -> Dict[str, Any]:
        """Get detailed mining information for a specific alumni"""
        alumni = self.db.query(Alumni).filter(Alumni.id == alumni_id).first()
        if not alumni:
            raise ValueError(f"Alumni with ID {alumni_id} not found")
        
        # Get recent mining activities
        recent_activities = self.db.query(MiningActivity).filter(
            MiningActivity.alumni_id == alumni_id
        ).order_by(desc(MiningActivity.created_at)).limit(10).all()
        
        # Get mining logs
        mining_logs = self.db.query(WebScrapingLog).filter(
            WebScrapingLog.alumni_id == alumni_id
        ).order_by(desc(WebScrapingLog.scraping_date)).limit(20).all()
        
        return {
            "alumni": {
                "id": alumni.id,
                "full_name": alumni.full_name,
                "email": alumni.email,
                "mining_status": alumni.mining_status,
                "mining_enabled": alumni.mining_enabled,
                "mining_consent_granted": alumni.mining_consent_granted,
                "last_mining_attempt": alumni.last_mining_attempt.isoformat() if alumni.last_mining_attempt else None,
                "last_successful_mining": alumni.last_successful_mining.isoformat() if alumni.last_successful_mining else None,
                "mining_results_count": alumni.mining_results_count,
                "mining_data_quality_score": alumni.mining_data_quality_score,
                "mining_summary": alumni.get_mining_summary_display(),
                "can_be_mined": alumni.can_be_mined(),
                "needs_mining": alumni.needs_mining()
            },
            "recent_activities": [
                {
                    "id": activity.id,
                    "activity_id": activity.activity_id,
                    "status": activity.status.value,
                    "sources_requested": activity.sources_requested,
                    "progress_percentage": activity.progress_percentage,
                    "total_results_found": activity.total_results_found,
                    "data_quality_score": activity.data_quality_score,
                    "started_at": activity.started_at.isoformat() if activity.started_at else None,
                    "completed_at": activity.completed_at.isoformat() if activity.completed_at else None,
                    "source_progress": activity.source_progress
                }
                for activity in recent_activities
            ],
            "mining_logs": [
                {
                    "id": log.id,
                    "source_type": log.source_type,
                    "source_url": log.source_url,
                    "success": log.success,
                    "scraping_date": log.scraping_date.isoformat(),
                    "error_message": log.error_message,
                    "data_extracted": log.data_extracted
                }
                for log in mining_logs
            ]
        }
    
    def get_mining_activity_status(self, activity_id: str) -> Dict[str, Any]:
        """Get real-time status of a mining activity"""
        activity = self.db.query(MiningActivity).filter(
            MiningActivity.activity_id == activity_id
        ).first()
        
        if not activity:
            raise ValueError(f"Mining activity {activity_id} not found")
        
        return {
            "activity_id": activity.activity_id,
            "alumni_id": activity.alumni_id,
            "alumni_name": activity.alumni.full_name,
            "status": activity.status.value,
            "progress_percentage": activity.progress_percentage,
            "total_sources": activity.total_sources,
            "completed_sources": activity.completed_sources,
            "successful_sources": activity.successful_sources,
            "failed_sources": activity.failed_sources,
            "total_results_found": activity.total_results_found,
            "data_quality_score": activity.data_quality_score,
            "source_progress": activity.source_progress,
            "started_at": activity.started_at.isoformat() if activity.started_at else None,
            "estimated_completion": activity.estimated_completion.isoformat() if activity.estimated_completion else None,
            "estimated_time_remaining": activity.estimated_time_remaining,
            "error_message": activity.error_message
        }
    
    # Bulk operations
    def queue_mining_for_eligible_alumni(self, max_queue_size: int = 10) -> List[str]:
        """Queue mining activities for alumni that need mining"""
        eligible_alumni = self.db.query(Alumni).filter(
            Alumni.mining_enabled == True,
            Alumni.mining_consent_granted == True,
            Alumni.is_active == True,
            or_(
                Alumni.mining_status == "never_mined",
                and_(
                    Alumni.last_successful_mining != None,
                    Alumni.last_successful_mining < datetime.utcnow() - timedelta(days=30)
                )
            )
        ).order_by(Alumni.mining_priority.desc()).limit(max_queue_size).all()
        
        activity_ids = []
        for alumni in eligible_alumni:
            if alumni.needs_mining():
                try:
                    activity_id = asyncio.run(self.start_mining_for_alumni(alumni.id))
                    activity_ids.append(activity_id)
                except Exception as e:
                    logger.error(f"Failed to queue mining for alumni {alumni.id}: {e}")
        
        return activity_ids