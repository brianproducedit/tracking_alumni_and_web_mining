"""
Alumni API Routes
Provides RESTful endpoints for alumni management
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Path, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, require_roles
from app.models.models import User, UserRole
from app.models.schemas import (
    AlumniCreate, AlumniUpdate, AlumniResponse,
    AlumniContactsCreate, AlumniContactsUpdate, AlumniContactsResponse,
    AlumniEmploymentCreate, AlumniEmploymentUpdate, AlumniEmploymentResponse,
    AlumniEducationCreate, AlumniEducationUpdate, AlumniEducationResponse,
    AlumniSearchResponse, AlumniStatisticsResponse
)
from app.services.alumni_service import AlumniService

router = APIRouter(prefix="/alumni", tags=["Alumni Management"])

@router.patch("/{alumni_id}", response_model=AlumniResponse)
async def patch_alumni(
    alumni_id: str = Path(..., description="Alumni ID"),
    alumni_data: AlumniUpdate = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Partially update alumni record (PATCH)
    Alumni can update their own profile, Admin/Staff can update any profile
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own alumni profile"
        )
    try:
        updated_alumni = service.update_alumni(alumni_id, alumni_data, str(current_user.id))
        return updated_alumni
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to patch alumni record: {str(e)}"
        )


# Core Alumni CRUD Operations
@router.post("/", response_model=AlumniResponse, status_code=status.HTTP_201_CREATED)
async def create_alumni(
    alumni_data: AlumniCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.STAFF]))
):
    """
    Create a new alumni record
    
    Requires Admin or Staff role
    """
    service = AlumniService(db)
    
    # Check if alumni with student_id already exists
    existing_alumni = service.get_alumni_by_student_id(alumni_data.student_id)
    if existing_alumni:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Alumni with student ID {alumni_data.student_id} already exists"
        )
    
    # Check if user_id is provided and exists
    if alumni_data.user_id:
        existing_user_alumni = service.get_alumni_by_user_id(alumni_data.user_id)
        if existing_user_alumni:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Alumni record for user ID {alumni_data.user_id} already exists"
            )
    
    try:
        alumni = service.create_alumni(alumni_data, str(current_user.id))
        return alumni
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create alumni record: {str(e)}"
        )


@router.get("/", response_model=List[AlumniResponse])
async def get_all_alumni(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all alumni records with pagination
    
    Accessible to all authenticated users
    """
    service = AlumniService(db)
    alumni_list = service.get_all_alumni(skip=skip, limit=limit)
    return alumni_list

