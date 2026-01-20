import React from 'react';
import {
  Container,
  Typography,
  Box,
  Card,
  CardContent,
  Divider,
  Alert,
} from '@mui/material';
import { useParams } from 'react-router-dom';
import { useAlumniMining } from '../../hooks/useAlumniMining';
import AlumniMiningSummary from '../../components/Alumni/AlumniMiningSummary';
import MiningStatusBadge from '../../components/Alumni/MiningStatusBadge';
import type { StartMiningRequest } from '../../types/alumni-mining';

const AlumniDetailWithMining: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const alumniId = id ? parseInt(id, 10) : undefined;

  const {
    miningDetails,
    loading,
    error,
    activeActivity,
    refreshMiningData,
    startMining: originalStartMining,
  } = useAlumniMining({
    alumniId,
    autoRefresh: true,
    refreshInterval: 30000
  });

  // Wrapper function to match the expected signature
  const handleStartMining = async (request: StartMiningRequest): Promise<void> => {
    await originalStartMining(request);
  };

  if (loading && !miningDetails) {
    return (
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <Typography>Loading alumni details...</Typography>
      </Container>
    );
  }

  if (error && !miningDetails) {
    return (
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <Alert severity="error">{error}</Alert>
      </Container>
    );
  }

  if (!miningDetails) {
    return (
      <Container maxWidth="lg" sx={{ py: 4 }}>
        <Alert severity="info">Alumni not found or no mining data available.</Alert>
      </Container>
    );
  }

  const { alumni } = miningDetails;

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      {/* Alumni Header */}
      <Box sx={{ mb: 4 }}>
        <Box display="flex" alignItems="center" gap={2} sx={{ mb: 2 }}>
          <Typography variant="h4" component="h1">
            {alumni.full_name}
          </Typography>
          <MiningStatusBadge 
            status={alumni.mining_status} 
            summary={alumni.mining_summary}
          />
        </Box>
        
        <Typography variant="subtitle1" color="text.secondary">
          {alumni.email}
        </Typography>
      </Box>

      <Box display="flex" flexDirection={{ xs: 'column', md: 'row' }} gap={4}>
        {/* Alumni Basic Information */}
        <Box flex={1}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 2 }}>
                Alumni Information
              </Typography>
              
              <Box sx={{ mb: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  Email
                </Typography>
                <Typography variant="body1">
                  {alumni.email}
                </Typography>
              </Box>

              <Divider sx={{ my: 2 }} />

              <Typography variant="subtitle2" sx={{ mb: 2 }}>
                Mining Preferences
              </Typography>
              
              <Box sx={{ mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Mining Enabled: {alumni.mining_enabled ? 'Yes' : 'No'}
                </Typography>
              </Box>
              
              <Box sx={{ mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Consent Granted: {alumni.mining_consent_granted ? 'Yes' : 'No'}
                </Typography>
              </Box>
              
              <Box sx={{ mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Can Be Mined: {alumni.can_be_mined ? 'Yes' : 'No'}
                </Typography>
              </Box>
              
              <Box sx={{ mb: 1 }}>
                <Typography variant="body2" color="text.secondary">
                  Needs Mining: {alumni.needs_mining ? 'Yes' : 'No'}
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Box>

        {/* Mining Summary */}
        <Box flex={1}>
          <AlumniMiningSummary
            miningDetails={miningDetails}
            onRefresh={refreshMiningData}
            onStartMining={handleStartMining}
            compact={false}
          />
        </Box>
      </Box>

      {/* Active Mining Activity Alert */}
      {activeActivity && (
        <Alert 
          severity="info" 
          sx={{ mt: 3 }}
        >
          <Typography variant="subtitle2">
            Mining in Progress
          </Typography>
          <Typography variant="body2">
            Activity {activeActivity.activity_id} is currently {activeActivity.status}. 
            Progress: {Math.round(activeActivity.progress_percentage)}%
          </Typography>
        </Alert>
      )}

      {/* Error Display */}
      {error && (
        <Alert severity="error" sx={{ mt: 3 }}>
          {error}
        </Alert>
      )}
    </Container>
  );
};

export default AlumniDetailWithMining;