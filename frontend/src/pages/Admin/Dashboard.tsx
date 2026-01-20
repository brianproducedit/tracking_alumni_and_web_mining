import React from 'react';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  Avatar,
  LinearProgress,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  IconButton,
  Divider,
  Paper,
  Stack,
} from '@mui/material';
import {
  People as PeopleIcon,
  DirectionsCar as FleetIcon,
  TrendingUp as TrendingUpIcon,
  Notifications as NotificationsIcon,
  School as AlumnusIcon,
  Person as PersonIcon,
  AdminPanelSettings as AdminIcon,
  MoreVert as MoreVertIcon,
  ArrowUpward as ArrowUpwardIcon,
  ArrowDownward as ArrowDownwardIcon,
} from '@mui/icons-material';

// Mock data for dashboard - in real app this would come from API
const dashboardStats = [
  {
    title: 'Total Users',
    value: '1,247',
    change: '+12%',
    changeType: 'increase' as const,
    icon: <PeopleIcon />,
    color: '#1976d2',
    bgColor: '#e3f2fd',
  },
  {
    title: 'Active Alumni',
    value: '856',
    change: '+8%',
    changeType: 'increase' as const,
    icon: <AlumnusIcon />,
    color: '#388e3c',
    bgColor: '#e8f5e8',
  },
  {
    title: 'Fleet Vehicles',
    value: '42',
    change: '-2%',
    changeType: 'decrease' as const,
    icon: <FleetIcon />,
    color: '#f57c00',
    bgColor: '#fff8e1',
  },
  {
    title: 'Web Mining Jobs',
    value: '156',
    change: '+24%',
    changeType: 'increase' as const,
    icon: <TrendingUpIcon />,
    color: '#7b1fa2',
    bgColor: '#f3e5f5',
  },
];

const recentActivities = [
  {
    id: 1,
    user: 'John Smith',
    action: 'New user registration',
    time: '2 minutes ago',
    type: 'user',
    avatar: 'J',
  },
  {
    id: 2,
    user: 'System',
    action: 'Fleet vehicle GPS update',
    time: '5 minutes ago',
    type: 'fleet',
    avatar: 'S',
  },
  {
    id: 3,
    user: 'Sarah Johnson',
    action: 'Alumni profile updated',
    time: '12 minutes ago',
    type: 'alumni',
    avatar: 'S',
  },
  {
    id: 4,
    user: 'Mike Wilson',
    action: 'Web mining job completed',
    time: '1 hour ago',
    type: 'mining',
    avatar: 'M',
  },
  {
    id: 5,
    user: 'Admin',
    action: 'System backup completed',
    time: '2 hours ago',
    type: 'system',
    avatar: 'A',
  },
];

const systemHealth = [
  { name: 'Database', status: 98, color: '#4caf50' },
  { name: 'Web Mining', status: 87, color: '#ff9800' },
  { name: 'Fleet Tracking', status: 94, color: '#2196f3' },
  { name: 'Authentication', status: 99, color: '#4caf50' },
];

