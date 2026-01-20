"""
Fleet Tracking API Routes
Provides endpoints for GPS data ingestion, real-time tracking, and fleet management
"""
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, Path, BackgroundTasks, status, WebSocket
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, require_roles
from app.models.models import User, Vehicle, VehicleTracking, Alumni
from app.models.schemas import APIResponse
from app.services.fleet_tracking_service import FleetTrackingService
from app.services.vehicle_service import VehicleService
import json
import asyncio
from pydantic import BaseModel
from geojson import Feature, Point, FeatureCollection

router = APIRouter(prefix="/fleet", tags=["Fleet Tracking"])

# WebSocket connections for real-time tracking
active_connections: List[WebSocket] = []

class GPSDataInput(BaseModel):
    """GPS data input model"""
    latitude: float
    longitude: float
    altitude: Optional[float] = None
    speed: Optional[float] = None
    heading: Optional[float] = None
    accuracy: Optional[float] = None
    timestamp: Optional[str] = None
    battery_level: Optional[int] = None
    signal_strength: Optional[int] = None

class GeofenceInput(BaseModel):
    """Geofence creation input model"""
    name: str
    center_lat: float
    center_lng: float
    radius: float  # in meters
    type: str  # 'enter', 'exit', 'both'
    description: Optional[str] = None

@router.post("/vehicles/{vehicle_id}/location", response_model=APIResponse)
async def ingest_gps_data(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    gps_data: GPSDataInput = ...,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff", "Driver"]))
):
    """
    Ingest GPS data from IoT devices or mobile apps
    
    Accessible by Admin, Staff, and Driver roles
    """
    try:
        tracking_service = FleetTrackingService(db)
        
        # Convert Pydantic model to dict
        gps_dict = gps_data.dict()
        
        # Process GPS data
        result = await tracking_service.ingest_gps_data(vehicle_id, gps_dict)
        
        # Broadcast real-time update to connected clients
        await broadcast_location_update(vehicle_id, gps_dict)
        
        return APIResponse(
            success=True,
            message="GPS data ingested successfully",
            data=result
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process GPS data"
        )

@router.get("/vehicles/{vehicle_id}/location/current")
async def get_current_location(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff", "Driver"]))
):
    """
    Get current real-time location of a vehicle
    """
    try:
        tracking_service = FleetTrackingService(db)
        location = await tracking_service.get_real_time_location(vehicle_id)
        
        if not location:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No location data found for vehicle"
            )
        
        return APIResponse(
            success=True,
            message="Current location retrieved",
            data=location
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve location"
        )

@router.get("/vehicles/{vehicle_id}/route")
async def get_vehicle_route(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    start_time: Optional[datetime] = Query(None, description="Start time (ISO format)"),
    end_time: Optional[datetime] = Query(None, description="End time (ISO format)"),
    hours: Optional[int] = Query(24, description="Hours back from now if start/end not provided"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Get vehicle route history for specified time period
    
    Requires Admin or Staff role
    """
    try:
        tracking_service = FleetTrackingService(db)
        
        # Set default time range if not provided
        if not start_time or not end_time:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours)
        
        route = await tracking_service.get_vehicle_route(vehicle_id, start_time, end_time)
        
        return APIResponse(
            success=True,
            message="Vehicle route retrieved",
            data=route
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve vehicle route"
        )

@router.get("/vehicles/{vehicle_id}/route/geojson")
async def get_vehicle_route_geojson(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    start_time: Optional[datetime] = Query(None, description="Start time (ISO format)"),
    end_time: Optional[datetime] = Query(None, description="End time (ISO format)"),
    hours: Optional[int] = Query(24, description="Hours back from now"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Get vehicle route as GeoJSON for mapping applications
    """
    try:
        tracking_service = FleetTrackingService(db)
        
        if not start_time or not end_time:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=hours)
        
        route_data = await tracking_service.get_vehicle_route(vehicle_id, start_time, end_time)
        
        # Convert to GeoJSON
        features = []
        for point in route_data.get("route", []):
            feature = Feature(
                geometry=Point((point["longitude"], point["latitude"])),
                properties={
                    "timestamp": point["timestamp"],
                    "speed": point.get("speed"),
                    "address": point.get("address")
                }
            )
            features.append(feature)
        
        geojson = FeatureCollection(features)
        
        return geojson
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate GeoJSON route"
        )

