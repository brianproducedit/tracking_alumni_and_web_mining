"""
Vehicle Service
Handles vehicle management operations
"""
import logging
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from app.models.models import Vehicle, Alumni, VehicleTracking
from app.models.schemas import VehicleCreate, VehicleUpdate
import uuid
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VehicleService:
    """
    Service for managing vehicles in the fleet
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_vehicle(self, vehicle_data: VehicleCreate) -> Vehicle:
        """
        Create a new vehicle in the fleet
        """
        try:
            # Check if license plate already exists
            existing = self.db.query(Vehicle).filter(
                Vehicle.license_plate == vehicle_data.license_plate
            ).first()
            
            if existing:
                raise ValueError(f"Vehicle with license plate {vehicle_data.license_plate} already exists")
            
            # Create new vehicle
            vehicle = Vehicle(
                id=str(uuid.uuid4()),
                license_plate=vehicle_data.license_plate,
                make=vehicle_data.make,
                model=vehicle_data.model,
                year=vehicle_data.year,
                color=vehicle_data.color,
                vin=vehicle_data.vin,
                fuel_type=vehicle_data.fuel_type,
                assigned_alumni_id=vehicle_data.assigned_alumni_id,
                status="inactive",
                created_at=datetime.utcnow()
            )
            
            self.db.add(vehicle)
            self.db.commit()
            self.db.refresh(vehicle)
            
            logger.info(f"Vehicle created: {vehicle.license_plate}")
            return vehicle
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create vehicle: {e}")
            raise
    
    def get_vehicle_by_id(self, vehicle_id: str) -> Optional[Vehicle]:
        """
        Get vehicle by ID
        """
        return self.db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    
    def get_vehicles_by_alumni(self, alumni_id: str) -> List[Vehicle]:
        """
        Get all vehicles assigned to an alumni
        """
        return self.db.query(Vehicle).filter(
            Vehicle.assigned_alumni_id == alumni_id
        ).all()
    
    def get_all_vehicles(self, skip: int = 0, limit: int = 100) -> List[Vehicle]:
        """
        Get all vehicles with pagination
        """
        return self.db.query(Vehicle).offset(skip).limit(limit).all()
    
    def update_vehicle(self, vehicle_id: str, vehicle_update: VehicleUpdate) -> Vehicle:
        """
        Update vehicle information
        """
        try:
            vehicle = self.get_vehicle_by_id(vehicle_id)
            if not vehicle:
                raise ValueError(f"Vehicle {vehicle_id} not found")
            
            # Update fields
            update_data = vehicle_update.dict(exclude_unset=True)
            for field, value in update_data.items():
                if hasattr(vehicle, field):
                    setattr(vehicle, field, value)
            
            vehicle.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(vehicle)
            
            logger.info(f"Vehicle updated: {vehicle.license_plate}")
            return vehicle
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update vehicle: {e}")
            raise
    
    def delete_vehicle(self, vehicle_id: str) -> bool:
        """
        Delete a vehicle from the fleet
        """
        try:
            vehicle = self.get_vehicle_by_id(vehicle_id)
            if not vehicle:
                raise ValueError(f"Vehicle {vehicle_id} not found")
            
            # Check if vehicle has recent location data
            recent_locations = self.db.query(VehicleTracking).filter(
                VehicleTracking.vehicle_id == vehicle_id
            ).count()
            
            if recent_locations > 0:
                # Mark as deleted instead of hard delete to preserve history
                vehicle.status = "deleted"
                vehicle.deleted_at = datetime.utcnow()
                self.db.commit()
            else:
                # Hard delete if no location history
                self.db.delete(vehicle)
                self.db.commit()
            
            logger.info(f"Vehicle deleted: {vehicle.license_plate}")
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to delete vehicle: {e}")
            raise
    
    def assign_vehicle_to_alumni(self, vehicle_id: str, alumni_id: str) -> Vehicle:
        """
        Assign a vehicle to an alumni
        """
        try:
            vehicle = self.get_vehicle_by_id(vehicle_id)
            if not vehicle:
                raise ValueError(f"Vehicle {vehicle_id} not found")
            
            # Verify alumni exists
            alumni = self.db.query(Alumni).filter(Alumni.id == alumni_id).first()
            if not alumni:
                raise ValueError(f"Alumni {alumni_id} not found")
            
            vehicle.assigned_alumni_id = alumni_id
            vehicle.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(vehicle)
            
            logger.info(f"Vehicle {vehicle.license_plate} assigned to {alumni.first_name} {alumni.last_name}")
            return vehicle
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to assign vehicle: {e}")
            raise
    
    def unassign_vehicle(self, vehicle_id: str) -> Vehicle:
        """
        Unassign a vehicle from its current alumni
        """
        try:
            vehicle = self.get_vehicle_by_id(vehicle_id)
            if not vehicle:
                raise ValueError(f"Vehicle {vehicle_id} not found")
            
            vehicle.assigned_alumni_id = None
            vehicle.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(vehicle)
            
            logger.info(f"Vehicle {vehicle.license_plate} unassigned")
            return vehicle
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to unassign vehicle: {e}")
            raise
    
    def search_vehicles(self, query: str) -> List[Vehicle]:
        """
        Search vehicles by license plate, make, model, or VIN
        """
        search_term = f"%{query}%"
        
        return self.db.query(Vehicle).filter(
            (Vehicle.license_plate.ilike(search_term)) |
            (Vehicle.make.ilike(search_term)) |
            (Vehicle.model.ilike(search_term)) |
            (Vehicle.vin.ilike(search_term))
        ).all()
    
    def get_vehicle_summary_stats(self) -> Dict:
        """
        Get summary statistics for the vehicle fleet
        """
        try:
            total_vehicles = self.db.query(Vehicle).count()
            active_vehicles = self.db.query(Vehicle).filter(Vehicle.status == "active").count()
            assigned_vehicles = self.db.query(Vehicle).filter(Vehicle.assigned_alumni_id.isnot(None)).count()
            
            # Vehicle types breakdown
            fuel_types = self.db.query(Vehicle.fuel_type, func.count(Vehicle.id))\
                .group_by(Vehicle.fuel_type)\
                .all()
            
            # Make breakdown
            makes = self.db.query(Vehicle.make, func.count(Vehicle.id))\
                .group_by(Vehicle.make)\
                .limit(10)\
                .all()
            
            return {
                "total_vehicles": total_vehicles,
                "active_vehicles": active_vehicles,
                "assigned_vehicles": assigned_vehicles,
                "unassigned_vehicles": total_vehicles - assigned_vehicles,
                "fuel_types": dict(fuel_types),
                "top_makes": dict(makes)
            }
            
        except Exception as e:
            logger.error(f"Failed to get vehicle stats: {e}")
            return {"error": str(e)}