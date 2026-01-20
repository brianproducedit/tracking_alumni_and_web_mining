import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  CardHeader,
  IconButton,
  Tooltip,
  Button,
  LinearProgress,
  Chip,
  Avatar,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Divider,
} from '@mui/material';
import {
  People as PeopleIcon,
  DirectionsCar as CarIcon,
  Search as SearchIcon,
  Refresh as RefreshIcon,
  Notifications as NotificationsIcon,
  EventNote as EventIcon,
  Assessment as AssessmentIcon,
  Speed as SpeedIcon,
} from '@mui/icons-material';
import {
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
} from 'recharts';
import { useSocket } from '../../contexts/SocketContext';
import RealTimeStatus from '../../components/RealTime/RealTimeStatus';

// Mock data for dashboard metrics
const systemMetrics = {
  alumni: {
    total: 1247,
    active: 892,
    recentAdded: 23,
    trend: '+12%',
  },
  fleet: {
    total: 15,
    active: 9,
    idle: 4,
    offline: 2,
    avgSpeed: 42,
  },
  webMining: {
    totalSearches: 1247,
    profilesFound: 687,
    successRate: 55.1,
    recentFindings: 34,
  },
  events: {
    upcoming: 8,
    thisMonth: 23,
    totalAttendees: 456,
  },
};

const weeklyData = [
  { day: 'Mon', alumni: 12, vehicles: 8, searches: 45 },
  { day: 'Tue', alumni: 19, vehicles: 11, searches: 52 },
  { day: 'Wed', alumni: 15, vehicles: 9, searches: 38 },
  { day: 'Thu', alumni: 22, vehicles: 12, searches: 61 },
  { day: 'Fri', alumni: 18, vehicles: 10, searches: 44 },
  { day: 'Sat', alumni: 8, vehicles: 6, searches: 28 },
  { day: 'Sun', alumni: 5, vehicles: 4, searches: 19 },
];

const alumniDistribution = [
  { status: 'Employed', count: 756, color: '#4caf50' },
  { status: 'Student', count: 234, color: '#2196f3' },
  { status: 'Entrepreneur', count: 156, color: '#ff9800' },
  { status: 'Unemployed', count: 101, color: '#f44336' },
];

const recentActivities = [
  {
    id: 1,
    type: 'alumni',
    title: 'New Alumni Profile Added',
    description: 'Maria Santos - Software Engineer at Google',
    time: '2 hours ago',
    icon: PeopleIcon,
    color: 'primary',
  },
  {
    id: 2,
    type: 'fleet',
    title: 'Vehicle ABC-123 Route Completed',
    description: 'Alumni event transportation to BGC',
    time: '4 hours ago',
    icon: CarIcon,
    color: 'success',
  },
  {
    id: 3,
    type: 'mining',
    title: 'Web Mining Discovery',
    description: '15 new LinkedIn profiles found',
    time: '6 hours ago',
    icon: SearchIcon,
    color: 'info',
  },
  {
    id: 4,
    type: 'event',
    title: 'Alumni Reunion Scheduled',
    description: 'Class of 2020 reunion - 150 attendees expected',
    time: '8 hours ago',
    icon: EventIcon,
    color: 'warning',
  },
];

