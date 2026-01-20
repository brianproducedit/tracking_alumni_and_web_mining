import React, { useState } from 'react';
import {
  Card,
  CardContent,
  CardHeader,
  Box,
  Typography,
  Button,
  Chip,
  IconButton,
  Collapse,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  CircularProgress,
  Alert,
} from '@mui/material';
import {
  ExpandMore,
  ExpandLess,
  PlayArrow,
  Refresh,
  Assessment,
  Timeline,
  Settings,
} from '@mui/icons-material';
import { alumniMiningService } from '../../services/alumniMiningService';
import MiningStatusBadge from './MiningStatusBadge';
import type { AlumniMiningDetails, StartMiningRequest } from '../../types/alumni-mining';

interface AlumniMiningSummaryProps {
  miningDetails?: AlumniMiningDetails;
  onRefresh?: () => void;
  onStartMining?: (request: StartMiningRequest) => Promise<void>;
  compact?: boolean;
}

const AlumniMiningSummary: React.FC<AlumniMiningSummaryProps> = ({
  miningDetails,
  onRefresh,
  onStartMining,
  compact = false
}) => {
  const [expanded, setExpanded] = useState(!compact);
  const [loading, setLoading] = useState(false);

  const handleStartMining = async () => {
    if (!onStartMining) return;
    
    setLoading(true);
    try {
      await onStartMining({
        sources: ['google_scholar', 'linkedin', 'researchgate', 'university_directory', 'company_websites'],
        priority: 1
      });
    } catch (error) {
      console.error('Failed to start mining:', error);
    } finally {
      setLoading(false);
    }
  };

  if (!miningDetails) {
    return (
      <Card>
        <CardContent>
          <Box display="flex" justifyContent="center" py={2}>
            <CircularProgress />
          </Box>
        </CardContent>
      </Card>
    );
  }

  const { alumni, recent_activities } = miningDetails;

  return (
    <Card>
      <CardHeader
        title={
          <Box display="flex" alignItems="center" gap={2}>
            <Typography variant="h6">Web Mining Status</Typography>
            <MiningStatusBadge 
              status={alumni.mining_status} 
              summary={alumni.mining_summary}
              size="medium"
            />
          </Box>
        }
        action={
          <Box display="flex" gap={1}>
            {onRefresh && (
              <IconButton onClick={onRefresh} size="small">
                <Refresh />
              </IconButton>
            )}
            {compact && (
              <IconButton 
                onClick={() => setExpanded(!expanded)} 
                size="small"
              >
                {expanded ? <ExpandLess /> : <ExpandMore />}
              </IconButton>
            )}
          </Box>
        }
      />
      
      <Collapse in={expanded}>
        <CardContent>
          {/* Mining Status Overview */}
          <Box 
            display="flex" 
            flexWrap="wrap" 
            gap={2} 
            sx={{ mb: 3 }}
          >
            <Box flex={1} minWidth="150px" textAlign="center">
              <Typography variant="h4" color="primary">
                {alumni.mining_results_count}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Total Results
              </Typography>
            </Box>
            
            <Box flex={1} minWidth="150px" textAlign="center">
              <Typography 
                variant="h4" 
                sx={{ 
                  color: alumniMiningService.getQualityScoreColor(alumni.mining_data_quality_score)
                }}
              >
                {alumni.mining_data_quality_score ? 
                  Math.round(alumni.mining_data_quality_score * 100) : 
                  '-'
                }%
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Quality Score
              </Typography>
            </Box>
            
            <Box flex={1} minWidth="150px" textAlign="center">
              <Typography variant="h4">
                {recent_activities.length}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Mining Sessions
              </Typography>
            </Box>
            
            <Box flex={1} minWidth="150px" textAlign="center">
              <Typography variant="body2" color="text.secondary">
                Last Mined
              </Typography>
              <Typography variant="body2">
                {alumniMiningService.formatTimeAgo(alumni.last_successful_mining)}
              </Typography>
            </Box>
          </Box>

          {/* Action Buttons */}
          <Box display="flex" gap={2} sx={{ mb: 3 }}>
            {alumni.can_be_mined && (
              <Button
                variant="contained"
                startIcon={loading ? <CircularProgress size={16} /> : <PlayArrow />}
                onClick={handleStartMining}
                disabled={loading || alumni.mining_status === 'in_progress'}
              >
                {alumni.mining_status === 'in_progress' ? 'Mining in Progress' : 'Start Mining'}
              </Button>
            )}
            
            <Button
              variant="outlined"
              startIcon={<Assessment />}
              disabled
            >
              View Detailed Results
            </Button>
            
            <Button
              variant="outlined"
              startIcon={<Settings />}
              disabled
            >
              Mining Settings
            </Button>
          </Box>

          {/* Mining Consent & Preferences */}
          {!alumni.mining_consent_granted && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              Mining consent not granted. Mining cannot be performed without explicit consent.
            </Alert>
          )}

          {!alumni.mining_enabled && (
            <Alert severity="info" sx={{ mb: 2 }}>
              Mining is disabled for this alumni. Enable mining in preferences to continue.
            </Alert>
          )}

          {/* Source Summary */}
          {Object.keys(alumni.mining_summary.sources_summary).length > 0 && (
            <Box sx={{ mb: 3 }}>
              <Typography variant="subtitle2" sx={{ mb: 2 }}>
                Mining Sources
              </Typography>
              <Box display="flex" flexWrap="wrap" gap={1}>
                {Object.entries(alumni.mining_summary.sources_summary).map(([source, info]) => (
                  <Chip
                    key={source}
                    icon={<span>{alumniMiningService.getSourceIcon(source)}</span>}
                    label={`${alumniMiningService.getSourceDisplayName(source)} (${info.results_count})`}
                    color={
                      info.status === 'completed' ? 'success' :
                      info.status === 'failed' ? 'error' :
                      'default'
                    }
                    size="small"
                    variant="outlined"
                  />
                ))}
              </Box>
            </Box>
          )}

          {/* Latest Findings */}
          {alumni.mining_summary.latest_findings.length > 0 && (
            <Box sx={{ mb: 3 }}>
              <Typography variant="subtitle2" sx={{ mb: 2 }}>
                Latest Findings
              </Typography>
              <List dense>
                {alumni.mining_summary.latest_findings.slice(0, 3).map((finding, index) => (
                  <ListItem key={index}>
                    <ListItemIcon>
                      <span>{alumniMiningService.getSourceIcon(finding.source)}</span>
                    </ListItemIcon>
                    <ListItemText
                      primary={finding.value}
                      secondary={`${alumniMiningService.getSourceDisplayName(finding.source)} • ${
                        alumniMiningService.formatTimeAgo(finding.found_at)
                      }`}
                    />
                  </ListItem>
                ))}
              </List>
            </Box>
          )}

          {/* Recent Activities */}
          {recent_activities.length > 0 && (
            <Box>
              <Typography variant="subtitle2" sx={{ mb: 2 }}>
                Recent Mining Activities
              </Typography>
              <List dense>
                {recent_activities.slice(0, 3).map((activity) => (
                  <ListItem key={activity.id}>
                    <ListItemIcon>
                      <Timeline />
                    </ListItemIcon>
                    <ListItemText
                      primary={
                        <Box display="flex" alignItems="center" gap={1}>
                          <Typography variant="body2">
                            {activity.sources_requested.length} sources
                          </Typography>
                          <Chip
                            label={activity.status}
                            size="small"
                            color={
                              activity.status === 'completed' ? 'success' :
                              activity.status === 'in_progress' ? 'primary' :
                              activity.status === 'failed' ? 'error' :
                              'default'
                            }
                          />
                        </Box>
                      }
                      secondary={
                        <Box>
                          <Typography variant="caption" display="block">
                            {activity.total_results_found} results found • {
                              alumniMiningService.formatTimeAgo(activity.started_at)
                            }
                          </Typography>
                          <Box display="flex" alignItems="center" gap={1} sx={{ mt: 0.5 }}>
                            <Box sx={{ flexGrow: 1 }}>
                              <Typography variant="caption" color="text.secondary">
                                Progress: {Math.round(activity.progress_percentage)}%
                              </Typography>
                            </Box>
                          </Box>
                        </Box>
                      }
                    />
                  </ListItem>
                ))}
              </List>
            </Box>
          )}
        </CardContent>
      </Collapse>
    </Card>
  );
};

export default AlumniMiningSummary;