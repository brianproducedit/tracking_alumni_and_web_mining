"""
Vehicle Management API Routes
Provides endpoints for vehicle CRUD operations and fleet management
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Path, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, require_roles
from app.models.models import User, Vehicle
from app.models.schemas import APIResponse, VehicleCreate, VehicleUpdate, VehicleResponse
from app.services.vehicle_service import VehicleService

router = APIRouter(prefix="/vehicles", tags=["Vehicle Management"])

@router.post("/", response_model=APIResponse)
async def create_vehicle(
    vehicle_data: VehicleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Create a new vehicle in the fleet
    
    Requires Admin or Staff role
    """
    try:
        vehicle_service = VehicleService(db)
        vehicle = vehicle_service.create_vehicle(vehicle_data)
        
        return APIResponse(
            success=True,
            message="Vehicle created successfully",
            data={
                "vehicle_id": vehicle.id,
                "license_plate": vehicle.license_plate,
                "make": vehicle.make,
                "model": vehicle.model
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create vehicle"
        )

@router.get("/", response_model=List[VehicleResponse])
async def get_vehicles(
    skip: int = Query(0, description="Number of vehicles to skip"),
    limit: int = Query(100, description="Maximum number of vehicles to return"),
    assigned_only: bool = Query(False, description="Show only assigned vehicles"),
    status_filter: Optional[str] = Query(None, description="Filter by vehicle status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff", "Driver"]))
):
    """
    Get list of vehicles with optional filtering
    
    Accessible by Admin, Staff, and Driver roles
    """
    try:
        vehicle_service = VehicleService(db)
        vehicles = vehicle_service.get_all_vehicles(skip=skip, limit=limit)
        
        # Apply filters
        if assigned_only:
            vehicles = [v for v in vehicles if v.assigned_alumni_id]
        
        if status_filter:
            vehicles = [v for v in vehicles if v.status == status_filter]
        
        return vehicles
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve vehicles"
        )

@router.get("/{vehicle_id}", response_model=VehicleResponse)
async def get_vehicle(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff", "Driver"]))
):
    """
    Get vehicle details by ID
    """
    try:
        vehicle_service = VehicleService(db)
        vehicle = vehicle_service.get_vehicle_by_id(vehicle_id)
        
        if not vehicle:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Vehicle not found"
            )
        
        return vehicle
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve vehicle"
        )

@router.put("/{vehicle_id}", response_model=APIResponse)
async def update_vehicle(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    vehicle_update: VehicleUpdate = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Update vehicle information
    
    Requires Admin or Staff role
    """
    try:
        vehicle_service = VehicleService(db)
        vehicle = vehicle_service.update_vehicle(vehicle_id, vehicle_update)
        
        return APIResponse(
            success=True,
            message="Vehicle updated successfully",
            data={
                "vehicle_id": vehicle.id,
                "license_plate": vehicle.license_plate,
                "updated_at": vehicle.updated_at.isoformat()
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update vehicle"
        )

@router.delete("/{vehicle_id}", response_model=APIResponse)
async def delete_vehicle(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin"]))
):
    """
    Delete a vehicle from the fleet
    
    Requires Admin role
    """
    try:
        vehicle_service = VehicleService(db)
        success = vehicle_service.delete_vehicle(vehicle_id)
        
        if success:
            return APIResponse(
                success=True,
                message="Vehicle deleted successfully",
                data={"vehicle_id": vehicle_id}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to delete vehicle"
            )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete vehicle"
        )

@router.post("/{vehicle_id}/assign/{alumni_id}", response_model=APIResponse)
async def assign_vehicle_to_alumni(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    alumni_id: str = Path(..., description="Alumni ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Assign a vehicle to an alumni
    
    Requires Admin or Staff role
    """
    try:
        vehicle_service = VehicleService(db)
        vehicle = vehicle_service.assign_vehicle_to_alumni(vehicle_id, alumni_id)
        
        return APIResponse(
            success=True,
            message="Vehicle assigned successfully",
            data={
                "vehicle_id": vehicle.id,
                "license_plate": vehicle.license_plate,
                "assigned_alumni_id": vehicle.assigned_alumni_id
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to assign vehicle"
        )

@router.post("/{vehicle_id}/unassign", response_model=APIResponse)
async def unassign_vehicle(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Unassign a vehicle from its current alumni
    
    Requires Admin or Staff role
    """
    try:
        vehicle_service = VehicleService(db)
        vehicle = vehicle_service.unassign_vehicle(vehicle_id)
        
        return APIResponse(
            success=True,
            message="Vehicle unassigned successfully",
            data={
                "vehicle_id": vehicle.id,
                "license_plate": vehicle.license_plate
            }
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to unassign vehicle"
        )

@router.get("/search/query")
async def search_vehicles(
    q: str = Query(..., description="Search query"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff", "Driver"]))
):
    """
    Search vehicles by license plate, make, model, or VIN
    """
    try:
        vehicle_service = VehicleService(db)
        vehicles = vehicle_service.search_vehicles(q)
        
        return APIResponse(
            success=True,
            message=f"Found {len(vehicles)} vehicles",
            data={
                "query": q,
                "results": vehicles,
                "count": len(vehicles)
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Search failed"
        )

@router.get("/alumni/{alumni_id}/vehicles")
async def get_alumni_vehicles(
    alumni_id: str = Path(..., description="Alumni ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff", "Driver"]))
):
    """
    Get all vehicles assigned to a specific alumni
    """
    try:
        vehicle_service = VehicleService(db)
        vehicles = vehicle_service.get_vehicles_by_alumni(alumni_id)
        
        return APIResponse(
            success=True,
            message=f"Found {len(vehicles)} vehicles for alumni",
            data={
                "alumni_id": alumni_id,
                "vehicles": vehicles,
                "count": len(vehicles)
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve alumni vehicles"
        )

@router.get("/statistics/summary", response_model=Dict[str, Any])
async def get_vehicle_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Get comprehensive vehicle fleet statistics
    
    Requires Admin or Staff role
    """
    try:
        vehicle_service = VehicleService(db)
        stats = vehicle_service.get_vehicle_summary_stats()
        
        return APIResponse(
            success=True,
            message="Vehicle statistics retrieved",
            data=stats
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve vehicle statistics"
        )