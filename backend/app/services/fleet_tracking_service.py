"""
Fleet Tracking Service (Fixed)
Handles GPS data ingestion, real-time location updates, and fleet management
"""
import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from geopy.distance import geodesic
from geopy.geocoders import Nominatim
import redis
from app.models.models import Vehicle, VehicleTracking, Alumni, Event
from app.core.config import settings
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FleetTrackingService:
    def __init__(self, db: Session):
        self.db = db
        self.geocoder = Nominatim(user_agent="alumni_tracking_system")
        
        # Initialize Redis for real-time caching (optional)
        try:
            self.redis_client = redis.Redis(host='localhost', port=6379, db=0)
            self.redis_client.ping()
            self.use_redis = True
            logger.info("Redis connection established for real-time caching")
        except Exception as e:
            logger.warning(f"Redis not available: {e}. Using database only.")
            self.redis_client = None
            self.use_redis = False
    
    async def ingest_gps_data(
        self, 
        vehicle_id: str, 
        gps_data: Dict
    ) -> Dict:
        """
        Ingest GPS data from IoT devices and process for real-time tracking
        """
        try:
            # Validate vehicle exists
            vehicle = self.db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
            if not vehicle:
                raise ValueError(f"Vehicle {vehicle_id} not found")
            
            # Create tracking record
            tracking_record = VehicleTracking(
                vehicle_id=int(vehicle_id),
                device_id=gps_data.get('device_id', f"device_{vehicle_id}"),
                latitude=float(gps_data['latitude']),
                longitude=float(gps_data['longitude']),
                altitude=gps_data.get('altitude', 0.0),
                speed=float(gps_data.get('speed', 0.0)),
                heading=gps_data.get('heading', 0.0),
                accelerometer_x=gps_data.get('accelerometer_x'),
                accelerometer_y=gps_data.get('accelerometer_y'),
                accelerometer_z=gps_data.get('accelerometer_z'),
                engine_status=gps_data.get('engine_status', True),
                fuel_level=gps_data.get('fuel_level'),
                device_timestamp=datetime.fromisoformat(gps_data['timestamp'].replace('Z', '+00:00')),
                is_moving=float(gps_data.get('speed', 0.0)) > 0
            )
            
            # Calculate additional fields
            await self._calculate_driving_behavior(vehicle, tracking_record)
            
            # Save to database
            self.db.add(tracking_record)
            self.db.commit()
            self.db.refresh(tracking_record)
            
            # Cache for real-time access
            if self.use_redis:
                await self._cache_location_data(vehicle_id, tracking_record)
            
            # Process geofencing and alerts
            alerts = await self._check_geofences(vehicle, tracking_record)
            behavior_alerts = await self._analyze_driving_behavior(vehicle, tracking_record)
            
            result = {
                "status": "success",
                "tracking_id": tracking_record.id,
                "vehicle_id": vehicle_id,
                "timestamp": tracking_record.device_timestamp.isoformat(),
                "location": {
                    "latitude": tracking_record.latitude,
                    "longitude": tracking_record.longitude,
                    "speed": tracking_record.speed,
                    "heading": tracking_record.heading
                },
                "alerts": alerts + behavior_alerts
            }
            
            logger.info(f"GPS data ingested for vehicle {vehicle_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error ingesting GPS data for vehicle {vehicle_id}: {str(e)}")
            self.db.rollback()
            raise
    
    async def get_real_time_location(self, vehicle_id: str) -> Optional[Dict]:
        """
        Get the most recent location for a vehicle
        """
        try:
            # Check Redis cache first
            if self.use_redis:
                cached_data = self.redis_client.get(f"vehicle_location:{vehicle_id}")
                if cached_data:
                    return json.loads(cached_data)
            
            # Fallback to database
            latest_tracking = self.db.query(VehicleTracking)\
                .filter(VehicleTracking.vehicle_id == vehicle_id)\
                .order_by(VehicleTracking.device_timestamp.desc())\
                .first()
            
            if not latest_tracking:
                return None
            
            vehicle = self.db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
            
            return {
                "vehicle_id": vehicle_id,
                "vehicle_number": vehicle.vehicle_number if vehicle else None,
                "latitude": latest_tracking.latitude,
                "longitude": latest_tracking.longitude,
                "altitude": latest_tracking.altitude,
                "speed": latest_tracking.speed,
                "heading": latest_tracking.heading,
                "timestamp": latest_tracking.device_timestamp.isoformat(),
                "is_moving": latest_tracking.is_moving,
                "engine_status": latest_tracking.engine_status,
                "fuel_level": latest_tracking.fuel_level
            }
            
        except Exception as e:
            logger.error(f"Error getting real-time location for vehicle {vehicle_id}: {str(e)}")
            return None
    
    async def get_vehicle_route(
        self, 
        vehicle_id: str, 
        start_time: datetime, 
        end_time: datetime,
        format_geojson: bool = False
    ) -> Dict:
        """
        Get vehicle route history for a specific time period
        """
        try:
            tracking_records = self.db.query(VehicleTracking)\
                .filter(
                    and_(
                        VehicleTracking.vehicle_id == vehicle_id,
                        VehicleTracking.device_timestamp >= start_time,
                        VehicleTracking.device_timestamp <= end_time
                    )
                )\
                .order_by(VehicleTracking.device_timestamp)\
                .all()
            
            if not tracking_records:
                return {"route": [], "total_distance": 0, "total_duration": 0}
            
            route_points = []
            total_distance = 0
            
            for i, record in enumerate(tracking_records):
                point = {
                    "timestamp": record.device_timestamp.isoformat(),
                    "latitude": record.latitude,
                    "longitude": record.longitude,
                    "speed": record.speed,
                    "heading": record.heading,
                    "altitude": record.altitude
                }
                route_points.append(point)
                
                # Calculate distance from previous point
                if i > 0:
                    prev_record = tracking_records[i-1]
                    distance = geodesic(
                        (prev_record.latitude, prev_record.longitude),
                        (record.latitude, record.longitude)
                    ).kilometers
                    total_distance += distance
            
            duration = (tracking_records[-1].device_timestamp - tracking_records[0].device_timestamp).total_seconds()
            
            result = {
                "vehicle_id": vehicle_id,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "route": route_points,
                "total_distance_km": round(total_distance, 2),
                "total_duration_seconds": int(duration),
                "total_points": len(route_points)
            }
            
            if format_geojson:
                result["geojson"] = self._convert_to_geojson(route_points)
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting vehicle route for {vehicle_id}: {str(e)}")
            raise
    
    async def get_fleet_overview(self) -> Dict:
        """
        Get overview of entire fleet status
        """
        try:
            # Get all active vehicles
            vehicles = self.db.query(Vehicle).filter(Vehicle.is_active == True).all()
            
            fleet_status = {
                "total_vehicles": len(vehicles),
                "active_vehicles": 0,
                "moving_vehicles": 0,
                "idle_vehicles": 0,
                "vehicles": []
            }
            
            for vehicle in vehicles:
                # Get latest tracking data
                latest_tracking = self.db.query(VehicleTracking)\
                    .filter(VehicleTracking.vehicle_id == vehicle.id)\
                    .order_by(VehicleTracking.device_timestamp.desc())\
                    .first()
                
                if latest_tracking:
                    # Check if vehicle is active (data within last 30 minutes)
                    is_active = (datetime.utcnow() - latest_tracking.device_timestamp).total_seconds() < 1800
                    
                    vehicle_status = {
                        "vehicle_id": vehicle.id,
                        "vehicle_number": vehicle.vehicle_number,
                        "make_model": f"{vehicle.make} {vehicle.model}",
                        "is_active": is_active,
                        "is_moving": latest_tracking.is_moving if is_active else False,
                        "location": {
                            "latitude": latest_tracking.latitude,
                            "longitude": latest_tracking.longitude,
                            "speed": latest_tracking.speed
                        },
                        "last_update": latest_tracking.device_timestamp.isoformat(),
                        "fuel_level": latest_tracking.fuel_level,
                        "engine_status": latest_tracking.engine_status
                    }
                    
                    if is_active:
                        fleet_status["active_vehicles"] += 1
                        if latest_tracking.is_moving:
                            fleet_status["moving_vehicles"] += 1
                        else:
                            fleet_status["idle_vehicles"] += 1
                else:
                    vehicle_status = {
                        "vehicle_id": vehicle.id,
                        "vehicle_number": vehicle.vehicle_number,
                        "make_model": f"{vehicle.make} {vehicle.model}",
                        "is_active": False,
                        "is_moving": False,
                        "location": None,
                        "last_update": None,
                        "fuel_level": None,
                        "engine_status": None
                    }
                
                fleet_status["vehicles"].append(vehicle_status)
            
            return fleet_status
            
        except Exception as e:
            logger.error(f"Error getting fleet overview: {str(e)}")
            raise
    
    async def _cache_location_data(self, vehicle_id: str, tracking_record: VehicleTracking):
        """Cache latest location data in Redis for real-time access"""
        try:
            if not self.use_redis:
                return
                
            location_data = {
                "vehicle_id": vehicle_id,
                "latitude": tracking_record.latitude,
                "longitude": tracking_record.longitude,
                "speed": tracking_record.speed,
                "heading": tracking_record.heading,
                "timestamp": tracking_record.device_timestamp.isoformat(),
                "is_moving": tracking_record.is_moving
            }
            
            self.redis_client.setex(
                f"vehicle_location:{vehicle_id}",
                300,  # 5 minutes TTL
                json.dumps(location_data)
            )
            
        except Exception as e:
            logger.warning(f"Failed to cache location data: {e}")
    
    async def _calculate_driving_behavior(self, vehicle: Vehicle, tracking_record: VehicleTracking):
        """Calculate driving behavior indicators"""
        try:
            # Get previous tracking record for comparison
            prev_tracking = self.db.query(VehicleTracking)\
                .filter(VehicleTracking.vehicle_id == vehicle.id)\
                .filter(VehicleTracking.device_timestamp < tracking_record.device_timestamp)\
                .order_by(VehicleTracking.device_timestamp.desc())\
                .first()
            
            if prev_tracking:
                # Calculate speed change rate (acceleration/deceleration)
                time_diff = (tracking_record.device_timestamp - prev_tracking.device_timestamp).total_seconds()
                if time_diff > 0:
                    speed_change = tracking_record.speed - prev_tracking.speed
                    acceleration = speed_change / time_diff  # km/h per second
                    
                    # Detect harsh braking (rapid deceleration)
                    if acceleration < -10:  # More than 10 km/h/s deceleration
                        tracking_record.harsh_braking = True
                    
                    # Detect harsh acceleration
                    if acceleration > 8:  # More than 8 km/h/s acceleration
                        tracking_record.harsh_acceleration = True
            
            # Detect speeding (assuming speed limit of 60 km/h in urban areas)
            if tracking_record.speed > 60:
                tracking_record.speeding = True
            
        except Exception as e:
            logger.warning(f"Error calculating driving behavior: {e}")
    
    async def _check_geofences(self, vehicle: Vehicle, tracking_record: VehicleTracking) -> List[Dict]:
        """Check if vehicle is within defined geofences"""
        alerts = []
        
        try:
            # This is a placeholder for geofence checking
            # In a real implementation, you would:
            # 1. Query predefined geofences from database
            # 2. Check if current location is within any geofence
            # 3. Generate alerts for entry/exit events
            
            # Example: Check if vehicle is outside university campus (mock implementation)
            university_center = (6.6736, 3.4372)  # Example coordinates
            distance_from_center = geodesic(
                (tracking_record.latitude, tracking_record.longitude),
                university_center
            ).kilometers
            
            if distance_from_center > 10:  # More than 10km from campus
                alerts.append({
                    "type": "geofence_exit",
                    "message": f"Vehicle {vehicle.vehicle_number} is outside campus area",
                    "distance_km": round(distance_from_center, 2),
                    "timestamp": tracking_record.device_timestamp.isoformat()
                })
            
        except Exception as e:
            logger.warning(f"Error checking geofences: {e}")
        
        return alerts
    
    async def _analyze_driving_behavior(self, vehicle: Vehicle, tracking_record: VehicleTracking) -> List[Dict]:
        """Analyze driving behavior and generate alerts"""
        alerts = []
        
        try:
            if tracking_record.harsh_braking:
                alerts.append({
                    "type": "harsh_braking",
                    "message": f"Harsh braking detected for vehicle {vehicle.vehicle_number}",
                    "timestamp": tracking_record.device_timestamp.isoformat(),
                    "severity": "medium"
                })
            
            if tracking_record.harsh_acceleration:
                alerts.append({
                    "type": "harsh_acceleration", 
                    "message": f"Harsh acceleration detected for vehicle {vehicle.vehicle_number}",
                    "timestamp": tracking_record.device_timestamp.isoformat(),
                    "severity": "medium"
                })
            
            if tracking_record.speeding:
                alerts.append({
                    "type": "speeding",
                    "message": f"Speeding detected for vehicle {vehicle.vehicle_number} - {tracking_record.speed} km/h",
                    "timestamp": tracking_record.device_timestamp.isoformat(),
                    "severity": "high"
                })
            
        except Exception as e:
            logger.warning(f"Error analyzing driving behavior: {e}")
        
        return alerts
    
    def _convert_to_geojson(self, route_points: List[Dict]) -> Dict:
        """Convert route points to GeoJSON format"""
        coordinates = []
        for point in route_points:
            coordinates.append([point["longitude"], point["latitude"]])
        
        return {
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": coordinates
            },
            "properties": {
                "total_points": len(route_points),
                "start_time": route_points[0]["timestamp"] if route_points else None,
                "end_time": route_points[-1]["timestamp"] if route_points else None
            }
        }
    
    async def get_vehicle_statistics(self, vehicle_id: str, days: int = 7) -> Dict:
        """Get vehicle statistics for the specified number of days"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            tracking_records = self.db.query(VehicleTracking)\
                .filter(
                    and_(
                        VehicleTracking.vehicle_id == vehicle_id,
                        VehicleTracking.device_timestamp >= start_date
                    )
                )\
                .order_by(VehicleTracking.device_timestamp)\
                .all()
            
            if not tracking_records:
                return {"message": "No tracking data available", "vehicle_id": vehicle_id}
            
            # Calculate statistics
            total_distance = 0
            max_speed = 0
            avg_speed = 0
            total_drive_time = 0
            harsh_braking_count = 0
            harsh_acceleration_count = 0
            speeding_incidents = 0
            
            for i, record in enumerate(tracking_records):
                max_speed = max(max_speed, record.speed)
                
                if record.harsh_braking:
                    harsh_braking_count += 1
                if record.harsh_acceleration:
                    harsh_acceleration_count += 1
                if record.speeding:
                    speeding_incidents += 1
                
                # Calculate distance from previous point
                if i > 0:
                    prev_record = tracking_records[i-1]
                    distance = geodesic(
                        (prev_record.latitude, prev_record.longitude),
                        (record.latitude, record.longitude)
                    ).kilometers
                    total_distance += distance
                    
                    # Add to drive time if vehicle was moving
                    if record.is_moving:
                        time_diff = (record.device_timestamp - prev_record.device_timestamp).total_seconds()
                        total_drive_time += time_diff
            
            # Calculate average speed for moving periods
            moving_records = [r for r in tracking_records if r.is_moving]
            if moving_records:
                avg_speed = sum(r.speed for r in moving_records) / len(moving_records)
            
            return {
                "vehicle_id": vehicle_id,
                "period_days": days,
                "total_distance_km": round(total_distance, 2),
                "max_speed_kmh": round(max_speed, 2),
                "avg_speed_kmh": round(avg_speed, 2),
                "total_drive_time_hours": round(total_drive_time / 3600, 2),
                "harsh_braking_incidents": harsh_braking_count,
                "harsh_acceleration_incidents": harsh_acceleration_count,
                "speeding_incidents": speeding_incidents,
                "total_tracking_points": len(tracking_records),
                "data_period": {
                    "start": start_date.isoformat(),
                    "end": datetime.utcnow().isoformat()
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting vehicle statistics for {vehicle_id}: {str(e)}")
            raise