const Dashboard: React.FC = () => {
  const [lastUpdate, setLastUpdate] = useState(new Date());
  const [refreshing, setRefreshing] = useState(false);
  const { addNotification } = useSocket();

  const handleRefresh = async () => {
    setRefreshing(true);
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 2000));
    setLastUpdate(new Date());
    setRefreshing(false);
    
    // Add a notification about the refresh
    addNotification({
      type: 'system',
      title: 'Dashboard Refreshed',
      message: 'Dashboard data has been updated with latest information',
      priority: 'low',
    });
  };

  // Simulate real-time updates
  useEffect(() => {
    const interval = setInterval(() => {
      setLastUpdate(new Date());
    }, 30000); // Update every 30 seconds

    return () => clearInterval(interval);
  }, []);

  return (
    <Box>
      {/* Header */}
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 3 }}>
        <Box>
          <Typography variant="h4" component="h1" fontWeight="bold" gutterBottom>
            Dashboard Overview
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Real-time system monitoring and analytics
          </Typography>
        </Box>
        
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
          <RealTimeStatus />
          <Tooltip title="System Notifications">
            <IconButton color="primary">
              <NotificationsIcon />
            </IconButton>
          </Tooltip>
          <Tooltip title="Refresh Data">
            <IconButton onClick={handleRefresh} disabled={refreshing}>
              <RefreshIcon />
            </IconButton>
          </Tooltip>
          <Typography variant="body2" color="text.secondary">
            Last updated: {lastUpdate.toLocaleTimeString()}
          </Typography>
        </Box>
      </Box>

      {refreshing && <LinearProgress sx={{ mb: 2 }} />}

      {/* Key Metrics Cards */}
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 3, mb: 3 }}>
        {/* Alumni Metrics */}
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Avatar sx={{ bgcolor: 'primary.main' }}>
                  <PeopleIcon />
                </Avatar>
                <Box>
                  <Typography variant="h5" fontWeight="bold">
                    {systemMetrics.alumni.total.toLocaleString()}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Total Alumni
                  </Typography>
                </Box>
              </Box>
              <Chip 
                label={systemMetrics.alumni.trend}
                color="success"
                size="small"
              />
            </Box>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
              <Typography variant="body2">Active: {systemMetrics.alumni.active}</Typography>
              <Typography variant="body2">Recent: +{systemMetrics.alumni.recentAdded}</Typography>
            </Box>
            <LinearProgress 
              variant="determinate" 
              value={(systemMetrics.alumni.active / systemMetrics.alumni.total) * 100}
              sx={{ height: 6, borderRadius: 3 }}
            />
          </CardContent>
        </Card>

        {/* Fleet Metrics */}
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Avatar sx={{ bgcolor: 'success.main' }}>
                  <CarIcon />
                </Avatar>
                <Box>
                  <Typography variant="h5" fontWeight="bold">
                    {systemMetrics.fleet.total}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Fleet Vehicles
                  </Typography>
                </Box>
              </Box>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <SpeedIcon sx={{ fontSize: 16 }} />
                <Typography variant="body2">{systemMetrics.fleet.avgSpeed} km/h</Typography>
              </Box>
            </Box>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
              <Typography variant="body2" color="success.main">Active: {systemMetrics.fleet.active}</Typography>
              <Typography variant="body2" color="warning.main">Idle: {systemMetrics.fleet.idle}</Typography>
              <Typography variant="body2" color="error.main">Offline: {systemMetrics.fleet.offline}</Typography>
            </Box>
            <LinearProgress 
              variant="determinate" 
              value={(systemMetrics.fleet.active / systemMetrics.fleet.total) * 100}
              sx={{ height: 6, borderRadius: 3 }}
            />
          </CardContent>
        </Card>

        {/* Web Mining Metrics */}
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Avatar sx={{ bgcolor: 'info.main' }}>
                  <SearchIcon />
                </Avatar>
                <Box>
                  <Typography variant="h5" fontWeight="bold">
                    {systemMetrics.webMining.profilesFound}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Profiles Found
                  </Typography>
                </Box>
              </Box>
              <Chip 
                label={`${systemMetrics.webMining.successRate}%`}
                color="info"
                size="small"
              />
            </Box>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
              <Typography variant="body2">Searches: {systemMetrics.webMining.totalSearches}</Typography>
              <Typography variant="body2">Recent: +{systemMetrics.webMining.recentFindings}</Typography>
            </Box>
            <LinearProgress 
              variant="determinate" 
              value={systemMetrics.webMining.successRate}
              sx={{ height: 6, borderRadius: 3 }}
            />
          </CardContent>
        </Card>

        {/* Events Metrics */}
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Avatar sx={{ bgcolor: 'warning.main' }}>
                  <EventIcon />
                </Avatar>
                <Box>
                  <Typography variant="h5" fontWeight="bold">
                    {systemMetrics.events.upcoming}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Upcoming Events
                  </Typography>
                </Box>
              </Box>
              <Chip 
                label={`${systemMetrics.events.totalAttendees} attendees`}
                color="warning"
                size="small"
              />
            </Box>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
              <Typography variant="body2">This Month: {systemMetrics.events.thisMonth}</Typography>
              <Typography variant="body2">Total: {systemMetrics.events.totalAttendees}</Typography>
            </Box>
            <LinearProgress 
              variant="determinate" 
              value={75}
              sx={{ height: 6, borderRadius: 3 }}
            />
          </CardContent>
        </Card>
      </Box>

      {/* Charts Section */}
      <Box sx={{ display: 'flex', gap: 3, mb: 3, flexWrap: 'wrap' }}>
        {/* Weekly Activity Chart */}
        <Card sx={{ flex: 2, minWidth: 500 }}>
          <CardHeader title="Weekly Activity Trends" />
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={weeklyData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="day" />
                <YAxis />
                <RechartsTooltip />
                <Line type="monotone" dataKey="alumni" stroke="#1976d2" strokeWidth={2} name="Alumni Added" />
                <Line type="monotone" dataKey="vehicles" stroke="#4caf50" strokeWidth={2} name="Vehicle Activity" />
                <Line type="monotone" dataKey="searches" stroke="#ff9800" strokeWidth={2} name="Web Searches" />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Alumni Status Distribution */}
        <Card sx={{ flex: 1, minWidth: 350 }}>
          <CardHeader title="Alumni Employment Status" />
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={alumniDistribution}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={(entry) => `${entry.status}: ${entry.count}`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="count"
                >
                  {alumniDistribution.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <RechartsTooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </Box>

      {/* Recent Activities */}
      <Card>
        <CardHeader 
          title="Recent System Activities" 
          action={
            <Button variant="outlined" size="small">
              View All
            </Button>
          }
        />
        <CardContent sx={{ p: 0 }}>
          <List>
            {recentActivities.map((activity, index) => (
              <React.Fragment key={activity.id}>
                <ListItem>
                  <ListItemAvatar>
                    <Avatar sx={{ bgcolor: `${activity.color}.main` }}>
                      <activity.icon />
                    </Avatar>
                  </ListItemAvatar>
                  <ListItemText
                    primary={activity.title}
                    secondary={
                      <Box>
                        <Typography variant="body2" gutterBottom>
                          {activity.description}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {activity.time}
                        </Typography>
                      </Box>
                    }
                  />
                </ListItem>
                {index < recentActivities.length - 1 && <Divider variant="inset" component="li" />}
              </React.Fragment>
            ))}
          </List>
        </CardContent>
      </Card>

      {/* Quick Actions */}
      <Box sx={{ mt: 3, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
        <Button variant="contained" startIcon={<PeopleIcon />}>
          Add Alumni
        </Button>
        <Button variant="outlined" startIcon={<CarIcon />}>
          Track Vehicle
        </Button>
        <Button variant="outlined" startIcon={<SearchIcon />}>
          Start Web Mining
        </Button>
        <Button variant="outlined" startIcon={<EventIcon />}>
          Create Event
        </Button>
        <Button variant="outlined" startIcon={<AssessmentIcon />}>
          Generate Report
        </Button>
      </Box>
    </Box>
  );
};

export default Dashboard;