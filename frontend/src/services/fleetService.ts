import { ApiService } from './apiClient';

// Fleet tracking interfaces
export interface Vehicle {
  id: number;
  vehicle_id: string;
  license_plate: string;
  make: string;
  model: string;
  year: number;
  driver_name?: string;
  driver_phone?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface GpsLocation {
  id: number;
  vehicle_id: number;
  latitude: number;
  longitude: number;
  altitude?: number;
  speed?: number;
  heading?: number;
  accuracy?: number;
  timestamp: string;
  created_at: string;
}

export interface Route {
  id: number;
  vehicle_id: number;
  route_name: string;
  start_location: string;
  end_location: string;
  distance_km?: number;
  estimated_duration_minutes?: number;
  waypoints: {
    latitude: number;
    longitude: number;
    order: number;
  }[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CreateVehicleRequest {
  vehicle_id: string;
  license_plate: string;
  make: string;
  model: string;
  year: number;
  driver_name?: string;
  driver_phone?: string;
}

export interface UpdateVehicleRequest extends Partial<CreateVehicleRequest> {
  is_active?: boolean;
}

export interface VehicleListResponse {
  vehicles: Vehicle[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

export interface LocationQueryParams {
  vehicle_id?: number;
  start_date?: string;
  end_date?: string;
  limit?: number;
}

export interface FleetStats {
  total_vehicles: number;
  active_vehicles: number;
  vehicles_online: number;
  total_distance_today: number;
  average_speed: number;
  alerts_count: number;
}

// Fleet service
class FleetService extends ApiService {
  // Vehicles management
  async getVehicles(_params?: { page?: number; per_page?: number; search?: string }): Promise<VehicleListResponse> {
    // Backend provides /vehicles returning raw list (no pagination wrapper)
    const list = await this.get<Vehicle[]>('/vehicles');
    return {
      vehicles: list,
      total: list.length,
      page: 1,
      per_page: list.length,
      total_pages: 1
    };
  }

  async getVehicleById(id: number): Promise<Vehicle> {
    return this.get<Vehicle>(`/vehicles/${id}`);
  }

  async createVehicle(data: CreateVehicleRequest): Promise<Vehicle> {
    return this.post<Vehicle>('/vehicles', data);
  }

  async updateVehicle(id: number, data: UpdateVehicleRequest): Promise<Vehicle> {
    return this.put<Vehicle>(`/vehicles/${id}`, data);
  }

  async deleteVehicle(id: number): Promise<void> {
    await this.delete(`/vehicles/${id}`);
  }

  // GPS tracking
  async getVehicleLocations(_params?: LocationQueryParams): Promise<GpsLocation[]> {
    throw new Error('Endpoint /fleet/locations not implemented on backend');
  }

  async getLatestVehicleLocation(vehicleId: number): Promise<GpsLocation | null> {
    // Map to existing current location endpoint
    const res = await this.get<any>(`/fleet/vehicles/${vehicleId}/location/current`);
    return (res && res.data) ? res.data : null; // APIResponse wrapper
  }

  async getVehicleLocationHistory(
    _vehicleId: number,
    _startDate?: string,
    _endDate?: string
  ): Promise<GpsLocation[]> {
    throw new Error('Vehicle location history endpoint not implemented');
  }

  // Real-time tracking
  async getAllVehicleLocations(): Promise<(GpsLocation & { vehicle: Vehicle })[]> {
    throw new Error('Real-time tracking endpoint not implemented');
  }

  // Routes management
  async getRoutes(_vehicleId?: number): Promise<Route[]> {
    throw new Error('Routes listing endpoint not implemented');
  }

  async getRouteById(_id: number): Promise<Route> {
    throw new Error('Get route by id endpoint not implemented');
  }

  async createRoute(_data: {
    vehicle_id: number;
    route_name: string;
    start_location: string;
    end_location: string;
    waypoints: { latitude: number; longitude: number; order: number }[];
  }): Promise<Route> {
    throw new Error('Create route endpoint not implemented');
  }

  async updateRoute(_id: number, _data: Partial<Route>): Promise<Route> {
    throw new Error('Update route endpoint not implemented');
  }

  async deleteRoute(_id: number): Promise<void> {
    throw new Error('Delete route endpoint not implemented');
  }

  // Fleet statistics and analytics
  async getFleetStats(): Promise<FleetStats> {
    // Use overview endpoint and adapt shape
    const res = await this.get<any>('/fleet/overview');
    const data = res.data || {};
    return {
      total_vehicles: data.total_vehicles || 0,
      active_vehicles: data.active_vehicles || 0,
      vehicles_online: data.vehicles_online || 0,
      total_distance_today: data.total_distance_today || 0,
      average_speed: data.average_speed || 0,
      alerts_count: data.alerts_count || 0,
    };
  }

  async getVehicleStats(vehicleId: number, days: number = 7): Promise<{
    total_distance: number;
    total_time: number;
    average_speed: number;
    max_speed: number;
    locations_count: number;
  }> {
    const res = await this.get<any>(`/fleet/vehicles/${vehicleId}/statistics`, { days });
    const data = res.data || {};
    return {
      total_distance: data.total_distance || 0,
      total_time: data.total_time || 0,
      average_speed: data.average_speed || 0,
      max_speed: data.max_speed || 0,
      locations_count: data.locations_count || 0,
    };
  }

  // Geofencing
  async getGeofences(): Promise<{
    id: number;
    name: string;
    type: 'circle' | 'polygon';
    coordinates: number[][];
    radius?: number;
    is_active: boolean;
  }[]> {
    throw new Error('Geofence list endpoint not implemented');
  }

  async createGeofence(data: {
    name: string;
    type: 'circle' | 'polygon';
    coordinates: number[][];
    radius?: number;
  }): Promise<any> {
    return this.post('/fleet/geofences', data); // create is implemented
  }

  // Alerts and notifications
  async getAlerts(_vehicleId?: number): Promise<{
    id: number;
    vehicle_id: number;
    alert_type: string;
    message: string;
    severity: 'low' | 'medium' | 'high' | 'critical';
    is_read: boolean;
    created_at: string;
  }[]> {
    throw new Error('Fleet alerts list endpoint not implemented');
  }

  async markAlertAsRead(_alertId: number): Promise<void> {
    throw new Error('Mark alert as read endpoint not implemented');
  }
}

export const fleetService = new FleetService();