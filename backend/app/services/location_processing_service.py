"""
Enhanced Location Processing Service
Optimizes backend processing to reduce frontend load and improve GPS accuracy
"""
import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc
from geopy.distance import geodesic
import redis
from app.models.models import Vehicle, VehicleTracking, Alumni
from app.core.config import settings

logger = logging.getLogger(__name__)

class LocationProcessingService:
    """
    Backend-centric location processing to reduce frontend responsibility
    """
    
    def __init__(self, db: Session):
        self.db = db
        
        # Redis for real-time caching
        try:
            self.redis_client = redis.Redis(host='localhost', port=6379, db=0)
            self.redis_client.ping()
            self.use_redis = True
            logger.info("LocationProcessingService: Redis connected")
        except Exception as e:
            logger.warning(f"LocationProcessingService: Redis unavailable: {e}")
            self.redis_client = None
            self.use_redis = False
    
    async def process_live_locations(self) -> Dict[str, Any]:
        """
        Backend continuously processes all vehicle locations
        Returns ready-to-render map data for frontend
        """
        try:
            # Get all active vehicles with latest locations
            vehicles_data = await self._get_all_vehicle_locations()
            
            if not vehicles_data:
                return self._empty_map_data()
            
            # Calculate optimal map bounds
            map_bounds = self._calculate_optimal_map_bounds(vehicles_data)
            
            # Process geofences for all vehicles
            geofences = await self._process_geofences(vehicles_data)
            
            # Prepare render-ready vehicle data
            processed_vehicles = self._prepare_vehicle_render_data(vehicles_data)
            
            # Calculate map center and zoom
            map_center, map_zoom = self._calculate_optimal_view(vehicles_data, map_bounds)
            
            processed_data = {
                "timestamp": datetime.now().isoformat(),
                "total_vehicles": len(vehicles_data),
                "active_vehicles": len([v for v in vehicles_data if v.get('is_moving', False)]),
                "map_center": map_center,
                "map_zoom": map_zoom,
                "map_bounds": map_bounds,
                "vehicles": processed_vehicles,
                "geofences": geofences,
                "alerts": await self._get_active_alerts(),
                "last_update": datetime.now().isoformat()
            }
            
            # Cache processed data for instant frontend access
            if self.use_redis:
                await self._cache_processed_map_data(processed_data)
            
            return processed_data
            
        except Exception as e:
            logger.error(f"Error processing live locations: {str(e)}")
            return self._empty_map_data()
    
    async def get_map_ready_data(self) -> Dict[str, Any]:
        """
        Returns fully processed, render-ready map data
        Frontend receives optimized data requiring no processing
        """
        try:
            # Check Redis cache first for instant response
            if self.use_redis:
                cached_data = self.redis_client.get("processed_map_data")
                if cached_data:
                    return json.loads(cached_data)
            
            # If no cache, process live data
            return await self.process_live_locations()
            
        except Exception as e:
            logger.error(f"Error getting map ready data: {str(e)}")
            return self._empty_map_data()
    
    async def validate_location_accuracy(self, location_data: Dict) -> Dict[str, Any]:
        """
        Backend validates GPS accuracy and filters bad data
        """
        try:
            accuracy_score = 100  # Start with perfect score
            issues = []
            
            # Check GPS accuracy metadata
            gps_accuracy = location_data.get('accuracy', None)
            if gps_accuracy and gps_accuracy > 10:  # 10 meters threshold
                accuracy_score -= 20
                issues.append(f"GPS accuracy {gps_accuracy}m exceeds threshold")
            
            # Validate speed consistency
            speed = location_data.get('speed', 0)
            if speed > 200:  # 200 km/h unrealistic for most vehicles
                accuracy_score -= 30
                issues.append(f"Unrealistic speed: {speed} km/h")
            
            # Check for GPS drift (compare with recent locations)
            if 'vehicle_id' in location_data:
                drift_score = await self._check_gps_drift(location_data)
                accuracy_score -= drift_score
                if drift_score > 0:
                    issues.append("GPS drift detected")
            
            # Validate coordinates
            lat, lng = location_data.get('latitude', 0), location_data.get('longitude', 0)
            if abs(lat) > 90 or abs(lng) > 180:
                accuracy_score = 0
                issues.append("Invalid coordinates")
            
            return {
                "is_valid": accuracy_score >= 60,  # 60% threshold
                "accuracy_score": max(0, accuracy_score),
                "issues": issues,
                "corrected_data": await self._auto_correct_location(location_data) if accuracy_score < 80 else location_data
            }
            
        except Exception as e:
            logger.error(f"Error validating location accuracy: {str(e)}")
            return {
                "is_valid": False,
                "accuracy_score": 0,
                "issues": ["Validation error"],
                "corrected_data": location_data
            }
    
    async def merge_multiple_device_data(self, vehicle_id: str) -> Dict[str, Any]:
        """
        Intelligently merge GPS data from multiple devices (GPS tracker + mobile app)
        """
        try:
            # Get recent data from all devices for this vehicle
            recent_data = await self._get_recent_multi_device_data(vehicle_id)
            
            if len(recent_data) <= 1:
                return recent_data[0] if recent_data else {}
            
            # Separate GPS tracker and mobile app data
            gps_tracker_data = [d for d in recent_data if d.get('device_type') == 'gps_tracker']
            mobile_app_data = [d for d in recent_data if d.get('device_type') == 'mobile_app']
            
            # Fusion algorithm
            if gps_tracker_data and mobile_app_data:
                # Use GPS tracker for primary location (higher accuracy)
                primary_data = gps_tracker_data[0]
                secondary_data = mobile_app_data[0]
                
                # Validate consistency between devices
                distance = geodesic(
                    (primary_data['latitude'], primary_data['longitude']),
                    (secondary_data['latitude'], secondary_data['longitude'])
                ).meters
                
                if distance > 100:  # 100m inconsistency threshold
                    logger.warning(f"Vehicle {vehicle_id}: Device location inconsistency {distance}m")
                
                # Enhanced data with context from mobile app
                merged_data = {
                    **primary_data,
                    "data_source": "hybrid",
                    "primary_device": "gps_tracker",
                    "secondary_device": "mobile_app",
                    "device_consistency": distance < 100,
                    "user_context": secondary_data.get('user_context', {}),
                    "merged_timestamp": datetime.now().isoformat()
                }
                
                return merged_data
            
            elif gps_tracker_data:
                return {**gps_tracker_data[0], "data_source": "gps_tracker_only"}
            elif mobile_app_data:
                return {**mobile_app_data[0], "data_source": "mobile_app_only"}
            else:
                return {}
                
        except Exception as e:
            logger.error(f"Error merging multi-device data for vehicle {vehicle_id}: {str(e)}")
            return {}
    
    # Private helper methods
    
    async def _get_all_vehicle_locations(self) -> List[Dict]:
        """Get latest location for all vehicles"""
        try:
            # Query for latest location per vehicle
            subquery = self.db.query(
                VehicleTracking.vehicle_id,
                func.max(VehicleTracking.device_timestamp).label('max_timestamp')
            ).group_by(VehicleTracking.vehicle_id).subquery()
            
            latest_locations = self.db.query(VehicleTracking, Vehicle)\
                .join(Vehicle, VehicleTracking.vehicle_id == Vehicle.id)\
                .join(subquery, and_(
                    VehicleTracking.vehicle_id == subquery.c.vehicle_id,
                    VehicleTracking.device_timestamp == subquery.c.max_timestamp
                ))\
                .all()
            
            vehicles_data = []
            for tracking, vehicle in latest_locations:
                vehicles_data.append({
                    "vehicle_id": str(vehicle.id),
                    "vehicle_number": vehicle.vehicle_number,
                    "latitude": float(tracking.latitude),
                    "longitude": float(tracking.longitude),
                    "speed": float(tracking.speed),
                    "heading": float(tracking.heading) if tracking.heading else 0,
                    "is_moving": tracking.is_moving,
                    "engine_status": tracking.engine_status,
                    "fuel_level": tracking.fuel_level,
                    "last_update": tracking.device_timestamp.isoformat(),
                    "device_id": tracking.device_id,
                    "battery_level": getattr(tracking, 'battery_level', None)
                })
            
            return vehicles_data
            
        except Exception as e:
            logger.error(f"Error getting vehicle locations: {str(e)}")
            return []
    
    def _calculate_optimal_map_bounds(self, vehicles_data: List[Dict]) -> Dict[str, float]:
        """Calculate optimal map bounds to show all vehicles"""
        if not vehicles_data:
            return {"north": 0, "south": 0, "east": 0, "west": 0}
        
        lats = [v["latitude"] for v in vehicles_data]
        lngs = [v["longitude"] for v in vehicles_data]
        
        # Add padding (10% of range)
        lat_range = max(lats) - min(lats)
        lng_range = max(lngs) - min(lngs)
        lat_padding = lat_range * 0.1 if lat_range > 0 else 0.01
        lng_padding = lng_range * 0.1 if lng_range > 0 else 0.01
        
        return {
            "north": max(lats) + lat_padding,
            "south": min(lats) - lat_padding,
            "east": max(lngs) + lng_padding,
            "west": min(lngs) - lng_padding
        }
    
    def _calculate_optimal_view(self, vehicles_data: List[Dict], bounds: Dict) -> Tuple[List[float], int]:
        """Calculate optimal map center and zoom level"""
        if not vehicles_data:
            return [14.5995, 120.9842], 10  # Default Philippines center
        
        # Calculate center
        center_lat = (bounds["north"] + bounds["south"]) / 2
        center_lng = (bounds["east"] + bounds["west"]) / 2
        
        # Calculate zoom based on bounds
        lat_range = bounds["north"] - bounds["south"]
        lng_range = bounds["east"] - bounds["west"]
        max_range = max(lat_range, lng_range)
        
        # Zoom calculation (approximate)
        if max_range > 10:
            zoom = 6
        elif max_range > 5:
            zoom = 8
        elif max_range > 1:
            zoom = 10
        elif max_range > 0.1:
            zoom = 12
        else:
            zoom = 14
        
        return [center_lat, center_lng], zoom
    
    def _prepare_vehicle_render_data(self, vehicles_data: List[Dict]) -> List[Dict]:
        """Prepare render-optimized vehicle data for frontend"""
        render_data = []
        
        for vehicle in vehicles_data:
            # Status determination
            if not vehicle["engine_status"]:
                status = "offline"
                status_color = "#666666"
            elif vehicle["is_moving"]:
                status = "active"
                status_color = "#4CAF50"
            else:
                status = "idle"
                status_color = "#FF9800"
            
            # Speed status
            speed_status = "high" if vehicle["speed"] > 60 else "normal" if vehicle["speed"] > 0 else "stopped"
            
            render_data.append({
                "id": vehicle["vehicle_id"],
                "number": vehicle["vehicle_number"],
                "position": {
                    "lat": vehicle["latitude"],
                    "lng": vehicle["longitude"]
                },
                "speed": vehicle["speed"],
                "heading": vehicle["heading"],
                "status": status,
                "status_color": status_color,
                "speed_status": speed_status,
                "fuel_level": vehicle["fuel_level"],
                "last_update": vehicle["last_update"],
                "tooltip": f"Vehicle {vehicle['vehicle_number']} - {status.title()} - {vehicle['speed']:.1f} km/h"
            })
        
        return render_data
    
    async def _process_geofences(self, vehicles_data: List[Dict]) -> List[Dict]:
        """Process geofences for all vehicles"""
        # Placeholder for geofence processing
        # In real implementation, would check vehicle positions against defined geofences
        return []
    
    async def _get_active_alerts(self) -> List[Dict]:
        """Get active alerts for all vehicles"""
        # Placeholder for alert processing
        return []
    
    async def _cache_processed_map_data(self, data: Dict):
        """Cache processed map data in Redis"""
        if self.use_redis:
            try:
                self.redis_client.setex(
                    "processed_map_data",
                    60,  # 1 minute cache
                    json.dumps(data, default=str)
                )
            except Exception as e:
                logger.error(f"Error caching map data: {str(e)}")
    
    def _empty_map_data(self) -> Dict[str, Any]:
        """Return empty map data structure"""
        return {
            "timestamp": datetime.now().isoformat(),
            "total_vehicles": 0,
            "active_vehicles": 0,
            "map_center": [14.5995, 120.9842],  # Default Philippines
            "map_zoom": 10,
            "map_bounds": {"north": 0, "south": 0, "east": 0, "west": 0},
            "vehicles": [],
            "geofences": [],
            "alerts": [],
            "last_update": datetime.now().isoformat()
        }
    
    async def _check_gps_drift(self, location_data: Dict) -> int:
        """Check for GPS drift against recent locations"""
        try:
            vehicle_id = location_data.get('vehicle_id')
            if not vehicle_id:
                return 0
            
            # Get last few locations
            recent_locations = self.db.query(VehicleTracking)\
                .filter(VehicleTracking.vehicle_id == vehicle_id)\
                .order_by(desc(VehicleTracking.device_timestamp))\
                .limit(3)\
                .all()
            
            if len(recent_locations) < 2:
                return 0
            
            current_pos = (location_data['latitude'], location_data['longitude'])
            
            # Check average distance from recent positions
            total_distance = 0
            for prev_location in recent_locations:
                prev_pos = (prev_location.latitude, prev_location.longitude)
                distance = geodesic(current_pos, prev_pos).meters
                total_distance += distance
            
            avg_distance = total_distance / len(recent_locations)
            
            # Penalize if average distance suggests drift
            if avg_distance > 500:  # 500m average drift
                return 40
            elif avg_distance > 200:  # 200m average drift
                return 20
            else:
                return 0
                
        except Exception as e:
            logger.error(f"Error checking GPS drift: {str(e)}")
            return 0
    
    async def _auto_correct_location(self, location_data: Dict) -> Dict:
        """Auto-correct GPS location using map matching"""
        # Placeholder for map matching algorithm
        # In real implementation, would snap to roads, correct drift, etc.
        return location_data
    
    async def _get_recent_multi_device_data(self, vehicle_id: str) -> List[Dict]:
        """Get recent data from all devices for a vehicle"""
        try:
            # Get last 5 minutes of data from all devices
            cutoff_time = datetime.now() - timedelta(minutes=5)
            
            recent_data = self.db.query(VehicleTracking)\
                .filter(
                    and_(
                        VehicleTracking.vehicle_id == vehicle_id,
                        VehicleTracking.device_timestamp >= cutoff_time
                    )
                )\
                .order_by(desc(VehicleTracking.device_timestamp))\
                .all()
            
            processed_data = []
            for tracking in recent_data:
                device_type = "gps_tracker" if "tracker" in tracking.device_id.lower() else "mobile_app"
                
                processed_data.append({
                    "latitude": tracking.latitude,
                    "longitude": tracking.longitude,
                    "speed": tracking.speed,
                    "heading": tracking.heading,
                    "timestamp": tracking.device_timestamp.isoformat(),
                    "device_id": tracking.device_id,
                    "device_type": device_type,
                    "accuracy": getattr(tracking, 'accuracy', None)
                })
            
            return processed_data
            
        except Exception as e:
            logger.error(f"Error getting multi-device data: {str(e)}")
            return []