@router.get("/overview", response_model=Dict[str, Any])
async def get_fleet_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Get comprehensive fleet overview with real-time status
    
    Requires Admin or Staff role
    """
    try:
        tracking_service = FleetTrackingService(db)
        overview = await tracking_service.get_fleet_overview()
        
        return APIResponse(
            success=True,
            message="Fleet overview retrieved",
            data=overview
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve fleet overview"
        )

@router.get("/vehicles/{vehicle_id}/statistics")
async def get_vehicle_statistics(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    days: int = Query(7, description="Number of days for statistics"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Get comprehensive vehicle statistics
    """
    try:
        tracking_service = FleetTrackingService(db)
        stats = await tracking_service.get_vehicle_statistics(vehicle_id, days)
        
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

@router.post("/geofences", response_model=APIResponse)
async def create_geofence(
    geofence_data: GeofenceInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin"]))
):
    """
    Create a new geofence for monitoring vehicle locations
    
    Requires Admin role
    """
    try:
        tracking_service = FleetTrackingService(db)
        
        result = await tracking_service.create_geofence(geofence_data.dict())
        
        return APIResponse(
            success=True,
            message="Geofence created successfully",
            data=result
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create geofence"
        )

@router.websocket("/realtime/{vehicle_id}")
async def realtime_tracking(websocket: WebSocket, vehicle_id: str):
    """
    WebSocket endpoint for real-time vehicle tracking
    """
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        while True:
            # Keep connection alive and send periodic updates
            await asyncio.sleep(5)
            
            # You could fetch and send real-time data here
            await websocket.send_text(json.dumps({
                "type": "ping",
                "timestamp": datetime.utcnow().isoformat(),
                "vehicle_id": vehicle_id
            }))
            
    except Exception as e:
        if websocket in active_connections:
            active_connections.remove(websocket)

@router.get("/vehicles/{vehicle_id}/alerts")
async def get_vehicle_alerts(
    vehicle_id: str = Path(..., description="Vehicle ID"),
    hours: int = Query(24, description="Hours back for alerts"),
    alert_type: Optional[str] = Query(None, description="Filter by alert type"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Get vehicle alerts (speed violations, geofence events, etc.)
    """
    try:
        # This would typically query a dedicated alerts table
        # For now, return a placeholder structure
        
        return APIResponse(
            success=True,
            message="Vehicle alerts retrieved",
            data={
                "vehicle_id": vehicle_id,
                "alerts": [],  # Would contain actual alerts from database
                "total_alerts": 0,
                "time_range_hours": hours
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve vehicle alerts"
        )

@router.post("/vehicles/{vehicle_id}/maintenance")
async def schedule_maintenance(
    vehicle_id: str,
    maintenance_data: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Admin", "Staff"]))
):
    """
    Schedule maintenance for a vehicle based on usage statistics
    """
    try:
        # This would integrate with a maintenance scheduling system
        
        return APIResponse(
            success=True,
            message="Maintenance scheduled successfully",
            data={
                "vehicle_id": vehicle_id,
                "maintenance_id": "generated_id",
                "scheduled_date": maintenance_data.get("date"),
                "type": maintenance_data.get("type")
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to schedule maintenance"
        )

async def broadcast_location_update(vehicle_id: str, location_data: Dict):
    """
    Broadcast location updates to all connected WebSocket clients
    """
    if not active_connections:
        return
    
    message = {
        "type": "location_update",
        "vehicle_id": vehicle_id,
        "location": location_data,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # Send to all connected clients
    disconnected = []
    for connection in active_connections:
        try:
            await connection.send_text(json.dumps(message))
        except:
            disconnected.append(connection)
    
    # Remove disconnected clients
    for conn in disconnected:
        active_connections.remove(conn)