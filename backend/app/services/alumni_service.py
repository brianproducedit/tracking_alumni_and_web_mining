"""
Alumni Service Layer
Handles alumni-related business logic and database operations
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from app.models.models import Alumni, AlumniContacts, AlumniEmployment, AlumniEducation, User
from app.models.schemas import (
    AlumniCreate, AlumniUpdate, AlumniResponse,
    AlumniContactsCreate, AlumniContactsUpdate,
    AlumniEmploymentCreate, AlumniEmploymentUpdate,
    AlumniEducationCreate, AlumniEducationUpdate
)
from datetime import datetime, date, timedelta
import uuid


class AlumniService:
    """Service class for alumni management operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # Core CRUD Operations
    def create_alumni(self, alumni_data: AlumniCreate, creator_id: str) -> Alumni:
        """Create a new alumni record aligned to ORM columns.

        Maps incoming schema fields to actual SQLAlchemy columns. Handles all mobile app fields.
        """
        # Generate external reg_number if not provided (use student_id or synthetic)
        reg_number = alumni_data.student_id or alumni_data.alumni_id
        if not reg_number:
            reg_number = f"ALU{datetime.now().strftime('%Y%m%d')}{str(uuid.uuid4())[:6].upper()}"

        db_alumni = Alumni(
            reg_number=reg_number,
            user_id=None,  # user mapping optional; schema user_id is str but ORM expects int
            first_name=alumni_data.first_name,
            last_name=alumni_data.last_name,
            middle_name=alumni_data.middle_name,  # Optional
            email=alumni_data.email,  # Optional - mobile app field
            phone=alumni_data.phone,  # Optional - mobile app field
            graduation_year=alumni_data.graduation_year,
            degree=alumni_data.degree_program,
            department=alumni_data.department,
            faculty=alumni_data.faculty,
            gpa=alumni_data.gpa,  # Optional
            current_job_title=alumni_data.current_employment_status or alumni_data.current_position,  # Optional - mobile app fields
            current_company=alumni_data.current_company,  # Optional - mobile app field
            linkedin_url=alumni_data.linkedin_url,  # Optional - mobile app field
            data_consent=alumni_data.web_scraping_consent if alumni_data.web_scraping_consent is not None else True,  # Optional with default
            skills=alumni_data.skills,  # Optional
        )
        
        print(f"DEBUG: Creating alumni with data: {alumni_data.dict()}")
        print(f"DEBUG: Mapped to database fields - email: {db_alumni.email}, phone: {db_alumni.phone}, job_title: {db_alumni.current_job_title}, company: {db_alumni.current_company}, linkedin: {db_alumni.linkedin_url}, consent: {db_alumni.data_consent}")

        self.db.add(db_alumni)
        self.db.commit()
        self.db.refresh(db_alumni)
        return db_alumni
    
    def get_alumni_by_id(self, alumni_id: str) -> Optional[Alumni]:
        """Get alumni by primary key ID."""
        try:
            # Try to convert to integer for primary key lookup
            pk_id = int(alumni_id)
            return self.db.query(Alumni).filter(Alumni.id == pk_id).first()
        except ValueError:
            # If not an integer, try reg_number lookup as fallback
            return self.db.query(Alumni).filter(Alumni.reg_number == alumni_id).first()
    
    def get_alumni_by_user_id(self, user_id: str) -> Optional[Alumni]:
        """Get alumni by user ID"""
        return self.db.query(Alumni).filter(Alumni.user_id == user_id).first()
    
    def get_alumni_by_student_id(self, student_id: str) -> Optional[Alumni]:
        """Get alumni by student ID (maps to reg_number)."""
        return self.db.query(Alumni).filter(Alumni.reg_number == student_id).first()
    
    def get_all_alumni(self, skip: int = 0, limit: int = 100) -> List[Alumni]:
        """Get all alumni with pagination"""
        return self.db.query(Alumni).offset(skip).limit(limit).all()
    
    def update_alumni(self, alumni_id: str, alumni_data: AlumniUpdate, updater_id: str) -> Optional[Alumni]:
        """Update alumni record"""
        db_alumni = self.get_alumni_by_id(alumni_id)
        if not db_alumni:
            return None
        
        # Update fields that are provided
        update_data = alumni_data.dict(exclude_unset=True)
        print(f"DEBUG: Updating alumni {alumni_id} with data: {update_data}")
        
        # Comprehensive field mapping from schema to database columns
        field_map = {
            "degree_program": "degree", 
            "student_id": "reg_number", 
            "alumni_id": "reg_number",
            "current_employment_status": "current_job_title",  # Map employment status to job title
            "current_position": "current_job_title",  # Both map to same field
            "linkedin_url": "linkedin_url",
            "web_scraping_consent": "data_consent",
            "scraping_enabled": "scraping_enabled"
        }
        
        fields_updated = []
        for field, value in update_data.items():
            target = field_map.get(field, field)
            if hasattr(db_alumni, target):
                old_value = getattr(db_alumni, target)
                # Only update if value is not None (preserve existing data for None values)
                if value is not None:
                    setattr(db_alumni, target, value)
                    fields_updated.append(f"{target}: {old_value} -> {value}")
            elif hasattr(db_alumni, field):  # Fallback to original field name
                old_value = getattr(db_alumni, field)
                # Only update if value is not None (preserve existing data for None values)
                if value is not None:
                    setattr(db_alumni, field, value)
                    fields_updated.append(f"{field}: {old_value} -> {value}")
            else:
                print(f"DEBUG: Field '{field}' (target: '{target}') not found in Alumni model")
        
        print(f"DEBUG: Fields updated: {fields_updated}")
        
        # Only set updated_at since updated_by field doesn't exist in Alumni model
        db_alumni.updated_at = datetime.utcnow()
        
        try:
            self.db.commit()
            self.db.refresh(db_alumni)
            print(f"DEBUG: Successfully updated alumni {alumni_id}")
            return db_alumni
        except Exception as e:
            print(f"DEBUG: Error updating alumni {alumni_id}: {e}")
            self.db.rollback()
            raise e
    
    def delete_alumni(self, alumni_id: str) -> bool:
        """Delete alumni record (hard delete)"""
        db_alumni = self.get_alumni_by_id(alumni_id)
        if not db_alumni:
            return False
        
        # Actually delete the record from the database
        self.db.delete(db_alumni)
        self.db.commit()
        return True
    
    # Search and Filter Operations
    def search_alumni(
        self,
        query: Optional[str] = None,
        graduation_year: Optional[int] = None,
        degree_program: Optional[str] = None,
        faculty: Optional[str] = None,
        department: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Dict[str, Any]:
        """Search alumni with basic filters mapping to existing columns."""
        query_filter = self.db.query(Alumni)

        if query:
            text_filter = or_(
                Alumni.first_name.ilike(f"%{query}%"),
                Alumni.last_name.ilike(f"%{query}%"),
                Alumni.reg_number.ilike(f"%{query}%"),
                Alumni.degree.ilike(f"%{query}%"),
                Alumni.faculty.ilike(f"%{query}%"),
                Alumni.department.ilike(f"%{query}%")
            )
            query_filter = query_filter.filter(text_filter)

        if graduation_year:
            query_filter = query_filter.filter(Alumni.graduation_year == graduation_year)
        if degree_program:
            query_filter = query_filter.filter(Alumni.degree.ilike(f"%{degree_program}%"))
        if faculty:
            query_filter = query_filter.filter(Alumni.faculty.ilike(f"%{faculty}%"))
        if department:
            query_filter = query_filter.filter(Alumni.department.ilike(f"%{department}%"))

        total_count = query_filter.count()
        alumni_list = query_filter.offset(skip).limit(limit).all()

        return {
            "alumni": alumni_list,
            "total_count": total_count,
            "page": (skip // limit) + 1,
            "total_pages": (total_count + limit - 1) // limit,
            "has_next": skip + limit < total_count,
            "has_prev": skip > 0
        }
    
    def get_alumni_statistics(self) -> Dict[str, Any]:
        """Get alumni statistics and analytics"""
        # NOTE: The Alumni SQLAlchemy model currently differs from the Pydantic schemas/service
        # assumptions (e.g., it uses id/reg_number/degree instead of alumni_id/student_id/degree_program
        # and lacks verification_status/current_status). To avoid runtime errors we only compute
        # statistics for columns that actually exist on the model and supply empty distributions
        # for the schema-required keys that have no corresponding columns yet.

        total_alumni = self.db.query(Alumni).count()

        # Graduation year distribution (column exists)
        graduation_stats = self.db.query(
            Alumni.graduation_year,
            func.count(Alumni.id).label('count')
        ).group_by(Alumni.graduation_year).order_by(Alumni.graduation_year.desc()).all()

        # Faculty distribution (column exists)
        faculty_stats = self.db.query(
            Alumni.faculty,
            func.count(Alumni.id).label('count')
        ).group_by(Alumni.faculty).order_by(func.count(Alumni.id).desc()).all()

        # Optional / missing columns: verification_status & current_status are not present
        # Provide empty lists so the response matches AlumniStatisticsResponse
        verification_stats = []
        status_stats = []

        # Recently added alumni (last 30 days) using created_at
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_alumni = self.db.query(Alumni).filter(Alumni.created_at >= thirty_days_ago).count()

        return {
            "total_alumni": total_alumni,
            "recent_alumni_30_days": recent_alumni,
            "graduation_year_distribution": [
                {"year": stat[0], "count": stat[1]} for stat in graduation_stats
            ],
            "faculty_distribution": [
                {"faculty": stat[0], "count": stat[1]} for stat in faculty_stats
            ],
            "verification_status_distribution": [
                {"status": stat[0], "count": stat[1]} for stat in verification_stats
            ],
            "current_status_distribution": [
                {"status": stat[0], "count": stat[1]} for stat in status_stats
            ]
        }
    
    # Contact Management
    def add_alumni_contact(self, contact_data: AlumniContactsCreate, creator_id: str) -> AlumniContacts:
        """Add contact information for alumni"""
        db_contact = AlumniContacts(
            **contact_data.dict(),
            created_by=creator_id,
            created_at=datetime.utcnow()
        )
        
        self.db.add(db_contact)
        self.db.commit()
        self.db.refresh(db_contact)
        return db_contact
    
    def get_alumni_contacts(self, alumni_id: str) -> List[AlumniContacts]:
        """Get all contacts for an alumni"""
        return self.db.query(AlumniContacts).filter(
            AlumniContacts.alumni_id == alumni_id
        ).all()
    
    def update_alumni_contact(self, contact_id: int, contact_data: AlumniContactsUpdate, updater_id: str) -> Optional[AlumniContacts]:
        """Update alumni contact information"""
        db_contact = self.db.query(AlumniContacts).filter(
            AlumniContacts.id == contact_id
        ).first()
        
        if not db_contact:
            return None
        
        update_data = contact_data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_contact, field, value)
        
        db_contact.updated_by = updater_id
        db_contact.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(db_contact)
        return db_contact
    
    # Employment Management
    def add_alumni_employment(self, employment_data: AlumniEmploymentCreate, creator_id: str) -> AlumniEmployment:
        """Add employment record for alumni"""
        db_employment = AlumniEmployment(
            **employment_data.dict(),
            created_by=creator_id,
            created_at=datetime.utcnow()
        )
        
        self.db.add(db_employment)
        self.db.commit()
        self.db.refresh(db_employment)
        return db_employment
    
    def get_alumni_employment_history(self, alumni_id: str) -> List[AlumniEmployment]:
        """Get employment history for an alumni"""
        return self.db.query(AlumniEmployment).filter(
            AlumniEmployment.alumni_id == alumni_id
        ).order_by(AlumniEmployment.start_date.desc()).all()
    
    # Education Management
    def add_alumni_education(self, education_data: AlumniEducationCreate, creator_id: str) -> AlumniEducation:
        """Add education record for alumni"""
        db_education = AlumniEducation(
            **education_data.dict(),
            created_by=creator_id,
            created_at=datetime.utcnow()
        )
        
        self.db.add(db_education)
        self.db.commit()
        self.db.refresh(db_education)
        return db_education
    
    def get_alumni_education_history(self, alumni_id: str) -> List[AlumniEducation]:
        """Get education history for an alumni"""
        return self.db.query(AlumniEducation).filter(
            AlumniEducation.alumni_id == alumni_id
        ).order_by(AlumniEducation.start_date.desc()).all()
    
    def verify_alumni(self, alumni_id: str, verifier_id: str, status: str = "Verified") -> Optional[Alumni]:
        """Verify alumni account"""
        db_alumni = self.get_alumni_by_id(alumni_id)
        if not db_alumni:
            return None
        # verification_status not persisted; placeholder only
        db_alumni.updated_by = verifier_id
        db_alumni.updated_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(db_alumni)
        return db_alumni