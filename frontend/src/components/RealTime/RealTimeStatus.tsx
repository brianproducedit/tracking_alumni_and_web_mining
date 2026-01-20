import React from 'react';
import { Box, Typography, Chip, Tooltip } from '@mui/material';
import { useSocket } from '../../contexts/SocketContext';

interface RealTimeStatusProps {
  showLabel?: boolean;
  size?: 'small' | 'medium' | 'large';
}

const RealTimeStatus: React.FC<RealTimeStatusProps> = ({ showLabel = true, size = 'medium' }) => {
  const { connected } = useSocket();

  const getStatusColor = () => connected ? 'success' : 'error';
  const getStatusText = () => connected ? 'Live' : 'Offline';
  
  const iconSize = size === 'small' ? 6 : size === 'large' ? 12 : 8;

  if (!showLabel) {
    return (
      <Tooltip title={`Real-time: ${getStatusText()}`}>
        <Box
          sx={{
            width: iconSize,
            height: iconSize,
            borderRadius: '50%',
            backgroundColor: `${getStatusColor()}.main`,
            animation: connected ? 'pulse 2s infinite' : 'none',
            '@keyframes pulse': {
              '0%': { opacity: 1 },
              '50%': { opacity: 0.5 },
              '100%': { opacity: 1 },
            },
          }}
        />
      </Tooltip>
    );
  }

  return (
    <Chip
      label={
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Box
            sx={{
              width: iconSize,
              height: iconSize,
              borderRadius: '50%',
              backgroundColor: 'currentColor',
              animation: connected ? 'pulse 2s infinite' : 'none',
              '@keyframes pulse': {
                '0%': { opacity: 1 },
                '50%': { opacity: 0.5 },
                '100%': { opacity: 1 },
              },
            }}
          />
          <Typography variant="caption" component="span">
            {getStatusText()}
          </Typography>
        </Box>
      }
      color={getStatusColor()}
      size={size === 'large' ? 'medium' : 'small'}
      variant="outlined"
    />
  );
};

export default RealTimeStatus;