# Optional no-trailing-slash alias to avoid 307 redirects from frontend calls to /alumni
@router.get("", response_model=List[AlumniResponse], include_in_schema=False)
async def get_all_alumni_alias(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = AlumniService(db)
    return service.get_all_alumni(skip=skip, limit=limit)


@router.get("/{alumni_id}", response_model=AlumniResponse)
async def get_alumni_by_id(
    alumni_id: str = Path(..., description="Alumni ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get alumni by ID
    
    Accessible to all authenticated users
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Alumni users can only view their own profile unless they're Admin/Staff
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own alumni profile"
        )
    
    return alumni


@router.put("/{alumni_id}", response_model=AlumniResponse)
async def update_alumni(
    alumni_id: str = Path(..., description="Alumni ID"),
    alumni_data: AlumniUpdate = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update alumni record
    
    Alumni can update their own profile, Admin/Staff can update any profile
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own alumni profile"
        )
    
    try:
        updated_alumni = service.update_alumni(alumni_id, alumni_data, str(current_user.id))
        return updated_alumni
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update alumni record: {str(e)}"
        )


@router.delete("/{alumni_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alumni(
    alumni_id: str = Path(..., description="Alumni ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.STAFF]))
):
    """
    Delete alumni record (soft delete)
    
    Requires Admin or Staff role
    """
    service = AlumniService(db)
    
    if not service.get_alumni_by_id(alumni_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    success = service.delete_alumni(alumni_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete alumni record"
        )


# Search and Filter Operations
@router.get("/search/alumni", response_model=AlumniSearchResponse)
async def search_alumni(
    q: Optional[str] = Query(None, description="Search query (name, student ID, program, etc.)"),
    graduation_year: Optional[int] = Query(None, description="Filter by graduation year"),
    degree_program: Optional[str] = Query(None, description="Filter by degree program"),
    faculty: Optional[str] = Query(None, description="Filter by faculty"),
    department: Optional[str] = Query(None, description="Filter by department"),
    current_status: Optional[str] = Query(None, description="Filter by current status"),
    verification_status: Optional[str] = Query(None, description="Filter by verification status"),
    tags: Optional[str] = Query(None, description="Filter by tags (comma-separated)"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Search alumni with various filters
    
    Accessible to all authenticated users
    """
    service = AlumniService(db)
    
    # Parse tags if provided
    tag_list = None
    if tags:
        tag_list = [tag.strip() for tag in tags.split(",")]
    
    try:
        result = service.search_alumni(
            query=q,
            graduation_year=graduation_year,
            degree_program=degree_program,
            faculty=faculty,
            department=department,
            current_status=current_status,
            verification_status=verification_status,
            tags=tag_list,
            skip=skip,
            limit=limit
        )
        
        return AlumniSearchResponse(
            alumni=result["alumni"],
            total_count=result["total_count"],
            page=result["page"],
            total_pages=result["total_pages"],
            has_next=result["has_next"],
            has_prev=result["has_prev"]
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}"
        )


@router.get("/statistics/overview", response_model=AlumniStatisticsResponse)
async def get_alumni_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.STAFF]))
):
    """
    Get alumni statistics and analytics
    
    Requires Admin or Staff role
    """
    service = AlumniService(db)
    
    try:
        stats = service.get_alumni_statistics()
        return AlumniStatisticsResponse(**stats)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate statistics: {str(e)}"
        )


# Contact Management
@router.post("/{alumni_id}/contacts", response_model=AlumniContactsResponse, status_code=status.HTTP_201_CREATED)
async def add_alumni_contact(
    alumni_id: str = Path(..., description="Alumni ID"),
    contact_data: AlumniContactsCreate = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Add contact information for alumni
    
    Alumni can add to their own profile, Admin/Staff can add to any profile
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only add contacts to your own alumni profile"
        )
    
    # Set alumni_id in contact data
    contact_data.alumni_id = alumni_id
    
    try:
        contact = service.add_alumni_contact(contact_data, str(current_user.id))
        return contact
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add contact: {str(e)}"
        )


@router.get("/{alumni_id}/contacts", response_model=List[AlumniContactsResponse])
async def get_alumni_contacts(
    alumni_id: str = Path(..., description="Alumni ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all contacts for an alumni
    
    Alumni can view their own contacts, Admin/Staff can view any contacts
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own contact information"
        )
    
    contacts = service.get_alumni_contacts(alumni_id)
    return contacts


# Employment Management
@router.post("/{alumni_id}/employment", response_model=AlumniEmploymentResponse, status_code=status.HTTP_201_CREATED)
async def add_alumni_employment(
    alumni_id: str = Path(..., description="Alumni ID"),
    employment_data: AlumniEmploymentCreate = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Add employment record for alumni
    
    Alumni can add to their own profile, Admin/Staff can add to any profile
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only add employment to your own alumni profile"
        )
    
    # Set alumni_id in employment data
    employment_data.alumni_id = alumni_id
    
    try:
        employment = service.add_alumni_employment(employment_data, str(current_user.id))
        return employment
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add employment record: {str(e)}"
        )


@router.get("/{alumni_id}/employment", response_model=List[AlumniEmploymentResponse])
async def get_alumni_employment_history(
    alumni_id: str = Path(..., description="Alumni ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get employment history for an alumni
    
    Alumni can view their own history, Admin/Staff can view any history
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own employment history"
        )
    
    employment_history = service.get_alumni_employment_history(alumni_id)
    return employment_history


# Education Management
@router.post("/{alumni_id}/education", response_model=AlumniEducationResponse, status_code=status.HTTP_201_CREATED)
async def add_alumni_education(
    alumni_id: str = Path(..., description="Alumni ID"),
    education_data: AlumniEducationCreate = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Add education record for alumni
    
    Alumni can add to their own profile, Admin/Staff can add to any profile
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only add education to your own alumni profile"
        )
    
    # Set alumni_id in education data
    education_data.alumni_id = alumni_id
    
    try:
        education = service.add_alumni_education(education_data, str(current_user.id))
        return education
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add education record: {str(e)}"
        )


@router.get("/{alumni_id}/education", response_model=List[AlumniEducationResponse])
async def get_alumni_education_history(
    alumni_id: str = Path(..., description="Alumni ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get education history for an alumni
    
    Alumni can view their own history, Admin/Staff can view any history
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own education history"
        )
    
    education_history = service.get_alumni_education_history(alumni_id)
    return education_history


# Alumni Verification
@router.put("/{alumni_id}/verify", response_model=AlumniResponse)
async def verify_alumni(
    alumni_id: str = Path(..., description="Alumni ID"),
    verification_status: str = Query("Verified", description="Verification status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN, UserRole.STAFF]))
):
    """
    Verify alumni account
    
    Requires Admin or Staff role
    """
    service = AlumniService(db)
    
    if verification_status not in ["Verified", "Rejected", "Pending"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification status. Must be 'Verified', 'Rejected', or 'Pending'"
        )
    
    try:
        alumni = service.verify_alumni(alumni_id, str(current_user.id), verification_status)
        if not alumni:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Alumni with ID {alumni_id} not found"
            )
        return alumni
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to verify alumni: {str(e)}"
        )


# Profile Picture Management
@router.get("/profile/{alumni_id}")
async def get_alumni_profile(
    alumni_id: str = Path(..., description="Alumni ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get complete alumni profile including contacts, employment, and education
    
    Alumni can view their own profile, Admin/Staff can view any profile
    """
    service = AlumniService(db)
    alumni = service.get_alumni_by_id(alumni_id)
    
    if not alumni:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alumni with ID {alumni_id} not found"
        )
    
    # Check permissions
    if (current_user.role == UserRole.ALUMNUS and 
        alumni.user_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own complete profile"
        )
    
    # Get additional profile data
    contacts = service.get_alumni_contacts(alumni_id)
    employment_history = service.get_alumni_employment_history(alumni_id)
    education_history = service.get_alumni_education_history(alumni_id)
    
    return {
        "alumni": alumni,
        "contacts": contacts,
        "employment_history": employment_history,
        "education_history": education_history
    }