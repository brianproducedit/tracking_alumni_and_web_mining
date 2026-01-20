from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from enum import Enum

class UserRole(str, Enum):
    # Align with SQLAlchemy enum values (lowercase) to avoid response validation errors
    SUPER_ADMIN = "super_admin"  # Can manage all admins and users
    ADMIN = "admin"              # Can manage staff and alumni
    STAFF = "staff"              # Can view/edit alumni data
    ALUMNI = "alumnus"           # Self-service only
    DRIVER = "driver"            # Vehicle operations only

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=255)
    role: UserRole = UserRole.STAFF

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None

class UserResponse(UserBase):
    id: int  # Changed from user_id: str to match database model
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True
        use_enum_values = True  # serialize as raw enum values (lowercase)

# Alumni Schemas
class AlumniBase(BaseModel):
    student_id: str = Field(..., min_length=3, max_length=50)
    first_name: str = Field(..., min_length=2, max_length=100)
    last_name: str = Field(..., min_length=2, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    full_name: Optional[str] = None  # Computed field for frontend convenience
    email: Optional[str] = None
    phone: Optional[str] = None
    graduation_year: int = Field(..., ge=1950, le=2030)
    degree: str = Field(..., min_length=2, max_length=255)  # Changed from degree_program to degree
    department: str = Field(..., min_length=2, max_length=255)
    faculty: str = Field(..., min_length=2, max_length=255)

class AlumniCreate(AlumniBase):
    alumni_id: Optional[int] = None
    user_id: Optional[str] = None
    current_employment_status: Optional[str] = None  # Mobile app field
    current_company: Optional[str] = None  # Mobile app field
    current_position: Optional[str] = None  # Mobile app field
    linkedin_url: Optional[str] = None  # Mobile app field
    web_scraping_consent: Optional[bool] = True  # Mobile app field
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    id_number: Optional[str] = None
    passport_number: Optional[str] = None
    gpa: Optional[float] = Field(None, ge=0.0, le=4.0)
    honors: Optional[str] = None
    current_status: Optional[str] = "Active"
    profile_picture_url: Optional[str] = None
    bio: Optional[str] = None
    skills: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    social_media_links: Optional[Dict[str, Any]] = None
    privacy_settings: Optional[Dict[str, Any]] = None
    verification_status: Optional[str] = "Pending"
    verification_documents: Optional[List[str]] = None
    last_contact_date: Optional[date] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None

class AlumniUpdate(BaseModel):
    student_id: Optional[str] = None  # Maps to reg_number
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    id_number: Optional[str] = None
    passport_number: Optional[str] = None
    graduation_year: Optional[int] = None
    degree: Optional[str] = None  # Changed from degree_program to degree
    faculty: Optional[str] = None
    department: Optional[str] = None
    gpa: Optional[float] = None
    honors: Optional[str] = None
    current_status: Optional[str] = None
    current_employment_status: Optional[str] = None  # Mobile app field
    current_company: Optional[str] = None  # Mobile app field
    current_position: Optional[str] = None  # Mobile app field
    linkedin_url: Optional[str] = None  # Mobile app field
    web_scraping_consent: Optional[bool] = None  # Mobile app field
    profile_picture_url: Optional[str] = None
    bio: Optional[str] = None
    skills: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    social_media_links: Optional[Dict[str, Any]] = None
    privacy_settings: Optional[Dict[str, Any]] = None
    verification_status: Optional[str] = None
    verification_documents: Optional[List[str]] = None
    last_contact_date: Optional[date] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None

class AlumniResponse(AlumniBase):
        """API response model for Alumni.

        Uses Pydantic v2 validation/serialization aliases so that:
            - Incoming ORM attribute 'id' is exposed to clients as 'alumni_id'
            - Incoming ORM attribute/column 'reg_number' is exposed as 'student_id'
            - Incoming ORM attribute 'current_job_title' is exposed as both
                current_employment_status & current_position fields (mobile compatibility)
            - Incoming ORM attribute 'degree' is exposed as 'degree' (frontend field name)
            - data_consent -> data_consent (mobile expects data_consent key)
        This eliminates earlier mobile deserialization error where 'student_id'
        was null because backend emitted 'reg_number'.
        """
        # Pydantic v2: validation_alias = source attribute/key, serialization_alias = output key
        alumni_id: int = Field(validation_alias="id", serialization_alias="alumni_id")
        student_id: str = Field(validation_alias="reg_number", serialization_alias="student_id")
        # Map backend degree field to frontend degree field (not degree_program)
        degree: str = Field(validation_alias="degree", serialization_alias="degree")

        user_id: Optional[str] = None
        email: Optional[str] = None
        phone: Optional[str] = None
        date_of_birth: Optional[date] = None
        gender: Optional[str] = None
        nationality: Optional[str] = None
        id_number: Optional[str] = None
        passport_number: Optional[str] = None
        gpa: Optional[float] = None
        honors: Optional[str] = None
        current_status: Optional[str] = "Active"
        # current_job_title appears in ORM; expose via two logical mobile fields
        current_employment_status: Optional[str] = Field(validation_alias="current_job_title", serialization_alias="current_employment_status", default=None)
        current_company: Optional[str] = None
        current_position: Optional[str] = Field(validation_alias="current_job_title", serialization_alias="current_position", default=None)
        linkedin_url: Optional[str] = None
        web_scraping_consent: Optional[bool] = Field(validation_alias="data_consent", serialization_alias="data_consent", default=None)
        scraping_enabled: Optional[bool] = Field(default=True)
        is_active: bool = Field(default=True)  # Add is_active field for frontend
        profile_picture_url: Optional[str] = None
        bio: Optional[str] = None
        skills: Optional[List[str]] = None
        achievements: Optional[List[str]] = None
        social_media_links: Optional[Dict[str, Any]] = None
        privacy_settings: Optional[Dict[str, Any]] = None
        verification_status: Optional[str] = "Pending"
        verification_documents: Optional[List[str]] = None
        last_contact_date: Optional[date] = None
        notes: Optional[str] = None
        tags: Optional[List[str]] = None
        created_at: datetime
        updated_at: Optional[datetime] = None
        created_by: Optional[str] = None
        updated_by: Optional[str] = None

        class Config:
                from_attributes = True
                populate_by_name = True  # allow hydration via field names
                # allow_population_by_field_name deprecated in v2; omit to silence warning

# Alumni Contacts Schemas
class AlumniContactsBase(BaseModel):
    contact_type: str = Field(..., min_length=3, max_length=50)
    contact_value: str = Field(..., min_length=3, max_length=255)
    is_primary: bool = False
    is_verified: bool = False

class AlumniContactsCreate(AlumniContactsBase):
    alumni_id: Optional[int] = None
    label: Optional[str] = None

class AlumniContactsUpdate(BaseModel):
    contact_type: Optional[str] = None
    contact_value: Optional[str] = None
    label: Optional[str] = None
    is_primary: Optional[bool] = None
    is_verified: Optional[bool] = None

class AlumniContactsResponse(AlumniContactsBase):
    id: int
    alumni_id: int
    label: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    created_by: Optional[str]
    updated_by: Optional[str]
    
    class Config:
        from_attributes = True

# Alumni Employment Schemas
class AlumniEmploymentBase(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=255)
    job_title: str = Field(..., min_length=2, max_length=255)
    start_date: date
    is_current: bool = False

class AlumniEmploymentCreate(AlumniEmploymentBase):
    alumni_id: Optional[int] = None
    end_date: Optional[date] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    company_website: Optional[str] = None
    job_description: Optional[str] = None
    skills_used: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    salary_range: Optional[str] = None

class AlumniEmploymentUpdate(BaseModel):
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    company_website: Optional[str] = None
    job_description: Optional[str] = None
    skills_used: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    salary_range: Optional[str] = None
    is_current: Optional[bool] = None

class AlumniEmploymentResponse(AlumniEmploymentBase):
    id: int
    alumni_id: int
    end_date: Optional[date]
    industry: Optional[str]
    location: Optional[str]
    company_website: Optional[str]
    job_description: Optional[str]
    skills_used: Optional[List[str]]
    achievements: Optional[List[str]]
    salary_range: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    created_by: Optional[str]
    updated_by: Optional[str]
    
    class Config:
        from_attributes = True

# Alumni Education Schemas
class AlumniEducationBase(BaseModel):
    institution_name: str = Field(..., min_length=2, max_length=255)
    degree_type: str = Field(..., min_length=2, max_length=100)
    field_of_study: str = Field(..., min_length=2, max_length=255)
    start_date: date

class AlumniEducationCreate(AlumniEducationBase):
    alumni_id: Optional[int] = None
    end_date: Optional[date] = None
    gpa: Optional[float] = None
    honors: Optional[str] = None
    location: Optional[str] = None
    activities: Optional[List[str]] = None
    thesis_title: Optional[str] = None
    advisor: Optional[str] = None
    is_completed: bool = True

class AlumniEducationUpdate(BaseModel):
    institution_name: Optional[str] = None
    degree_type: Optional[str] = None
    field_of_study: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    gpa: Optional[float] = None
    honors: Optional[str] = None
    location: Optional[str] = None
    activities: Optional[List[str]] = None
    thesis_title: Optional[str] = None
    advisor: Optional[str] = None
    is_completed: Optional[bool] = None

class AlumniEducationResponse(AlumniEducationBase):
    id: int
    alumni_id: int
    end_date: Optional[date]
    gpa: Optional[float]
    honors: Optional[str]
    location: Optional[str]
    activities: Optional[List[str]]
    thesis_title: Optional[str]
    advisor: Optional[str]
    is_completed: bool
    created_at: datetime
    updated_at: Optional[datetime]
    created_by: Optional[str]
    updated_by: Optional[str]
    
    class Config:
        from_attributes = True

# Vehicle Schemas
class VehicleBase(BaseModel):
    vehicle_number: str = Field(..., min_length=3, max_length=50)
    make: str = Field(..., min_length=2, max_length=100)
    model: str = Field(..., min_length=2, max_length=100)
    year: int = Field(..., ge=1990, le=2030)
    capacity: int = Field(..., ge=1, le=100)

class VehicleCreate(VehicleBase):
    device_id: Optional[str] = None
    device_imei: Optional[str] = None

class VehicleUpdate(BaseModel):
    vehicle_number: Optional[str] = None
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    capacity: Optional[int] = None
    is_active: Optional[bool] = None
    current_driver_id: Optional[str] = None
    device_id: Optional[str] = None
    device_imei: Optional[str] = None

class VehicleResponse(VehicleBase):
    vehicle_id: str
    is_active: bool
    current_driver_id: Optional[str]
    device_id: Optional[str]
    device_imei: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Vehicle Tracking Schemas
class VehicleTrackingCreate(BaseModel):
    vehicle_id: Optional[str] = None
    device_id: str
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    altitude: Optional[float] = None
    speed: float = Field(..., ge=0)
    heading: Optional[float] = Field(None, ge=0, le=360)
    accelerometer_x: Optional[float] = None
    accelerometer_y: Optional[float] = None
    accelerometer_z: Optional[float] = None
    engine_status: Optional[bool] = None
    fuel_level: Optional[float] = Field(None, ge=0, le=100)
    device_timestamp: datetime

class VehicleTrackingResponse(BaseModel):
    tracking_id: str
    vehicle_id: str
    device_id: str
    latitude: float
    longitude: float
    speed: float
    is_moving: bool
    harsh_braking: bool
    harsh_acceleration: bool
    speeding: bool
    device_timestamp: datetime
    received_at: datetime
    
    class Config:
        from_attributes = True

# Event Schemas
class EventBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    start_date: datetime
    end_date: datetime
    location: str = Field(..., min_length=3, max_length=255)
    venue: Optional[str] = None
    max_attendees: Optional[int] = Field(None, ge=1)
    transport_required: bool = False

class EventCreate(EventBase):
    pickup_locations: Optional[List[str]] = None

class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    location: Optional[str] = None
    venue: Optional[str] = None
    max_attendees: Optional[int] = None
    transport_required: Optional[bool] = None
    pickup_locations: Optional[List[str]] = None
    is_active: Optional[bool] = None
    registration_open: Optional[bool] = None

class EventResponse(EventBase):
    event_id: str
    organized_by: str
    pickup_locations: Optional[List[str]]
    is_active: bool
    registration_open: bool
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Alumni Search and Statistics Schemas
class AlumniSearchResponse(BaseModel):
    alumni: List[AlumniResponse]
    total_count: int
    page: int
    total_pages: int
    has_next: bool
    has_prev: bool

class AlumniStatisticsResponse(BaseModel):
    total_alumni: int
    recent_alumni_30_days: int
    graduation_year_distribution: List[Dict[str, Any]]
    faculty_distribution: List[Dict[str, Any]]
    verification_status_distribution: List[Dict[str, Any]]
    current_status_distribution: List[Dict[str, Any]]

# Authentication Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class LoginRequest(BaseModel):
    username: str
    password: str

# Vehicle Schemas
class VehicleBase(BaseModel):
    license_plate: str = Field(..., min_length=2, max_length=20)
    make: str = Field(..., min_length=2, max_length=50)
    model: str = Field(..., min_length=2, max_length=50)
    year: Optional[int] = Field(None, ge=1950, le=2030)
    color: Optional[str] = Field(None, max_length=30)
    vin: Optional[str] = Field(None, min_length=17, max_length=17)
    fuel_type: Optional[str] = Field(None, max_length=20)

class VehicleCreate(VehicleBase):
    assigned_alumni_id: Optional[int] = None

class VehicleUpdate(BaseModel):
    license_plate: Optional[str] = None
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    color: Optional[str] = None
    vin: Optional[str] = None
    fuel_type: Optional[str] = None
    assigned_alumni_id: Optional[int] = None
    status: Optional[str] = None

class VehicleResponse(VehicleBase):
    id: str
    assigned_alumni_id: Optional[int]
    status: str
    current_latitude: Optional[float]
    current_longitude: Optional[float]
    last_seen: Optional[datetime]
    total_mileage: Optional[float]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Location Schemas
class LocationBase(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    altitude: Optional[float] = None
    speed: Optional[float] = Field(None, ge=0)
    heading: Optional[float] = Field(None, ge=0, le=360)
    accuracy: Optional[float] = Field(None, ge=0)

class LocationCreate(LocationBase):
    vehicle_id: str
    timestamp: Optional[datetime] = None
    battery_level: Optional[int] = Field(None, ge=0, le=100)
    signal_strength: Optional[int] = Field(None, ge=0, le=100)

class LocationResponse(LocationBase):
    id: str
    vehicle_id: str
    timestamp: datetime
    address: Optional[str]
    battery_level: Optional[int]
    signal_strength: Optional[int]
    
    class Config:
        from_attributes = True

# API Response Schemas
class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    size: int
    pages: int

# Audit Log Schemas
class AuditActionType(str, Enum):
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

class AuditLogBase(BaseModel):
    action: str = Field(..., description="Action type performed")
    resource_type: Optional[str] = Field(None, description="Type of resource affected")
    resource_id: Optional[str] = Field(None, description="ID of the affected resource")
    description: Optional[str] = Field(None, description="Human-readable description")
    old_values: Optional[Dict[str, Any]] = Field(None, description="Previous state")
    new_values: Optional[Dict[str, Any]] = Field(None, description="New state")
    additional_data: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    success: bool = Field(True, description="Whether the action succeeded")
    error_message: Optional[str] = Field(None, description="Error message if failed")

class AuditLogCreate(AuditLogBase):
    user_id: Optional[int] = None
    username: Optional[str] = None
    user_role: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    request_method: Optional[str] = None
    request_path: Optional[str] = None
    response_status: Optional[int] = None
    duration_ms: Optional[int] = None
    session_id: Optional[str] = None

class AuditLogResponse(AuditLogBase):
    id: int
    user_id: Optional[int]
    username: Optional[str]
    user_role: Optional[str]
    ip_address: Optional[str]
    user_agent: Optional[str]
    request_method: Optional[str]
    request_path: Optional[str]
    response_status: Optional[int]
    duration_ms: Optional[int]
    session_id: Optional[str]
    timestamp: datetime
    
    class Config:
        from_attributes = True

class AuditLogFilter(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    success: Optional[bool] = None
    ip_address: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    search: Optional[str] = Field(None, description="Search in description, username, or action")

class AuditLogsPaginatedResponse(BaseModel):
    items: List[AuditLogResponse]
    total: int
    page: int
    size: int
    pages: int
    filters: Optional[AuditLogFilter] = None