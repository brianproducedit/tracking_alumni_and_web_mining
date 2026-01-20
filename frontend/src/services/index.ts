// Export all services
export { default as apiClient, ApiService } from './apiClient';
export { authService } from './authService';
export { alumniService } from './alumniService';
export { fleetService } from './fleetService';
export { webMiningService } from './webMiningService';

// Export types
export type { ApiResponse, ApiError } from './apiClient';
export type { LoginRequest, LoginResponse, User } from './authService';
export type { 
  Alumni, 
  CreateAlumniRequest, 
  UpdateAlumniRequest, 
  AlumniListResponse, 
  AlumniQueryParams 
} from './alumniService';
export type { 
  Vehicle, 
  GpsLocation, 
  Route, 
  CreateVehicleRequest, 
  UpdateVehicleRequest, 
  VehicleListResponse, 
  FleetStats 
} from './fleetService';
export type { 
  WebMiningJob, 
  WebMiningResult, 
  CreateWebMiningJobRequest, 
  WebMiningStats, 
  SearchTemplate 
} from './webMiningService';