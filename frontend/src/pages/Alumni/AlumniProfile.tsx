import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Card,
  CardContent,
  CardHeader,
  IconButton,
  Chip,
  Button,
  Alert,
  Divider,
  Avatar,
  CircularProgress,
  LinearProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Tabs,
  Tab,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Switch,
  FormControlLabel,
} from '@mui/material';
import type { SelectChangeEvent } from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
  Search as SearchIcon,
  School as SchoolIcon,
  Email as EmailIcon,
  Phone as PhoneIcon,
  LocationOn as LocationIcon,
  LinkedIn as LinkedInIcon,
  Settings as SettingsIcon,
  TrendingUp as TrendingUpIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Warning as WarningIcon,
  Schedule as ScheduleIcon,
} from '@mui/icons-material';
import { alumniService, type AlumniWithMining, type MiningActivity, type StartMiningRequest } from '../../services/alumniService';
import { useSocket } from '../../contexts/SocketContext';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`profile-tabpanel-${index}`}
      aria-labelledby={`profile-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

const AlumniProfile: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { subscribe, unsubscribe } = useSocket();
  const [alumniData, setAlumniData] = useState<AlumniWithMining | null>(null);
  const [miningDetails, setMiningDetails] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState(0);
  const [showMiningDialog, setShowMiningDialog] = useState(false);
  const [showPreferencesDialog, setShowPreferencesDialog] = useState(false);
  const [startingMining, setStartingMining] = useState(false);
  const [selectedSources, setSelectedSources] = useState<string[]>([]);
  const [miningPriority, setMiningPriority] = useState(1);
  const [activeMiningActivity, setActiveMiningActivity] = useState<MiningActivity | null>(null);
  const [preferences, setPreferences] = useState({
    mining_enabled: true,
    mining_consent_granted: false,
    preferred_mining_frequency: 'monthly',
    excluded_sources: [] as string[],
    mining_priority: 1,
  });

  const availableSources = [
    { id: 'google_scholar', name: 'Google Scholar', description: 'Academic publications and citations' },
    { id: 'linkedin', name: 'LinkedIn', description: 'Professional profile and connections' },
    { id: 'researchgate', name: 'ResearchGate', description: 'Research papers and academic network' },
    { id: 'university_directory', name: 'University Directory', description: 'Official university records' },
    { id: 'company_websites', name: 'Company Websites', description: 'Employment and company information' },
  ];

  useEffect(() => {
    if (id) {
      loadAlumniDetails();
    }
  }, [id]);

  useEffect(() => {
    if (subscribe && alumniData) {
      // Listen for mining progress updates
      const handleMiningProgress = (data: any) => {
        if (data.alumni_id === alumniData.id) {
          setActiveMiningActivity(data);
        }
      };

      subscribe('mining_progress', handleMiningProgress);
      return () => {
        unsubscribe('mining_progress');
      };
    }
  }, [subscribe, unsubscribe, alumniData]);

  const loadAlumniDetails = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const details = await alumniService.getAlumniMiningDetails(parseInt(id!));
      setAlumniData(details.alumni);
      setMiningDetails(details);
      
      // Set current preferences
      setPreferences({
        mining_enabled: details.alumni.can_be_mined || true,
        mining_consent_granted: details.alumni.can_be_mined || false,
        preferred_mining_frequency: 'monthly', // This would come from the API
        excluded_sources: [],
        mining_priority: 1,
      });

      // Check for active mining activity
      const activeActivity = details.recent_activities.find(
        (activity: MiningActivity) => activity.status === 'in_progress'
      );
      if (activeActivity) {
        setActiveMiningActivity(activeActivity);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load alumni details');
    } finally {
      setLoading(false);
    }
  };

  const handleStartMining = async () => {
    if (!alumniData) return;

    try {
      setStartingMining(true);
      const request: StartMiningRequest = {
        sources: selectedSources.length > 0 ? selectedSources : undefined,
        priority: miningPriority,
      };

      await alumniService.startMiningForAlumni(alumniData.id, request);
      
      setShowMiningDialog(false);
      setSelectedSources([]);
      setMiningPriority(1);
      
      // Show success message with navigation option
      setSuccessMessage(`Web mining initiated for ${alumniData.full_name}`);
      
      // Auto-hide success message after 5 seconds
      setTimeout(() => setSuccessMessage(null), 5000);
      
      // Ask user if they want to navigate to web mining dashboard
      const shouldNavigate = window.confirm(
        `Web mining has been started for ${alumniData.full_name}.\n\n` +
        'Would you like to navigate to the Web Mining dashboard to monitor progress?'
      );
      
      if (shouldNavigate) {
        navigate('/admin/web-mining');
        return;
      }
      
      // Reload alumni details to get updated status
      await loadAlumniDetails();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start mining');
    } finally {
      setStartingMining(false);
    }
  };

  const handleUpdatePreferences = async () => {
    if (!alumniData) return;

    try {
      await alumniService.updateMiningPreferences(alumniData.id, preferences);
      setShowPreferencesDialog(false);
      await loadAlumniDetails();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update preferences');
    }
  };

  const getMiningStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'in_progress': return 'info';
      case 'failed': return 'error';
      case 'pending': return 'warning';
      case 'never_mined': return 'default';
      default: return 'default';
    }
  };

  const getMiningStatusIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircleIcon />;
      case 'in_progress': return <ScheduleIcon />;
      case 'failed': return <ErrorIcon />;
      case 'pending': return <WarningIcon />;
      default: return <SearchIcon />;
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="200px">
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box p={3}>
        <Alert severity="error">{error}</Alert>
        <Button onClick={() => navigate('/admin/alumni')} sx={{ mt: 2 }}>
          Back to Alumni List
        </Button>
      </Box>
    );
  }

  if (!alumniData) {
    return (
      <Box p={3}>
        <Alert severity="warning">Alumni not found</Alert>
        <Button onClick={() => navigate('/admin/alumni')} sx={{ mt: 2 }}>
          Back to Alumni List
        </Button>
      </Box>
    );
  }

  return (
    <Box p={3}>
      {/* Success Message */}
      {successMessage && (
        <Alert 
          severity="success" 
          onClose={() => setSuccessMessage(null)}
          sx={{ mb: 3 }}
        >
          {successMessage}
        </Alert>
      )}

      {/* Header */}
      <Box display="flex" alignItems="center" mb={3}>
        <IconButton onClick={() => navigate('/admin/alumni')} sx={{ mr: 2 }}>
          <ArrowBackIcon />
        </IconButton>
        <Typography variant="h4" component="h1" sx={{ flexGrow: 1 }}>
          Alumni Profile
        </Typography>
        <Button
          variant="outlined"
          startIcon={<SettingsIcon />}
          onClick={() => setShowPreferencesDialog(true)}
          sx={{ mr: 1 }}
        >
          Mining Settings
        </Button>
        {alumniData.can_be_mined && (
          <Button
            variant="contained"
            startIcon={<SearchIcon />}
            onClick={() => setShowMiningDialog(true)}
            disabled={!!activeMiningActivity}
          >
            {activeMiningActivity ? 'Mining in Progress' : 'Start Mining'}
          </Button>
        )}
      </Box>

      {/* Active Mining Progress */}
      {activeMiningActivity && (
        <Card sx={{ mb: 3, bgcolor: 'primary.main', color: 'primary.contrastText' }}>
          <CardContent>
            <Box display="flex" alignItems="center" mb={2}>
              <CircularProgress size={24} sx={{ color: 'primary.contrastText', mr: 2 }} />
              <Typography variant="h6">Mining in Progress</Typography>
              <Chip 
                label={`${activeMiningActivity.progress_percentage.toFixed(1)}%`}
                sx={{ ml: 'auto', bgcolor: 'primary.contrastText', color: 'primary.main' }}
              />
            </Box>
            <LinearProgress 
              variant="determinate" 
              value={activeMiningActivity.progress_percentage}
              sx={{ mb: 2, bgcolor: 'primary.dark', '& .MuiLinearProgress-bar': { bgcolor: 'primary.contrastText' } }}
            />
            <Typography variant="body2">
              {activeMiningActivity.completed_sources} of {activeMiningActivity.total_sources} sources completed
              {activeMiningActivity.estimated_time_remaining && 
                ` • ~${activeMiningActivity.estimated_time_remaining} minutes remaining`
              }
            </Typography>
          </CardContent>
        </Card>
      )}

      {/* Main Content */}
      <Box display="flex" flexDirection={{ xs: 'column', md: 'row' }} gap={3}>
        {/* Left Column - Basic Info */}
        <Box flex="0 0 350px">
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={3}>
                <Avatar sx={{ width: 80, height: 80, mr: 2, bgcolor: 'primary.main' }}>
                  {alumniData.full_name.charAt(0)}
                </Avatar>
                <Box>
                  <Typography variant="h5">{alumniData.full_name}</Typography>
                  <Typography variant="subtitle1" color="textSecondary">
                    {alumniData.current_position || 'Alumni'}
                  </Typography>
                  <Box display="flex" alignItems="center" mt={1}>
                    <Chip
                      icon={getMiningStatusIcon(alumniData.mining_status)}
                      label={alumniData.mining_status.replace('_', ' ').toUpperCase()}
                      color={getMiningStatusColor(alumniData.mining_status) as any}
                      size="small"
                    />
                  </Box>
                </Box>
              </Box>

              <Divider sx={{ mb: 2 }} />

              {/* Contact Information */}
              <Box mb={2}>
                <Typography variant="h6" gutterBottom>Contact Information</Typography>
                {alumniData.email && (
                  <Box display="flex" alignItems="center" mb={1}>
                    <EmailIcon sx={{ mr: 1, color: 'text.secondary' }} />
                    <Typography variant="body2">{alumniData.email}</Typography>
                  </Box>
                )}
                {alumniData.phone && (
                  <Box display="flex" alignItems="center" mb={1}>
                    <PhoneIcon sx={{ mr: 1, color: 'text.secondary' }} />
                    <Typography variant="body2">{alumniData.phone}</Typography>
                  </Box>
                )}
                {alumniData.location && (
                  <Box display="flex" alignItems="center" mb={1}>
                    <LocationIcon sx={{ mr: 1, color: 'text.secondary' }} />
                    <Typography variant="body2">{alumniData.location}</Typography>
                  </Box>
                )}
                {alumniData.linkedin_url && (
                  <Box display="flex" alignItems="center" mb={1}>
                    <LinkedInIcon sx={{ mr: 1, color: 'text.secondary' }} />
                    <Typography variant="body2">LinkedIn Profile</Typography>
                  </Box>
                )}
              </Box>

              <Divider sx={{ mb: 2 }} />

              {/* Academic Information */}
              <Box>
                <Typography variant="h6" gutterBottom>Academic Information</Typography>
                <Box display="flex" alignItems="center" mb={1}>
                  <SchoolIcon sx={{ mr: 1, color: 'text.secondary' }} />
                  <Typography variant="body2">{alumniData.degree}</Typography>
                </Box>
                <Typography variant="body2" color="textSecondary" sx={{ ml: 4 }}>
                  {alumniData.department}
                </Typography>
                <Typography variant="body2" color="textSecondary" sx={{ ml: 4 }}>
                  Class of {alumniData.graduation_year}
                </Typography>
              </Box>
            </CardContent>
          </Card>

          {/* Mining Summary Card */}
          {alumniData.mining_summary && (
            <Card sx={{ mt: 2 }}>
              <CardHeader 
                title="Mining Summary"
                avatar={<TrendingUpIcon />}
              />
              <CardContent>
                <Box display="flex" justifyContent="space-between" mb={2}>
                  <Typography variant="body2">Total Results:</Typography>
                  <Typography variant="body2" fontWeight="bold">
                    {alumniData.mining_summary.results_count}
                  </Typography>
                </Box>
                {alumniData.mining_summary.quality_score && (
                  <Box display="flex" justifyContent="space-between" mb={2}>
                    <Typography variant="body2">Quality Score:</Typography>
                    <Typography variant="body2" fontWeight="bold">
                      {(alumniData.mining_summary.quality_score * 100).toFixed(1)}%
                    </Typography>
                  </Box>
                )}
                {alumniData.mining_summary.last_mined && (
                  <Box display="flex" justifyContent="space-between">
                    <Typography variant="body2">Last Mined:</Typography>
                    <Typography variant="body2">
                      {new Date(alumniData.mining_summary.last_mined).toLocaleDateString()}
                    </Typography>
                  </Box>
                )}
              </CardContent>
            </Card>
          )}
        </Box>

        {/* Right Column - Detailed Information */}
        <Box flex={1}>
          <Card>
            <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
              <Tabs value={activeTab} onChange={(_, newValue) => setActiveTab(newValue)}>
                <Tab label="Mining Results" />
                <Tab label="Mining History" />
                <Tab label="Activity Logs" />
              </Tabs>
            </Box>

            <TabPanel value={activeTab} index={0}>
              {/* Mining Results */}
              <Typography variant="h6" gutterBottom>Latest Mining Results</Typography>
              {alumniData.mining_summary?.latest_findings?.length ? (
                <List>
                  {alumniData.mining_summary.latest_findings.map((finding, index) => (
                    <ListItem key={index}>
                      <ListItemIcon>
                        <CheckCircleIcon color="success" />
                      </ListItemIcon>
                      <ListItemText
                        primary={finding.value}
                        secondary={`Found on ${finding.source} • ${finding.type}`}
                      />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="textSecondary">
                  No mining results available yet.
                </Typography>
              )}
            </TabPanel>

            <TabPanel value={activeTab} index={1}>
              {/* Mining History */}
              <Typography variant="h6" gutterBottom>Mining History</Typography>
              {miningDetails?.recent_activities?.length ? (
                <List>
                  {miningDetails.recent_activities.map((activity: MiningActivity) => (
                    <ListItem key={activity.activity_id}>
                      <ListItemIcon>
                        {getMiningStatusIcon(activity.status)}
                      </ListItemIcon>
                      <ListItemText
                        primary={`Mining Activity - ${activity.status.toUpperCase()}`}
                        secondary={
                          <Box>
                            <Typography variant="body2">
                              {activity.total_sources} sources • {activity.total_results_found} results found
                            </Typography>
                            {activity.started_at && (
                              <Typography variant="caption">
                                Started: {new Date(activity.started_at).toLocaleString()}
                              </Typography>
                            )}
                          </Box>
                        }
                      />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="textSecondary">
                  No mining history available.
                </Typography>
              )}
            </TabPanel>

            <TabPanel value={activeTab} index={2}>
              {/* Activity Logs */}
              <Typography variant="h6" gutterBottom>Mining Logs</Typography>
              {miningDetails?.mining_logs?.length ? (
                <List>
                  {miningDetails.mining_logs.map((log: any) => (
                    <ListItem key={log.id}>
                      <ListItemIcon>
                        {log.success ? <CheckCircleIcon color="success" /> : <ErrorIcon color="error" />}
                      </ListItemIcon>
                      <ListItemText
                        primary={`${log.source_type} - ${log.success ? 'Success' : 'Failed'}`}
                        secondary={
                          <Box>
                            <Typography variant="body2">{log.source_url}</Typography>
                            <Typography variant="caption">
                              {new Date(log.scraping_date).toLocaleString()}
                            </Typography>
                            {log.error_message && (
                              <Typography variant="caption" color="error" display="block">
                                Error: {log.error_message}
                              </Typography>
                            )}
                          </Box>
                        }
                      />
                    </ListItem>
                  ))}
                </List>
              ) : (
                <Typography variant="body2" color="textSecondary">
                  No mining logs available.
                </Typography>
              )}
            </TabPanel>
          </Card>
        </Box>
      </Box>

      {/* Start Mining Dialog */}
      <Dialog open={showMiningDialog} onClose={() => setShowMiningDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Start Mining for {alumniData.full_name}</DialogTitle>
        <DialogContent>
          <Box mb={3}>
            <Typography variant="subtitle1" gutterBottom>Select Sources to Mine:</Typography>
            {availableSources.map((source) => (
              <FormControlLabel
                key={source.id}
                control={
                  <Switch
                    checked={selectedSources.includes(source.id)}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelectedSources([...selectedSources, source.id]);
                      } else {
                        setSelectedSources(selectedSources.filter(s => s !== source.id));
                      }
                    }}
                  />
                }
                label={
                  <Box>
                    <Typography variant="body2">{source.name}</Typography>
                    <Typography variant="caption" color="textSecondary">
                      {source.description}
                    </Typography>
                  </Box>
                }
                sx={{ display: 'block', mb: 1 }}
              />
            ))}
          </Box>
          
          <FormControl fullWidth>
            <InputLabel>Priority Level</InputLabel>
            <Select
              value={miningPriority}
              onChange={(e: SelectChangeEvent<number>) => setMiningPriority(e.target.value as number)}
            >
              <MenuItem value={1}>Normal (1)</MenuItem>
              <MenuItem value={2}>Medium (2)</MenuItem>
              <MenuItem value={3}>High (3)</MenuItem>
              <MenuItem value={4}>Very High (4)</MenuItem>
              <MenuItem value={5}>Critical (5)</MenuItem>
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowMiningDialog(false)}>Cancel</Button>
          <Button 
            onClick={handleStartMining} 
            variant="contained"
            disabled={startingMining}
          >
            {startingMining ? 'Starting...' : 'Start Mining'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Mining Preferences Dialog */}
      <Dialog open={showPreferencesDialog} onClose={() => setShowPreferencesDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Mining Preferences</DialogTitle>
        <DialogContent>
          <Box display="flex" flexDirection="column" gap={2} pt={1}>
            <FormControlLabel
              control={
                <Switch
                  checked={preferences.mining_enabled}
                  onChange={(e) => setPreferences({ ...preferences, mining_enabled: e.target.checked })}
                />
              }
              label="Enable Mining"
            />
            
            <FormControlLabel
              control={
                <Switch
                  checked={preferences.mining_consent_granted}
                  onChange={(e) => setPreferences({ ...preferences, mining_consent_granted: e.target.checked })}
                />
              }
              label="Data Mining Consent"
            />

            <FormControl fullWidth>
              <InputLabel>Mining Frequency</InputLabel>
              <Select
                value={preferences.preferred_mining_frequency}
                onChange={(e) => setPreferences({ ...preferences, preferred_mining_frequency: e.target.value })}
              >
                <MenuItem value="never">Never</MenuItem>
                <MenuItem value="weekly">Weekly</MenuItem>
                <MenuItem value="monthly">Monthly</MenuItem>
                <MenuItem value="quarterly">Quarterly</MenuItem>
              </Select>
            </FormControl>

            <FormControl fullWidth>
              <InputLabel>Default Priority</InputLabel>
              <Select
                value={preferences.mining_priority}
                onChange={(e: SelectChangeEvent<number>) => setPreferences({ ...preferences, mining_priority: e.target.value as number })}
              >
                <MenuItem value={1}>Normal (1)</MenuItem>
                <MenuItem value={2}>Medium (2)</MenuItem>
                <MenuItem value={3}>High (3)</MenuItem>
                <MenuItem value={4}>Very High (4)</MenuItem>
                <MenuItem value={5}>Critical (5)</MenuItem>
              </Select>
            </FormControl>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowPreferencesDialog(false)}>Cancel</Button>
          <Button onClick={handleUpdatePreferences} variant="contained">
            Save Preferences
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default AlumniProfile;