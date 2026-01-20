import React from 'react';
import {
  Chip,
  Tooltip,
  Box,
  Typography,
  CircularProgress,
  LinearProgress,
} from '@mui/material';
import {
  CheckCircle,
  Error,
  Schedule,
  HourglassEmpty,
  Block,
} from '@mui/icons-material';
import { alumniMiningService } from '../../services/alumniMiningService';
import type { MiningSummary } from '../../types/alumni-mining';

interface MiningStatusBadgeProps {
  status: string;
  summary?: MiningSummary;
  showProgress?: boolean;
  size?: 'small' | 'medium';
}

const MiningStatusBadge: React.FC<MiningStatusBadgeProps> = ({
  status,
  summary,
  showProgress = false,
  size = 'medium'
}) => {
  const getStatusIcon = () => {
    switch (status) {
      case 'completed':
        return <CheckCircle />;
      case 'in_progress':
        return <CircularProgress size={16} />;
      case 'failed':
        return <Error />;
      case 'pending':
        return <Schedule />;
      case 'never_mined':
        return <HourglassEmpty />;
      default:
        return <Block />;
    }
  };

  const getProgressInfo = () => {
    if (!summary || !showProgress) return null;

    const sourcesCompleted = Object.values(summary.sources_summary).filter(
      source => source.status === 'completed'
    ).length;
    const totalSources = Object.keys(summary.sources_summary).length;
    
    if (totalSources === 0) return null;

    const progressPercentage = (sourcesCompleted / totalSources) * 100;

    return (
      <Box sx={{ mt: 1, minWidth: 120 }}>
        <Typography variant="caption" color="text.secondary">
          Progress: {sourcesCompleted}/{totalSources} sources
        </Typography>
        <LinearProgress 
          variant="determinate" 
          value={progressPercentage} 
          sx={{ mt: 0.5, height: 4, borderRadius: 2 }}
        />
      </Box>
    );
  };

  const getTooltipContent = () => {
    if (!summary) {
      return alumniMiningService.getMiningStatusLabel(status);
    }

    return (
      <Box>
        <Typography variant="subtitle2" sx={{ mb: 1 }}>
          Mining Status: {alumniMiningService.getMiningStatusLabel(status)}
        </Typography>
        
        {summary.results_count > 0 && (
          <Typography variant="body2" sx={{ mb: 1 }}>
            Results Found: {summary.results_count}
          </Typography>
        )}
        
        {summary.quality_score !== null && (
          <Typography variant="body2" sx={{ mb: 1 }}>
            Data Quality: {alumniMiningService.getQualityScoreLabel(summary.quality_score)} 
            ({Math.round(summary.quality_score * 100)}%)
          </Typography>
        )}
        
        {summary.last_mined && (
          <Typography variant="body2" sx={{ mb: 1 }}>
            Last Mined: {alumniMiningService.formatTimeAgo(summary.last_mined)}
          </Typography>
        )}

        {Object.keys(summary.sources_summary).length > 0 && (
          <Box>
            <Typography variant="body2" sx={{ mb: 0.5, fontWeight: 'bold' }}>
              Sources:
            </Typography>
            {Object.entries(summary.sources_summary).map(([source, info]) => (
              <Typography key={source} variant="caption" display="block" sx={{ ml: 1 }}>
                {alumniMiningService.getSourceIcon(source)} {alumniMiningService.getSourceDisplayName(source)}: {info.status}
                {info.results_count > 0 && ` (${info.results_count} results)`}
              </Typography>
            ))}
          </Box>
        )}
      </Box>
    );
  };

  return (
    <Tooltip title={getTooltipContent()} arrow placement="top">
      <Box>
        <Chip
          icon={getStatusIcon()}
          label={alumniMiningService.getMiningStatusLabel(status)}
          color={
            status === 'completed' ? 'success' :
            status === 'in_progress' ? 'primary' :
            status === 'failed' ? 'error' :
            status === 'pending' ? 'warning' :
            'default'
          }
          size={size}
          variant={status === 'never_mined' ? 'outlined' : 'filled'}
          sx={{
            backgroundColor: status !== 'never_mined' ? 
              alumniMiningService.getMiningStatusColor(status) : 
              'transparent'
          }}
        />
        {getProgressInfo()}
      </Box>
    </Tooltip>
  );
};

export default MiningStatusBadge;