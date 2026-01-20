import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  Card,
  CardContent,
  IconButton,
  Tooltip,
  Chip,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Switch,
  FormControlLabel,
} from '@mui/material';
import {
  DirectionsCar as CarIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

// Fix for default markers in react-leaflet
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

// Custom vehicle icons
const createVehicleIcon = (status: string) => {
  const colors = {
    active: '#4caf50',
    idle: '#ff9800',
    offline: '#f44336',
    maintenance: '#9e9e9e',
  };
  
  return L.divIcon({
    html: `<div style="background-color: ${colors[status as keyof typeof colors] || '#9e9e9e'}; width: 20px; height: 20px; border-radius: 50%; border: 2px solid white; box-shadow: 0 2px 4px rgba(0,0,0,0.3);"></div>`,
    className: 'custom-vehicle-icon',
    iconSize: [20, 20],
    iconAnchor: [10, 10],
  });
};

// Mock vehicle data
const mockVehicles: Vehicle[] = [
  {
    id: 1,
    plateNumber: 'ABC-123',
    model: 'Toyota Hiace',
    driver: 'John Doe',
    status: 'active',
    position: [14.5995, 120.9842], // Manila
    speed: 45,
    lastUpdate: new Date().toISOString(),
    batteryLevel: 85,
    route: 'Alumni Event - BGC',
  },
  {
    id: 2,
    plateNumber: 'XYZ-789',
    model: 'Ford Transit',
    driver: 'Jane Smith',
    status: 'idle',
    position: [14.6091, 121.0223], // Makati
    speed: 0,
    lastUpdate: new Date(Date.now() - 5 * 60 * 1000).toISOString(),
    batteryLevel: 72,
    route: 'Available',
  },
  {
    id: 3,
    plateNumber: 'DEF-456',
    model: 'Mitsubishi L300',
    driver: 'Mike Johnson',
    status: 'offline',
    position: [14.5764, 121.0851], // Ortigas
    speed: 0,
    lastUpdate: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
    batteryLevel: 15,
    route: 'Maintenance',
  },
];

interface Vehicle {
  id: number;
  plateNumber: string;
  model: string;
  driver: string;
  status: string;
  position: [number, number];
  speed: number;
  lastUpdate: string;
  batteryLevel: number;
  route: string;
}

const FleetTracking: React.FC = () => {
  const [vehicles, setVehicles] = useState<Vehicle[]>(mockVehicles);
  const [selectedVehicle, setSelectedVehicle] = useState<Vehicle | null>(null);
  const [mapCenter, setMapCenter] = useState<[number, number]>([14.5995, 120.9842]);
  const [filterStatus, setFilterStatus] = useState('all');
  const [realTimeEnabled, setRealTimeEnabled] = useState(true);
  const [lastUpdate, setLastUpdate] = useState(new Date());

  // Simulate real-time updates
  useEffect(() => {
    if (!realTimeEnabled) return;

    const interval = setInterval(() => {
      setVehicles(prev => prev.map(vehicle => {
        if (vehicle.status === 'active') {
          // Simulate small position changes for active vehicles
          const lat = vehicle.position[0] + (Math.random() - 0.5) * 0.001;
          const lng = vehicle.position[1] + (Math.random() - 0.5) * 0.001;
          const speed = Math.max(0, vehicle.speed + (Math.random() - 0.5) * 10);
          
          return {
            ...vehicle,
            position: [lat, lng] as [number, number],
            speed: Math.round(speed),
            lastUpdate: new Date().toISOString(),
          };
        }
        return vehicle;
      }));
      setLastUpdate(new Date());
    }, 5000); // Update every 5 seconds

    return () => clearInterval(interval);
  }, [realTimeEnabled]);

  const filteredVehicles = vehicles.filter(vehicle => 
    filterStatus === 'all' || vehicle.status === filterStatus
  );

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active': return 'success';
      case 'idle': return 'warning';
      case 'offline': return 'error';
      case 'maintenance': return 'default';
      default: return 'default';
    }
  };

  const handleVehicleClick = (vehicle: Vehicle) => {
    setSelectedVehicle(vehicle);
    setMapCenter(vehicle.position);
  };

  const handleRefresh = () => {
    setLastUpdate(new Date());
    // In real app, this would fetch fresh data from API
  };

  return (
    <Box>
      <Typography variant="h4" component="h1" fontWeight="bold" gutterBottom>
        Fleet Tracking
      </Typography>

      {/* Controls */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <InputLabel>Filter Status</InputLabel>
            <Select
              value={filterStatus}
              label="Filter Status"
              onChange={(e) => setFilterStatus(e.target.value)}
            >
              <MenuItem value="all">All Vehicles</MenuItem>
              <MenuItem value="active">Active</MenuItem>
              <MenuItem value="idle">Idle</MenuItem>
              <MenuItem value="offline">Offline</MenuItem>
              <MenuItem value="maintenance">Maintenance</MenuItem>
            </Select>
          </FormControl>
          
          <FormControlLabel
            control={
              <Switch
                checked={realTimeEnabled}
                onChange={(e) => setRealTimeEnabled(e.target.checked)}
                color="primary"
              />
            }
            label="Real-time Updates"
          />
          
          <Tooltip title="Refresh Data">
            <IconButton onClick={handleRefresh} color="primary">
              <RefreshIcon />
            </IconButton>
          </Tooltip>
          
          <Typography variant="body2" color="text.secondary" sx={{ ml: 'auto' }}>
            Last updated: {lastUpdate.toLocaleTimeString()}
          </Typography>
        </Box>
      </Paper>

      <Box sx={{ display: 'flex', gap: 3, mb: 3 }}>
        {/* Map */}
        <Box sx={{ flex: 2 }}>
          <Card sx={{ height: 600 }}>
            <CardContent sx={{ p: 0, height: '100%', '&:last-child': { pb: 0 } }}>
              <MapContainer
                center={mapCenter}
                zoom={13}
                style={{ height: '100%', width: '100%' }}
              >
                <TileLayer
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />
                {filteredVehicles.map((vehicle) => (
                  <Marker
                    key={vehicle.id}
                    position={vehicle.position}
                    icon={createVehicleIcon(vehicle.status)}
                    eventHandlers={{
                      click: () => handleVehicleClick(vehicle),
                    }}
                  >
                    <Popup>
                      <Box sx={{ minWidth: 200 }}>
                        <Typography variant="h6" gutterBottom>
                          {vehicle.plateNumber}
                        </Typography>
                        <Typography variant="body2">
                          <strong>Model:</strong> {vehicle.model}
                        </Typography>
                        <Typography variant="body2">
                          <strong>Driver:</strong> {vehicle.driver}
                        </Typography>
                        <Typography variant="body2">
                          <strong>Speed:</strong> {vehicle.speed} km/h
                        </Typography>
                        <Typography variant="body2">
                          <strong>Route:</strong> {vehicle.route}
                        </Typography>
                        <Box sx={{ mt: 1 }}>
                          <Chip
                            label={vehicle.status.toUpperCase()}
                            color={getStatusColor(vehicle.status) as any}
                            size="small"
                          />
                        </Box>
                      </Box>
                    </Popup>
                  </Marker>
                ))}
              </MapContainer>
            </CardContent>
          </Card>
        </Box>

        {/* Vehicle List */}
        <Box sx={{ flex: 1 }}>
          <Card sx={{ height: 600, overflow: 'auto' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Fleet Status ({filteredVehicles.length} vehicles)
              </Typography>
              
              {filteredVehicles.map((vehicle) => (
                <Card
                  key={vehicle.id}
                  variant="outlined"
                  sx={{
                    mb: 2,
                    cursor: 'pointer',
                    border: selectedVehicle?.id === vehicle.id ? 2 : 1,
                    borderColor: selectedVehicle?.id === vehicle.id ? 'primary.main' : 'divider',
                    '&:hover': { boxShadow: 2 },
                  }}
                  onClick={() => handleVehicleClick(vehicle)}
                >
                  <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                      <CarIcon sx={{ mr: 1, color: 'text.secondary' }} />
                      <Typography variant="subtitle1" fontWeight="bold">
                        {vehicle.plateNumber}
                      </Typography>
                      <Chip
                        label={vehicle.status}
                        color={getStatusColor(vehicle.status) as any}
                        size="small"
                        sx={{ ml: 'auto' }}
                      />
                    </Box>
                    
                    <Typography variant="body2" color="text.secondary" gutterBottom>
                      {vehicle.model} • {vehicle.driver}
                    </Typography>
                    
                    <Typography variant="body2" gutterBottom>
                      <strong>Route:</strong> {vehicle.route}
                    </Typography>
                    
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 1 }}>
                      <Typography variant="body2">
                        Speed: {vehicle.speed} km/h
                      </Typography>
                      <Typography variant="body2">
                        Battery: {vehicle.batteryLevel}%
                      </Typography>
                    </Box>
                    
                    <Typography variant="caption" color="text.secondary">
                      Updated: {new Date(vehicle.lastUpdate).toLocaleTimeString()}
                    </Typography>
                  </CardContent>
                </Card>
              ))}
            </CardContent>
          </Card>
        </Box>
      </Box>

      {/* Statistics */}
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 2, mt: 2 }}>
        <Card>
          <CardContent>
            <Typography variant="h6" color="success.main">
              {vehicles.filter(v => v.status === 'active').length}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Active Vehicles
            </Typography>
          </CardContent>
        </Card>
        <Card>
          <CardContent>
            <Typography variant="h6" color="warning.main">
              {vehicles.filter(v => v.status === 'idle').length}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Idle Vehicles
            </Typography>
          </CardContent>
        </Card>
        <Card>
          <CardContent>
            <Typography variant="h6" color="error.main">
              {vehicles.filter(v => v.status === 'offline').length}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Offline Vehicles
            </Typography>
          </CardContent>
        </Card>
        <Card>
          <CardContent>
            <Typography variant="h6">
              {Math.round(vehicles.reduce((acc, v) => acc + v.speed, 0) / vehicles.length)}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Avg Speed (km/h)
            </Typography>
          </CardContent>
        </Card>
      </Box>
    </Box>
  );
};

export default FleetTracking;