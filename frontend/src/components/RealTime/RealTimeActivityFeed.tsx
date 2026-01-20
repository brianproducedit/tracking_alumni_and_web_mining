import React, { useEffect, useState } from 'react';
import {
  Card,
  CardHeader,
  CardContent,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Avatar,
  Typography,
  Box,
  Chip,
  Divider,
} from '@mui/material';
import {
  People as PeopleIcon,
  DirectionsCar as CarIcon,
  Search as SearchIcon,
  EventNote as EventIcon,
  Computer as SystemIcon,
} from '@mui/icons-material';
import { useSocket } from '../../contexts/SocketContext';

interface ActivityFeedProps {
  maxItems?: number;
  showHeader?: boolean;
  height?: number;
}

const RealTimeActivityFeed: React.FC<ActivityFeedProps> = ({ 
  maxItems = 10, 
  showHeader = true,
  height = 400 
}) => {
  const { notifications, connected } = useSocket();
  const [activities, setActivities] = useState<any[]>([]);

  useEffect(() => {
    // Convert notifications to activities
    const recentActivities = notifications
      .slice(0, maxItems)
      .map(notification => ({
        id: notification.id,
        type: notification.type,
        title: notification.title,
        description: notification.message,
        timestamp: notification.timestamp,
        priority: notification.priority,
      }));
    
    setActivities(recentActivities);
  }, [notifications, maxItems]);

  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'alumni': return <PeopleIcon />;
      case 'fleet': return <CarIcon />;
      case 'mining': return <SearchIcon />;
      case 'event': return <EventIcon />;
      case 'system': return <SystemIcon />;
      default: return <SystemIcon />;
    }
  };

  const getActivityColor = (type: string) => {
    switch (type) {
      case 'alumni': return 'primary.main';
      case 'fleet': return 'success.main';
      case 'mining': return 'info.main';
      case 'event': return 'warning.main';
      case 'system': return 'secondary.main';
      default: return 'grey.500';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'critical': return 'error';
      case 'high': return 'warning';
      case 'medium': return 'info';
      case 'low': return 'default';
      default: return 'default';
    }
  };

  return (
    <Card>
      {showHeader && (
        <CardHeader 
          title="Real-time Activity Feed"
          action={
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box
                sx={{
                  width: 8,
                  height: 8,
                  borderRadius: '50%',
                  backgroundColor: connected ? 'success.main' : 'error.main',
                  animation: connected ? 'pulse 2s infinite' : 'none',
                  '@keyframes pulse': {
                    '0%': { opacity: 1 },
                    '50%': { opacity: 0.5 },
                    '100%': { opacity: 1 },
                  },
                }}
              />
              <Typography variant="caption" color="text.secondary">
                {connected ? 'Live' : 'Offline'}
              </Typography>
            </Box>
          }
        />
      )}
      <CardContent sx={{ p: 0, height }}>
        {activities.length === 0 ? (
          <Box sx={{ p: 3, textAlign: 'center' }}>
            <SystemIcon sx={{ fontSize: 48, color: 'text.secondary', mb: 1 }} />
            <Typography variant="body2" color="text.secondary">
              No recent activities
            </Typography>
          </Box>
        ) : (
          <List sx={{ height: '100%', overflow: 'auto' }}>
            {activities.map((activity, index) => (
              <React.Fragment key={activity.id}>
                <ListItem sx={{ alignItems: 'flex-start' }}>
                  <ListItemAvatar>
                    <Avatar sx={{ 
                      bgcolor: getActivityColor(activity.type),
                      width: 32,
                      height: 32,
                    }}>
                      {getActivityIcon(activity.type)}
                    </Avatar>
                  </ListItemAvatar>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                        <Typography variant="subtitle2" component="span">
                          {activity.title}
                        </Typography>
                        <Chip
                          label={activity.priority}
                          size="small"
                          color={getPriorityColor(activity.priority) as any}
                          sx={{ height: 16, fontSize: '0.6rem' }}
                        />
                      </Box>
                    }
                    secondary={
                      <Box>
                        <Typography variant="body2" color="text.secondary" gutterBottom>
                          {activity.description}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {new Date(activity.timestamp).toLocaleString()}
                        </Typography>
                      </Box>
                    }
                  />
                </ListItem>
                {index < activities.length - 1 && <Divider variant="inset" component="li" />}
              </React.Fragment>
            ))}
          </List>
        )}
      </CardContent>
    </Card>
  );
};

export default RealTimeActivityFeed;