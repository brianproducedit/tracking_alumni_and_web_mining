import React from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  LinearProgress,
  Chip,
  Avatar,
  IconButton,
  Tooltip,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Collapse,
} from '@mui/material';
import {
  ExpandMore as ExpandMoreIcon,
  CheckCircle as CheckCircleIcon,
  Schedule as ScheduleIcon,
  Search as SearchIcon,
  Error as ErrorIcon,
  Close as CloseIcon,
} from '@mui/icons-material';
import { useSocket } from '../../contexts/SocketContext';
import type { MiningProgress } from '../../contexts/SocketContext';

interface MiningProgressTrackerProps {
  compact?: boolean;
  showOnlyActive?: boolean;
  maxVisible?: number;
}

const MiningProgressTracker: React.FC<MiningProgressTrackerProps> = ({
  compact = false,
  showOnlyActive = false,
  maxVisible = 5
}) => {
  const { miningProgress, removeMiningProgress } = useSocket();
  const [expandedItems, setExpandedItems] = React.useState<Set<string>>(new Set());

  const filteredProgress = showOnlyActive 
    ? miningProgress.filter(p => p.status === 'in-progress' || p.status === 'initiated')
    : miningProgress;

  const visibleProgress = filteredProgress.slice(0, maxVisible);

  const toggleExpanded = (alumniId: string) => {
    const newExpanded = new Set(expandedItems);
    if (newExpanded.has(alumniId)) {
      newExpanded.delete(alumniId);
    } else {
      newExpanded.add(alumniId);
    }
    setExpandedItems(newExpanded);
  };

  const getStatusColor = (status: MiningProgress['status']) => {
    switch (status) {
      case 'initiated': return 'info';
      case 'in-progress': return 'warning';
      case 'completed': return 'success';
      case 'failed': return 'error';
      default: return 'default';
    }
  };

  const getStatusIcon = (status: MiningProgress['status']) => {
    switch (status) {
      case 'initiated': return <ScheduleIcon />;
      case 'in-progress': return <SearchIcon />;
      case 'completed': return <CheckCircleIcon />;
      case 'failed': return <ErrorIcon />;
      default: return <ScheduleIcon />;
    }
  };

  const formatTimeElapsed = (startedAt: Date, completedAt?: Date) => {
    const endTime = completedAt || new Date();
    const elapsed = Math.floor((endTime.getTime() - startedAt.getTime()) / 1000);
    
    if (elapsed < 60) return `${elapsed}s`;
    if (elapsed < 3600) return `${Math.floor(elapsed / 60)}m ${elapsed % 60}s`;
    return `${Math.floor(elapsed / 3600)}h ${Math.floor((elapsed % 3600) / 60)}m`;
  };

  if (visibleProgress.length === 0) {
    return null;
  }

  return (
    <Box>
      <Typography variant="h6" gutterBottom>
        Mining Progress {showOnlyActive && '(Active)'}
      </Typography>
      
      {visibleProgress.map((progress) => (
        <Card key={progress.alumniId} sx={{ mb: 2 }} variant="outlined">
          <CardContent sx={{ p: compact ? 2 : 3 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Avatar sx={{ width: 32, height: 32 }}>
                  {progress.alumniName 
                    ? progress.alumniName.split(' ').map(n => n[0]).join('')
                    : progress.alumniId.slice(-2)
                  }
                </Avatar>
                <Box>
                  <Typography variant="body1" fontWeight="medium">
                    {progress.alumniName || `Alumni ${progress.alumniId}`}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    ID: {progress.alumniId}
                  </Typography>
                </Box>
              </Box>
              
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Chip 
                  label={progress.status}
                  color={getStatusColor(progress.status) as any}
                  size="small"
                  icon={getStatusIcon(progress.status)}
                />
                {progress.status === 'completed' || progress.status === 'failed' ? (
                  <Tooltip title="Remove from list">
                    <IconButton 
                      size="small" 
                      onClick={() => removeMiningProgress(progress.alumniId)}
                    >
                      <CloseIcon />
                    </IconButton>
                  </Tooltip>
                ) : null}
              </Box>
            </Box>

            {/* Progress Bar */}
            <Box sx={{ mb: 2 }}>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Progress: {progress.completedSources.length}/{progress.totalSources} sources
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {progress.progress}%
                </Typography>
              </Box>
              <LinearProgress 
                variant="determinate" 
                value={progress.progress} 
                color={getStatusColor(progress.status) as any}
                sx={{ height: 8, borderRadius: 4 }}
              />
            </Box>

            {/* Current Status */}
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
              <Typography variant="body2">
                {progress.status === 'in-progress' && progress.currentSource && (
                  <>Mining: <strong>{progress.currentSource.replace('_', ' ')}</strong></>
                )}
                {progress.status === 'completed' && (
                  <>Found <strong>{progress.resultsFound}</strong> results</>
                )}
                {progress.status === 'failed' && progress.error && (
                  <span style={{ color: 'error.main' }}>Error: {progress.error}</span>
                )}
                {progress.status === 'initiated' && (
                  <>Preparing to start mining...</>
                )}
              </Typography>
              
              <Typography variant="caption" color="text.secondary">
                {formatTimeElapsed(progress.startedAt, progress.completedAt)}
                {progress.estimatedCompletion && progress.status === 'in-progress' && (
                  <> • ETA: {progress.estimatedCompletion}</>
                )}
              </Typography>
            </Box>

            {/* Expandable Source Details */}
            {!compact && (
              <>
                <IconButton
                  size="small"
                  onClick={() => toggleExpanded(progress.alumniId)}
                  sx={{ 
                    transform: expandedItems.has(progress.alumniId) ? 'rotate(180deg)' : 'rotate(0deg)',
                    transition: 'transform 0.2s'
                  }}
                >
                  <ExpandMoreIcon />
                </IconButton>
                
                <Collapse in={expandedItems.has(progress.alumniId)}>
                  <List dense>
                    {progress.completedSources.map((source) => (
                      <ListItem key={source}>
                        <ListItemIcon>
                          <CheckCircleIcon color="success" fontSize="small" />
                        </ListItemIcon>
                        <ListItemText 
                          primary={source.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                          secondary="Completed"
                        />
                      </ListItem>
                    ))}
                    
                    {progress.currentSource && (
                      <ListItem>
                        <ListItemIcon>
                          <SearchIcon color="warning" fontSize="small" />
                        </ListItemIcon>
                        <ListItemText 
                          primary={progress.currentSource.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                          secondary="In Progress"
                        />
                      </ListItem>
                    )}
                  </List>
                </Collapse>
              </>
            )}
          </CardContent>
        </Card>
      ))}
      
      {filteredProgress.length > maxVisible && (
        <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
          Showing {maxVisible} of {filteredProgress.length} mining operations
        </Typography>
      )}
    </Box>
  );
};

export default MiningProgressTracker;