const AdminDashboard: React.FC = () => {
  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'user': return <PersonIcon fontSize="small" />;
      case 'fleet': return <FleetIcon fontSize="small" />;
      case 'alumni': return <AlumnusIcon fontSize="small" />;
      case 'mining': return <TrendingUpIcon fontSize="small" />;
      default: return <AdminIcon fontSize="small" />;
    }
  };

  const getActivityColor = (type: string) => {
    switch (type) {
      case 'user': return '#1976d2';
      case 'fleet': return '#f57c00';
      case 'alumni': return '#388e3c';
      case 'mining': return '#7b1fa2';
      default: return '#757575';
    }
  };

  return (
    <Box sx={{ p: 3 }}>
      {/* Header */}
      <Box mb={4}>
        <Typography variant="h4" fontWeight={700} color="text.primary" gutterBottom>
          Dashboard Overview
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Welcome back! Here's what's happening with your alumni tracking system today.
        </Typography>
      </Box>

      <Grid container spacing={3}>
        {/* Stats Cards */}
        {dashboardStats.map((stat, index) => (
          <Grid size={{ xs: 12, sm: 6, lg: 3 }} key={index}>
            <Card sx={{ 
              boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
              borderRadius: 2,
              height: '100%',
            }}>
              <CardContent>
                <Box display="flex" alignItems="center" justifyContent="space-between" mb={2}>
                  <Avatar
                    sx={{
                      bgcolor: stat.bgColor,
                      color: stat.color,
                      width: 48,
                      height: 48,
                    }}
                  >
                    {stat.icon}
                  </Avatar>
                  <Box display="flex" alignItems="center" gap={0.5}>
                    {stat.changeType === 'increase' ? (
                      <ArrowUpwardIcon sx={{ color: '#4caf50', fontSize: 16 }} />
                    ) : (
                      <ArrowDownwardIcon sx={{ color: '#f44336', fontSize: 16 }} />
                    )}
                    <Typography 
                      variant="caption" 
                      color={stat.changeType === 'increase' ? '#4caf50' : '#f44336'}
                      fontWeight={600}
                    >
                      {stat.change}
                    </Typography>
                  </Box>
                </Box>
                <Typography variant="h4" fontWeight={700} color="text.primary" gutterBottom>
                  {stat.value}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {stat.title}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}

        {/* System Health */}
        <Grid size={{ xs: 12, lg: 8 }}>
          <Card sx={{ boxShadow: '0 2px 8px rgba(0,0,0,0.1)', borderRadius: 2, height: '100%' }}>
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between" mb={3}>
                <Typography variant="h6" fontWeight={600}>
                  System Health
                </Typography>
                <IconButton size="small">
                  <MoreVertIcon />
                </IconButton>
              </Box>
              <Stack spacing={3}>
                {systemHealth.map((system) => (
                  <Box key={system.name}>
                    <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
                      <Typography variant="body2" fontWeight={500}>
                        {system.name}
                      </Typography>
                      <Typography variant="body2" fontWeight={600} color={system.color}>
                        {system.status}%
                      </Typography>
                    </Box>
                    <LinearProgress
                      variant="determinate"
                      value={system.status}
                      sx={{
                        height: 8,
                        borderRadius: 4,
                        backgroundColor: '#f5f5f5',
                        '& .MuiLinearProgress-bar': {
                          backgroundColor: system.color,
                          borderRadius: 4,
                        },
                      }}
                    />
                  </Box>
                ))}
              </Stack>
            </CardContent>
          </Card>
        </Grid>

        {/* Recent Activities */}
        <Grid size={{ xs: 12, lg: 4 }}>
          <Card sx={{ boxShadow: '0 2px 8px rgba(0,0,0,0.1)', borderRadius: 2, height: '100%' }}>
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between" mb={3}>
                <Typography variant="h6" fontWeight={600}>
                  Recent Activities
                </Typography>
                <IconButton size="small">
                  <NotificationsIcon />
                </IconButton>
              </Box>
              <List sx={{ p: 0 }}>
                {recentActivities.map((activity, index) => (
                  <React.Fragment key={activity.id}>
                    <ListItem sx={{ px: 0, py: 1.5 }}>
                      <ListItemAvatar>
                        <Avatar
                          sx={{
                            bgcolor: getActivityColor(activity.type),
                            width: 36,
                            height: 36,
                            fontSize: '14px',
                          }}
                        >
                          {getActivityIcon(activity.type)}
                        </Avatar>
                      </ListItemAvatar>
                      <ListItemText
                        primary={
                          <Typography variant="body2" fontWeight={500}>
                            {activity.action}
                          </Typography>
                        }
                        secondary={
                          <Box>
                            <Typography variant="caption" color="text.secondary">
                              by {activity.user}
                            </Typography>
                            <Typography variant="caption" color="text.secondary" display="block">
                              {activity.time}
                            </Typography>
                          </Box>
                        }
                      />
                    </ListItem>
                    {index < recentActivities.length - 1 && <Divider />}
                  </React.Fragment>
                ))}
              </List>
            </CardContent>
          </Card>
        </Grid>

        {/* Quick Actions */}
        <Grid size={{ xs: 12 }}>
          <Card sx={{ boxShadow: '0 2px 8px rgba(0,0,0,0.1)', borderRadius: 2 }}>
            <CardContent>
              <Typography variant="h6" fontWeight={600} mb={3}>
                Quick Actions
              </Typography>
              <Grid container spacing={2}>
                <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                  <Paper
                    sx={{
                      p: 2,
                      textAlign: 'center',
                      cursor: 'pointer',
                      borderRadius: 2,
                      border: '1px solid #e0e0e0',
                      '&:hover': {
                        backgroundColor: '#f5f5f5',
                        borderColor: '#1976d2',
                      },
                    }}
                  >
                    <PeopleIcon sx={{ fontSize: 32, color: '#1976d2', mb: 1 }} />
                    <Typography variant="body2" fontWeight={500}>
                      Add New User
                    </Typography>
                  </Paper>
                </Grid>
                <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                  <Paper
                    sx={{
                      p: 2,
                      textAlign: 'center',
                      cursor: 'pointer',
                      borderRadius: 2,
                      border: '1px solid #e0e0e0',
                      '&:hover': {
                        backgroundColor: '#f5f5f5',
                        borderColor: '#f57c00',
                      },
                    }}
                  >
                    <FleetIcon sx={{ fontSize: 32, color: '#f57c00', mb: 1 }} />
                    <Typography variant="body2" fontWeight={500}>
                      Track Vehicles
                    </Typography>
                  </Paper>
                </Grid>
                <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                  <Paper
                    sx={{
                      p: 2,
                      textAlign: 'center',
                      cursor: 'pointer',
                      borderRadius: 2,
                      border: '1px solid #e0e0e0',
                      '&:hover': {
                        backgroundColor: '#f5f5f5',
                        borderColor: '#388e3c',
                      },
                    }}
                  >
                    <AlumnusIcon sx={{ fontSize: 32, color: '#388e3c', mb: 1 }} />
                    <Typography variant="body2" fontWeight={500}>
                      Alumni Search
                    </Typography>
                  </Paper>
                </Grid>
                <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                  <Paper
                    sx={{
                      p: 2,
                      textAlign: 'center',
                      cursor: 'pointer',
                      borderRadius: 2,
                      border: '1px solid #e0e0e0',
                      '&:hover': {
                        backgroundColor: '#f5f5f5',
                        borderColor: '#7b1fa2',
                      },
                    }}
                  >
                    <TrendingUpIcon sx={{ fontSize: 32, color: '#7b1fa2', mb: 1 }} />
                    <Typography variant="body2" fontWeight={500}>
                      Run Web Mining
                    </Typography>
                  </Paper>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};

export default AdminDashboard;