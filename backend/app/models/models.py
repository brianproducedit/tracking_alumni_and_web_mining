from sqlalchemy import Column, Integer, String, Text, DateTime, Date, Boolean, Float, ForeignKey, Enum, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from typing import Optional
from datetime import datetime, timedelta
import enum
import uuid
import os

Base = declarative_base()

# Use JSONB for PostgreSQL, fallback to JSON for SQLite
def JsonType():
    """Return JSONB for PostgreSQL, JSON for other databases"""
    database_url = os.getenv("DATABASE_URL", "")
    if "postgresql" in database_url:
        return JSONB
    return JSON

class UserRole(enum.Enum):
    SUPER_ADMIN = "super_admin"  # Can manage all admins and users
    ADMIN = "admin"              # Can manage staff and alumni
    STAFF = "staff"              # Can view/edit alumni data
    ALUMNUS = "alumnus"          # Self-service only
    DRIVER = "driver"            # Vehicle operations only

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="staff")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Alumni(Base):
    __tablename__ = "alumni"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Optional if they haven't registered
    reg_number = Column(String(50), unique=True, index=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    middle_name = Column(String(100), nullable=True)
    
    # Academic Information
    graduation_year = Column(Integer, nullable=False)
    degree = Column(String(255), nullable=False)
    department = Column(String(255), nullable=False)
    faculty = Column(String(255), nullable=False)
    gpa = Column(Float, nullable=True)
    
    # Contact Information
    email = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    
    # Professional Information
    current_job_title = Column(String(255), nullable=True)
    current_company = Column(String(255), nullable=True)
    industry = Column(String(100), nullable=True)
    linkedin_url = Column(String(500), nullable=True)
    # Use JSONB for PostgreSQL, JSON for SQLite
    skills = Column(JsonType(), nullable=True)
    
    # Web Mining Data
    web_data = Column(JsonType(), nullable=True)  # JSONB for PostgreSQL performance
    last_scraped_at = Column(DateTime(timezone=True), nullable=True)
    scraping_enabled = Column(Boolean, default=True)
    data_consent = Column(Boolean, default=False)
    
    # Enhanced Mining Integration
    mining_status = Column(String(50), default="never_mined")  # never_mined, pending, in_progress, completed, failed
    last_mining_activity_id = Column(String(100), nullable=True)  # Reference to latest MiningActivity
    mining_results_count = Column(Integer, default=0)  # Total results found across all sources
    mining_data_quality_score = Column(Float, nullable=True)  # 0-1 overall data quality score
    mining_summary = Column(JsonType(), nullable=True)  # Quick summary for UI display
    mining_enabled = Column(Boolean, default=True)  # Can this alumni be mined
    
    # Mining preferences and settings
    preferred_mining_frequency = Column(String(50), default="monthly")  # never, weekly, monthly, quarterly
    excluded_sources = Column(JsonType(), nullable=True)  # List of sources to exclude
    mining_priority = Column(Integer, default=1)  # 1-5 priority for queue ordering
    
    # Last mining attempt tracking
    last_mining_attempt = Column(DateTime(timezone=True), nullable=True)
    last_successful_mining = Column(DateTime(timezone=True), nullable=True)
    consecutive_mining_failures = Column(Integer, default=0)
    
    # Privacy and consent
    mining_consent_granted = Column(Boolean, default=False)
    mining_consent_date = Column(DateTime(timezone=True), nullable=True)
    data_retention_days = Column(Integer, default=365)  # How long to keep mined data
    
    # System fields
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", backref="alumni_profile")

    # Compatibility helpers: legacy service/schema code referenced fields that do not exist
    # (alumni_id, student_id, degree_program, current_status, verification_status, etc.).
    # Provide lightweight property shims so existing service calls don't 500; these map to
    # current columns or return None/defaults. Long-term fix: align schemas & service fully.
    @property
    def alumni_id(self):  # map to reg_number
        return self.reg_number

    @alumni_id.setter
    def alumni_id(self, value):
        self.reg_number = value

    @property
    def student_id(self):  # no direct column; reuse reg_number semantics
        return self.reg_number

    @student_id.setter
    def student_id(self, value):
        # retain backwards semantics; if reg_number already set, ignore unless blank
        if not self.reg_number:
            self.reg_number = value

    @property
    def degree_program(self):
        return self.degree

    @degree_program.setter
    def degree_program(self, value):
        self.degree = value

    @property
    def current_status(self):
        # Not tracked yet; infer simple status (Active if has user or profile updated recently)
        return "Active"

    @current_status.setter
    def current_status(self, value):
        # Placeholder: ignore until column added
        pass

    @property
    def verification_status(self):
        # Not tracked; default Pending
        return "Pending"

    @verification_status.setter
    def verification_status(self, value):
        # Placeholder
        pass

    @property
    def full_name(self):
        """Generate full name from first, middle, and last names"""
        parts = [self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        parts.append(self.last_name)
        return " ".join(parts)

    @property 
    def current_position(self):
        """Map current_job_title to current_position for frontend compatibility"""
        return self.current_job_title

    @current_position.setter
    def current_position(self, value):
        self.current_job_title = value
    
    # Mining-related helper methods
    def can_be_mined(self) -> bool:
        """Check if this alumni can be mined"""
        return (
            self.mining_enabled and 
            self.scraping_enabled and 
            self.mining_consent_granted and
            self.is_active
        )
    
    def needs_mining(self) -> bool:
        """Check if this alumni needs mining based on frequency settings"""
        if not self.can_be_mined():
            return False
        
        if not self.last_successful_mining:
            return True
        
        from datetime import timedelta
        frequency_days = {
            "never": 0,
            "weekly": 7,
            "monthly": 30,
            "quarterly": 90
        }
        
        days = frequency_days.get(self.preferred_mining_frequency, 30)
        if days == 0:
            return False
        
        return (datetime.utcnow() - self.last_successful_mining).days >= days
    
    def update_mining_status(self, status: str, activity_id: str = None, results_count: int = None, 
                           quality_score: float = None, summary: dict = None):
        """Update mining status and related fields"""
        self.mining_status = status
        
        if activity_id:
            self.last_mining_activity_id = activity_id
        
        if status == "in_progress":
            self.last_mining_attempt = datetime.utcnow()
        elif status == "completed":
            self.last_successful_mining = datetime.utcnow()
            self.consecutive_mining_failures = 0
            if results_count is not None:
                self.mining_results_count = results_count
            if quality_score is not None:
                self.mining_data_quality_score = quality_score
            if summary is not None:
                self.mining_summary = summary
        elif status == "failed":
            self.consecutive_mining_failures += 1
    
    def get_mining_summary_display(self) -> dict:
        """Get mining summary formatted for UI display"""
        if not self.mining_summary:
            return {
                "status": self.mining_status,
                "results_count": self.mining_results_count,
                "quality_score": self.mining_data_quality_score,
                "last_mined": self.last_successful_mining.isoformat() if self.last_successful_mining else None,
                "sources_summary": {}
            }
        
        return {
            "status": self.mining_status,
            "results_count": self.mining_results_count,
            "quality_score": self.mining_data_quality_score,
            "last_mined": self.last_successful_mining.isoformat() if self.last_successful_mining else None,
            "sources_summary": self.mining_summary.get("sources", {}),
            "latest_findings": self.mining_summary.get("latest_findings", [])
        }

# Add indexes for better search performance
Index('idx_alumni_graduation_year', Alumni.graduation_year)
Index('idx_alumni_department', Alumni.department)
Index('idx_alumni_city', Alumni.city)
Index('idx_alumni_company', Alumni.current_company)
Index('idx_alumni_mining_status', Alumni.mining_status)
Index('idx_alumni_mining_enabled', Alumni.mining_enabled)
Index('idx_alumni_last_mining_attempt', Alumni.last_mining_attempt)
Index('idx_alumni_mining_priority', Alumni.mining_priority)

class Vehicle(Base):
    __tablename__ = "vehicles"
    
    id = Column(Integer, primary_key=True, index=True)
    vehicle_number = Column(String(50), unique=True, index=True, nullable=False)
    make = Column(String(100), nullable=False)
    model = Column(String(100), nullable=False)
    year = Column(Integer, nullable=False)
    capacity = Column(Integer, nullable=False)  # Passenger capacity
    
    # Current status
    is_active = Column(Boolean, default=True)
    current_driver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # IoT Device Information
    device_id = Column(String(100), unique=True, nullable=True)
    device_imei = Column(String(50), unique=True, nullable=True)
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    current_driver = relationship("User", foreign_keys=[current_driver_id])

class VehicleTracking(Base):
    __tablename__ = "vehicle_tracking"
    
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    device_id = Column(String(100), nullable=False)
    
    # Location data
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    altitude = Column(Float, nullable=True)
    speed = Column(Float, nullable=False)  # km/h
    heading = Column(Float, nullable=True)  # degrees
    
    # Sensor data
    accelerometer_x = Column(Float, nullable=True)
    accelerometer_y = Column(Float, nullable=True)
    accelerometer_z = Column(Float, nullable=True)
    
    # Vehicle status
    engine_status = Column(Boolean, nullable=True)
    fuel_level = Column(Float, nullable=True)  # percentage
    
    # Calculated fields
    is_moving = Column(Boolean, default=False)
    harsh_braking = Column(Boolean, default=False)
    harsh_acceleration = Column(Boolean, default=False)
    speeding = Column(Boolean, default=False)
    
    # Timestamps
    device_timestamp = Column(DateTime(timezone=True), nullable=False)
    received_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    vehicle = relationship("Vehicle", backref="tracking_data")

class Event(Base):
    __tablename__ = "events"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Event details
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    location = Column(String(255), nullable=False)
    venue = Column(String(255), nullable=True)
    max_attendees = Column(Integer, nullable=True)
    
    # Organizer
    organized_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Transportation
    transport_required = Column(Boolean, default=False)
    pickup_locations = Column(JsonType(), nullable=True)  # Array of pickup points
    
    # Status
    is_active = Column(Boolean, default=True)
    registration_open = Column(Boolean, default=True)
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    organizer = relationship("User", foreign_keys=[organized_by])

class EventRegistration(Base):
    __tablename__ = "event_registrations"
    
    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    alumni_id = Column(Integer, ForeignKey("alumni.id"), nullable=False)
    
    # Transportation
    needs_transport = Column(Boolean, default=False)
    pickup_location = Column(String(255), nullable=True)
    assigned_vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)
    
    # Registration details
    registration_date = Column(DateTime(timezone=True), server_default=func.now())
    attendance_confirmed = Column(Boolean, default=False)
    checked_in = Column(Boolean, default=False)
    check_in_time = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    event = relationship("Event", backref="registrations")
    alumni = relationship("Alumni", backref="event_registrations")
    assigned_vehicle = relationship("Vehicle", backref="event_assignments")

class WebScrapingLog(Base):
    __tablename__ = "web_scraping_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    alumni_id = Column(Integer, ForeignKey("alumni.id"), nullable=False)
    source_url = Column(String(500), nullable=False)
    source_type = Column(String(100), nullable=False)  # linkedin, google_scholar, etc.
    
    # Scraping details
    scraping_date = Column(DateTime(timezone=True), server_default=func.now())
    success = Column(Boolean, nullable=False)
    error_message = Column(Text, nullable=True)
    data_extracted = Column(JsonType(), nullable=True)
    
    # Rate limiting
    requests_made = Column(Integer, default=1)
    
    # Relationships
    alumni = relationship("Alumni", backref="scraping_logs")

class MiningActivityStatus(enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class MiningActivity(Base):
    __tablename__ = "mining_activities"
    
    id = Column(Integer, primary_key=True, index=True)
    alumni_id = Column(Integer, ForeignKey("alumni.id"), nullable=False)
    
    # Activity metadata
    activity_id = Column(String(100), unique=True, nullable=False)  # UUID for tracking
    status = Column(Enum(MiningActivityStatus), default=MiningActivityStatus.PENDING)
    sources_requested = Column(JsonType(), nullable=False)  # List of source types to mine
    
    # Progress tracking
    total_sources = Column(Integer, nullable=False)
    completed_sources = Column(Integer, default=0)
    successful_sources = Column(Integer, default=0)
    failed_sources = Column(Integer, default=0)
    
    # Source-specific progress
    source_progress = Column(JsonType(), nullable=True)  # Detailed progress per source
    
    # Results summary
    total_results_found = Column(Integer, default=0)
    data_quality_score = Column(Float, nullable=True)  # 0-1 score
    mining_results = Column(JsonType(), nullable=True)  # Consolidated results
    
    # Timing
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    estimated_completion = Column(DateTime(timezone=True), nullable=True)
    
    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Configuration
    mining_config = Column(JsonType(), nullable=True)  # Source-specific settings
    priority = Column(Integer, default=1)  # 1-5 priority level
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    alumni = relationship("Alumni", backref="mining_activities")
    creator = relationship("User", foreign_keys=[created_by])
    
    # Methods for managing progress
    def update_source_progress(self, source_type: str, status: str, results_count: int = 0, error: str = None):
        """Update progress for a specific source"""
        if not self.source_progress:
            self.source_progress = {}
        
        self.source_progress[source_type] = {
            "status": status,
            "results_count": results_count,
            "completed_at": datetime.utcnow().isoformat() if status in ["completed", "failed"] else None,
            "error": error
        }
        
        # Update overall counters
        completed = sum(1 for s in self.source_progress.values() if s["status"] in ["completed", "failed"])
        successful = sum(1 for s in self.source_progress.values() if s["status"] == "completed")
        failed = sum(1 for s in self.source_progress.values() if s["status"] == "failed")
        
        self.completed_sources = completed
        self.successful_sources = successful
        self.failed_sources = failed
        self.total_results_found = sum(s.get("results_count", 0) for s in self.source_progress.values())
        
        # Update overall status
        if completed == self.total_sources:
            self.status = MiningActivityStatus.COMPLETED if successful > 0 else MiningActivityStatus.FAILED
            self.completed_at = datetime.utcnow()
        elif completed > 0:
            self.status = MiningActivityStatus.IN_PROGRESS
    
    @property
    def progress_percentage(self) -> float:
        """Calculate overall progress percentage"""
        if self.total_sources == 0:
            return 0.0
        return (self.completed_sources / self.total_sources) * 100
    
    @property
    def estimated_time_remaining(self) -> Optional[int]:
        """Estimate remaining time in minutes"""
        if not self.started_at or self.completed_sources == 0:
            return None
        
        elapsed_time = datetime.utcnow() - self.started_at
        time_per_source = elapsed_time.total_seconds() / self.completed_sources
        remaining_sources = self.total_sources - self.completed_sources
        
        return int((remaining_sources * time_per_source) / 60)  # Return in minutes

# Mining activity indexes
Index('idx_mining_activities_alumni_status', MiningActivity.alumni_id, MiningActivity.status)
Index('idx_mining_activities_status_priority', MiningActivity.status, MiningActivity.priority.desc())
Index('idx_mining_activities_created_at', MiningActivity.created_at.desc())
Index('idx_mining_activities_activity_id', MiningActivity.activity_id)

class AlumniContacts(Base):
    __tablename__ = "alumni_contacts"
    
    id = Column(Integer, primary_key=True, index=True)
    alumni_id = Column(Integer, ForeignKey("alumni.id"), nullable=False)  # Fixed: changed to alumni.id
    
    # Contact information
    contact_type = Column(String(50), nullable=False)  # email, phone, address, etc.
    contact_value = Column(String(255), nullable=False)
    label = Column(String(100), nullable=True)  # Home, Work, Personal, etc.
    is_primary = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(String(100), nullable=True)
    updated_by = Column(String(100), nullable=True)
    
    # Relationships
    alumni = relationship("Alumni", backref="contacts")

class AlumniEmployment(Base):
    __tablename__ = "alumni_employment"
    
    id = Column(Integer, primary_key=True, index=True)
    alumni_id = Column(Integer, ForeignKey("alumni.id"), nullable=False)  # Fixed: changed to alumni.id
    
    # Employment details
    company_name = Column(String(255), nullable=False)
    job_title = Column(String(255), nullable=False)
    industry = Column(String(100), nullable=True)
    location = Column(String(255), nullable=True)
    company_website = Column(String(500), nullable=True)
    
    # Employment period
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    is_current = Column(Boolean, default=False)
    
    # Additional information
    job_description = Column(Text, nullable=True)
    skills_used = Column(JsonType(), nullable=True)  # Array of skills
    achievements = Column(JsonType(), nullable=True)  # Array of achievements
    salary_range = Column(String(100), nullable=True)
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(String(100), nullable=True)
    updated_by = Column(String(100), nullable=True)
    
    # Relationships
    alumni = relationship("Alumni", backref="employment_history")

class AlumniEducation(Base):
    __tablename__ = "alumni_education"
    
    id = Column(Integer, primary_key=True, index=True)
    alumni_id = Column(Integer, ForeignKey("alumni.id"), nullable=False)  # Fixed: changed to alumni.id
    
    # Education details
    institution_name = Column(String(255), nullable=False)
    degree_type = Column(String(100), nullable=False)  # Bachelor's, Master's, PhD, etc.
    field_of_study = Column(String(255), nullable=False)
    location = Column(String(255), nullable=True)
    
    # Education period
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    is_completed = Column(Boolean, default=True)
    
    # Academic information
    gpa = Column(Float, nullable=True)
    honors = Column(String(255), nullable=True)
    activities = Column(JsonType(), nullable=True)  # Array of activities
    thesis_title = Column(String(500), nullable=True)
    advisor = Column(String(255), nullable=True)
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(String(100), nullable=True)
    updated_by = Column(String(100), nullable=True)
    
    # Relationships
    alumni = relationship("Alumni", backref="education_history")

# PostgreSQL-specific indexes for better performance
# These will be created during migration

# Alumni search indexes
Index('idx_alumni_search_text', Alumni.first_name, Alumni.last_name, Alumni.reg_number)
Index('idx_alumni_graduation_year', Alumni.graduation_year)
Index('idx_alumni_department', Alumni.department)
Index('idx_alumni_faculty', Alumni.faculty)
Index('idx_alumni_city_country', Alumni.city, Alumni.country)
Index('idx_alumni_company', Alumni.current_company)

# JSON/JSONB indexes for PostgreSQL (GIN indexes for JSONB queries)
# These will be added via custom migration script for PostgreSQL compatibility
# Index('idx_alumni_skills_gin', Alumni.skills, postgresql_using='gin')
# Index('idx_alumni_web_data_gin', Alumni.web_data, postgresql_using='gin')

# Vehicle tracking indexes for time-series queries
Index('idx_vehicle_tracking_vehicle_time', VehicleTracking.vehicle_id, VehicleTracking.device_timestamp.desc())
Index('idx_vehicle_tracking_location', VehicleTracking.latitude, VehicleTracking.longitude)
Index('idx_vehicle_tracking_device_time', VehicleTracking.device_id, VehicleTracking.device_timestamp.desc())

# Web scraping logs indexes
Index('idx_scraping_logs_alumni_date', WebScrapingLog.alumni_id, WebScrapingLog.scraping_date.desc())
Index('idx_scraping_logs_source_date', WebScrapingLog.source_type, WebScrapingLog.scraping_date.desc())

# Event and registration indexes
Index('idx_events_date_range', Event.start_date, Event.end_date)
Index('idx_event_registrations_event', EventRegistration.event_id)

# GPS Consent Management
class ConsentType(enum.Enum):
    EVENT_TRACKING = "event_tracking"      # GPS for event attendance
    FLEET_TRACKING = "fleet_tracking"      # Vehicle/fleet location
    ANALYTICS = "analytics"                # Anonymous location analytics
    EMERGENCY = "emergency"                # Emergency/safety tracking

class GPSConsent(Base):
    __tablename__ = "gps_consents"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    consent_type = Column(Enum(ConsentType), nullable=False)
    granted = Column(Boolean, default=False)
    granted_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    purpose = Column(Text, nullable=False)  # Clear explanation of purpose
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", backref="gps_consents")
    
    # Unique constraint per user per consent type
    __table_args__ = (
        Index('idx_gps_consent_user_type', user_id, consent_type),
    )

# Audit Logging for User Management
class AuditAction(enum.Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    ROLE_CHANGE = "role_change"
    ACTIVATE = "activate"
    DEACTIVATE = "deactivate"
    LOGIN = "login"
    LOGOUT = "logout"

class UserAuditLog(Base):
    __tablename__ = "user_audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    action = Column(Enum(AuditAction), nullable=False)
    target_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    performed_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Change details
    old_values = Column(JsonType(), nullable=True)  # Previous values
    new_values = Column(JsonType(), nullable=True)  # New values
    details = Column(Text, nullable=True)           # Additional context
    
    # Request metadata
    ip_address = Column(String(45), nullable=True)  # IPv6 support
    user_agent = Column(Text, nullable=True)
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    target_user = relationship("User", foreign_keys=[target_user_id], backref="audit_logs_target")
    performed_by = relationship("User", foreign_keys=[performed_by_id], backref="audit_logs_performed")
    
    # Indexes for audit queries
    __table_args__ = (
        Index('idx_audit_target_date', target_user_id, created_at.desc()),
        Index('idx_audit_performer_date', performed_by_id, created_at.desc()),
        Index('idx_audit_action_date', action, created_at.desc()),
    )

# Event-based GPS Tracking
class EventGPSTracking(Base):
    __tablename__ = "event_gps_tracking"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=True)
    
    # Location data
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy = Column(Float, nullable=True)  # GPS accuracy in meters
    altitude = Column(Float, nullable=True)
    
    # Context
    action = Column(String(50), nullable=False)  # check_in, check_out, update
    method = Column(String(50), nullable=False)  # qr_code, manual, automatic
    
    # Device information
    device_id = Column(String(255), nullable=True)
    device_type = Column(String(50), nullable=True)  # mobile, tablet, etc.
    
    # System fields
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", backref="gps_tracking")
    # event relationship will be added when Event model is available
    
    # Indexes for location and time queries
    __table_args__ = (
        Index('idx_event_gps_user_date', user_id, created_at.desc()),
        Index('idx_event_gps_location', latitude, longitude),
        Index('idx_event_gps_event_date', event_id, created_at.desc()),
    )
Index('idx_event_registrations_alumni', EventRegistration.alumni_id)

class AuditActionType(enum.Enum):
    # Authentication actions
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    
    # User management actions
    USER_CREATE = "user_create"
    USER_UPDATE = "user_update"
    USER_DELETE = "user_delete"
    USER_PERMANENT_DELETE = "user_permanent_delete"
    USER_ACTIVATE = "user_activate"
    USER_DEACTIVATE = "user_deactivate"
    USER_ROLE_CHANGE = "user_role_change"
    
    # Bulk operations
    BULK_USER_DEACTIVATE = "bulk_user_deactivate"
    BULK_USER_DELETE = "bulk_user_delete"
    BULK_USER_PERMANENT_DELETE = "bulk_user_permanent_delete"
    BULK_USER_ROLE_CHANGE = "bulk_user_role_change"
    
    # Alumni management
    ALUMNI_CREATE = "alumni_create"
    ALUMNI_UPDATE = "alumni_update"
    ALUMNI_DELETE = "alumni_delete"
    
    # Data access
    DATA_EXPORT = "data_export"
    DATA_IMPORT = "data_import"
    
    # System events
    SYSTEM_CONFIG_CHANGE = "system_config_change"
    API_ACCESS = "api_access"

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Who performed the action
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Nullable for system actions
    username = Column(String(100), nullable=True)  # Store username for audit trail even if user is deleted
    user_role = Column(String(50), nullable=True)  # Role at time of action
    
    # What action was performed
    action = Column(String(50), nullable=False)  # Use AuditActionType enum values
    resource_type = Column(String(50), nullable=True)  # user, alumni, vehicle, etc.
    resource_id = Column(String(50), nullable=True)  # ID of the affected resource
    
    # Action details
    description = Column(Text, nullable=True)  # Human-readable description
    old_values = Column(JsonType(), nullable=True)  # Previous state (for updates)
    new_values = Column(JsonType(), nullable=True)  # New state (for updates/creates)
    additional_data = Column(JsonType(), nullable=True)  # Additional context (renamed from metadata)
    
    # Request context
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    user_agent = Column(Text, nullable=True)
    request_method = Column(String(10), nullable=True)  # GET, POST, PUT, DELETE
    request_path = Column(String(255), nullable=True)  # API endpoint
    response_status = Column(Integer, nullable=True)  # HTTP status code
    
    # Timing
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    duration_ms = Column(Integer, nullable=True)  # Request duration in milliseconds
    
    # Success/failure
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    
    # Session information
    session_id = Column(String(255), nullable=True)
    
    # Relationships
    user = relationship("User", backref="audit_logs")
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_audit_logs_user_timestamp', user_id, timestamp.desc()),
        Index('idx_audit_logs_action_timestamp', action, timestamp.desc()),
        Index('idx_audit_logs_resource', resource_type, resource_id),
        Index('idx_audit_logs_timestamp', timestamp.desc()),
        Index('idx_audit_logs_ip_timestamp', ip_address, timestamp.desc()),
        Index('idx_audit_logs_success_timestamp', success, timestamp.desc()),
    )