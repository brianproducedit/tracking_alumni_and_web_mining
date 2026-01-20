import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  CardHeader,
  IconButton,
  Tooltip,
  Chip,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Avatar,
} from '@mui/material';
import {
  Search,
  Analytics,
  Web,
  Refresh as RefreshIcon,
  TrendingUp as TrendingUpIcon,
  Work as WorkIcon,
} from '@mui/icons-material';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { webMiningService } from '../../services/webMiningService';
import { alumniService } from '../../services/alumniService';
import { useSocket } from '../../contexts/SocketContext';
import MiningProgressTracker from '../../components/RealTime/MiningProgressTracker';
import MiningResultsModal from '../../components/WebMining/MiningResultsModal';

const WebMining: React.FC = () => {
  const [timeRange, setTimeRange] = useState('7d');
  const [refreshing, setRefreshing] = useState(false);
  const [lastUpdate, setLastUpdate] = useState(new Date());
  const { updateMiningProgress, addNotification } = useSocket();
  
  // Modal state
  const [resultsModalOpen, setResultsModalOpen] = useState(false);
  const [selectedAlumniId, setSelectedAlumniId] = useState<string>('');
  const [selectedAlumniName, setSelectedAlumniName] = useState<string>('');
  
  // Real backend data state
  const [statistics, setStatistics] = useState<any>(null);
  const [platformData, setPlatformData] = useState<any[]>([]);
  const [recentActivities, setRecentActivities] = useState<any[]>([]);
  
  // Mock data for charts (until backend provides these endpoints)
  const monthlyTrends = [
    { month: 'Jan', alumni: 45, profiles: 38, employment: 28 },
    { month: 'Feb', alumni: 52, profiles: 45, employment: 34 },
    { month: 'Mar', alumni: 48, profiles: 42, employment: 31 },
    { month: 'Apr', alumni: 61, profiles: 55, employment: 41 },
    { month: 'May', alumni: 58, profiles: 51, employment: 38 },
    { month: 'Jun', alumni: 67, profiles: 61, employment: 45 },
  ];

  const locationData = [
    { location: 'Manila', count: 234, percentage: 35.2 },
    { location: 'Cebu', count: 156, percentage: 23.5 },
    { location: 'Davao', count: 89, percentage: 13.4 },
    { location: 'Iloilo', count: 67, percentage: 10.1 },
    { location: 'Baguio', count: 45, percentage: 6.8 },
    { location: 'Others', count: 73, percentage: 11.0 },
  ];

  const industryData = [
    { industry: 'Technology', count: 145, color: '#8884d8' },
    { industry: 'Finance', count: 98, color: '#82ca9d' },
    { industry: 'Healthcare', count: 76, color: '#ffc658' },
    { industry: 'Education', count: 54, color: '#ff7300' },
    { industry: 'Government', count: 43, color: '#00ff00' },
    { industry: 'Others', count: 89, color: '#ff0000' },
  ];

  // Load data from backend
  const loadData = async () => {
    try {
      // Fetch statistics, sources status, and activities in parallel
      const [statsResponse, sourcesResponse, activitiesResponse, alumniMiningResponse] = await Promise.all([
        webMiningService.getStatistics(),
        webMiningService.getSourcesStatus(),
        webMiningService.getActivities(10).catch(err => {
          console.warn('Activities endpoint failed:', err);
          return { activities: [] }; // Fallback to empty array
        }),
        alumniService.getAlumniWithMining({ page: 1, per_page: 10 }).catch((err: Error) => {
          console.warn('Alumni mining data failed:', err);
          return { alumni: [] };
        })
      ]);
      
      setStatistics(statsResponse);
      
      // Combine activities from both sources
      const webMiningActivities = activitiesResponse?.activities || [];
      const alumniMiningActivities = (alumniMiningResponse?.alumni || []).map((alumni: any) => ({
        id: `alumni-${alumni.id}`,
        alumni_id: alumni.student_id,
        alumni_name: alumni.full_name,
        source: 'Alumni Mining',
        status: alumni.mining_status || 'pending',
        created_at: alumni.updated_at || alumni.created_at,
        results_found: 0, // Would be populated from mining results
      }));
      
      // Combine and sort by creation date
      const combinedActivities = [...webMiningActivities, ...alumniMiningActivities]
        .sort((a, b) => new Date(b.created_at || b.created_at).getTime() - new Date(a.created_at || a.created_at).getTime())
        .slice(0, 10); // Take only the 10 most recent
      
      setRecentActivities(combinedActivities);
      
      // Transform sources data for charts
      if (sourcesResponse?.sources) {
        const platformChartData = Object.entries(sourcesResponse.sources).map(([name]: [string, any]) => {
          // Calculate actual success rate based on statistics
          const sourceStats = statsResponse?.sources_breakdown?.[name] || {};
          const totalAttempts = sourceStats.total_attempts || 0;
          const successfulAttempts = sourceStats.successful_attempts || 0;
          const actualSuccessRate = totalAttempts > 0 ? (successfulAttempts / totalAttempts) * 100 : 0;
          
          return {
            name: name.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()),
            searches: totalAttempts,
            found: successfulAttempts,
            success: Math.round(actualSuccessRate),
            color: getSourceColor(name)
          };
        });
        setPlatformData(platformChartData);
      }
      
      setLastUpdate(new Date());
    } catch (err) {
      console.error('Failed to load web mining data:', err);
      // Set fallback empty data to prevent undefined errors
      setRecentActivities([]);
      setPlatformData([]);
    }
  };

  const getSourceColor = (source: string) => {
    const colors: { [key: string]: string } = {
      'google_scholar': '#4285F4',
      'linkedin': '#0077B5',
      'researchgate': '#00D4AA',
      'university_directory': '#FF6B6B',
      'company_websites': '#4ECDC4'
    };
    return colors[source] || '#8884d8';
  };

  const handleViewDetails = async (alumniId: string) => {
    try {
      // Get alumni name from activities if available
      const activity = recentActivities.find(a => a.alumni_id === alumniId);
      const alumniName = activity?.alumni_name || `Alumni ${alumniId}`;
      
      setSelectedAlumniId(alumniId);
      setSelectedAlumniName(alumniName);
      setResultsModalOpen(true);
    } catch (error) {
      console.error('Failed to open mining details:', error);
      addNotification({
        type: 'mining',
        title: 'Error',
        message: `Unable to load mining details for Alumni ${alumniId}`,
        priority: 'high'
      });
    }
  };

  const handleStartMining = async () => {
    try {
      setRefreshing(true);
      const testAlumniId = 'WM2025001'; // For demo purposes
      const testAlumniName = 'John Doe'; // Mock name
      
      // Add initial progress to tracker
      updateMiningProgress({
        alumniId: testAlumniId,
        alumniName: testAlumniName,
        status: 'initiated',
        progress: 0,
        completedSources: [],
        totalSources: 5, // Google Scholar, LinkedIn, ResearchGate, University Directory, Company Websites
        resultsFound: 0,
        estimatedCompletion: '5-10 minutes',
        startedAt: new Date()
      });

      const result = await webMiningService.searchAlumni(testAlumniId);
      
      if (result.success) {
        // Update progress to in-progress
        updateMiningProgress({
          alumniId: testAlumniId,
          alumniName: testAlumniName,
          status: 'in-progress',
          progress: 20,
          currentSource: 'google_scholar',
          completedSources: [],
          totalSources: 5,
          resultsFound: 0,
          estimatedCompletion: result.data.estimated_completion,
          startedAt: new Date()
        });

        // Add notification
        addNotification({
          type: 'mining',
          title: 'Mining Started',
          message: `Web mining initiated for ${testAlumniName}`,
          priority: 'medium',
          data: { alumniId: testAlumniId }
        });

        // Simulate progress updates (in real implementation, this would come from WebSocket)
        simulateMiningProgress(testAlumniId, testAlumniName);
        
        // Refresh data after a short delay to show the new mining activity
        setTimeout(() => {
          loadData();
        }, 2000);
      }
    } catch (error) {
      console.error('Failed to start mining:', error);
      addNotification({
        type: 'mining',
        title: 'Mining Failed',
        message: 'Failed to start mining operation. Please try again.',
        priority: 'high'
      });
    } finally {
      setRefreshing(false);
    }
  };

  // Simulate mining progress (in real implementation, this would come from WebSocket)
  const simulateMiningProgress = (alumniId: string, alumniName: string) => {
    const sources = ['google_scholar', 'linkedin', 'researchgate', 'university_directory', 'company_websites'];
    let currentIndex = 0;
    let completedSources: string[] = [];
    let totalResults = 0;

    const progressInterval = setInterval(() => {
      if (currentIndex < sources.length) {
        const currentSource = sources[currentIndex];
        const sourceResults = Math.floor(Math.random() * 8) + 2; // 2-9 results per source
        
        // Complete current source
        completedSources.push(currentSource);
        totalResults += sourceResults;
        currentIndex++;

        const progress = Math.round((currentIndex / sources.length) * 100);
        const nextSource = currentIndex < sources.length ? sources[currentIndex] : undefined;

        updateMiningProgress({
          alumniId,
          alumniName,
          status: currentIndex < sources.length ? 'in-progress' : 'completed',
          progress,
          currentSource: nextSource,
          completedSources: [...completedSources],
          totalSources: sources.length,
          resultsFound: totalResults,
          estimatedCompletion: currentIndex < sources.length ? `${(sources.length - currentIndex) * 2} minutes` : undefined,
          startedAt: new Date(Date.now() - currentIndex * 30000), // Simulate started time
          completedAt: currentIndex >= sources.length ? new Date() : undefined
        });

        if (currentIndex >= sources.length) {
          clearInterval(progressInterval);
          
          // Add completion notification
          addNotification({
            type: 'mining',
            title: 'Mining Completed',
            message: `Found ${totalResults} results for ${alumniName}`,
            priority: 'medium',
            data: { alumniId, resultsFound: totalResults }
          });

          // Refresh activities to show completion
          setTimeout(loadData, 1000);
        }
      }
    }, 3000); // Update every 3 seconds for demo
  };

  useEffect(() => {
    loadData();
  }, [timeRange]);

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadData();
    setRefreshing(false);
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 3 }}>
        <Typography variant="h4" component="h1" fontWeight="bold">
          Web Mining Dashboard
        </Typography>
        
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
          <Button 
            variant="contained" 
            startIcon={<Search />}
            onClick={handleStartMining}
            disabled={refreshing}
          >
            Start Mining
          </Button>
          
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <InputLabel>Time Range</InputLabel>
            <Select
              value={timeRange}
              label="Time Range"
              onChange={(e) => setTimeRange(e.target.value)}
            >
              <MenuItem value="24h">Last 24 Hours</MenuItem>
              <MenuItem value="7d">Last 7 Days</MenuItem>
              <MenuItem value="30d">Last 30 Days</MenuItem>
              <MenuItem value="90d">Last 90 Days</MenuItem>
            </Select>
          </FormControl>
          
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

      {/* Real-time Mining Progress Tracker */}
      <Box sx={{ mb: 3 }}>
        <MiningProgressTracker showOnlyActive={true} maxVisible={3} compact={true} />
      </Box>

      {/* Summary Statistics */}
      <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minWidth(250px, 1fr))', gap: 2, mb: 3 }}>
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Search sx={{ color: 'primary.main', fontSize: 32 }} />
              <Box>
                <Typography variant="h5" fontWeight="bold">
                  {statistics?.total_attempts || 0}
                </Typography>
                <Typography variant="body2" color="text.secondary">Total Searches</Typography>
              </Box>
            </Box>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <Analytics sx={{ color: 'success.main', fontSize: 32 }} />
              <Box>
                <Typography variant="h5" fontWeight="bold">
                  {statistics?.successful_attempts || 0}
                </Typography>
                <Typography variant="body2" color="text.secondary">Successful Searches</Typography>
              </Box>
            </Box>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <TrendingUpIcon sx={{ color: 'warning.main', fontSize: 32 }} />
              <Box>
                <Typography variant="h5" fontWeight="bold">
                  {statistics?.total_attempts > 0 
                    ? `${((statistics.successful_attempts / statistics.total_attempts) * 100).toFixed(1)}%`
                    : '0%'
                  }
                </Typography>
                <Typography variant="body2" color="text.secondary">Success Rate</Typography>
              </Box>
            </Box>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <WorkIcon sx={{ color: 'info.main', fontSize: 32 }} />
              <Box>
                <Typography variant="h5" fontWeight="bold">423</Typography>
                <Typography variant="body2" color="text.secondary">Employment Data</Typography>
              </Box>
            </Box>
          </CardContent>
        </Card>
      </Box>

      {/* Charts Row 1 */}
      <Box sx={{ display: 'flex', gap: 3, mb: 3, flexWrap: 'wrap' }}>
        {/* Platform Performance */}
        <Card sx={{ flex: 1, minWidth: 400 }}>
          <CardHeader title="Platform Performance" />
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={platformData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <RechartsTooltip />
                <Legend />
                <Bar dataKey="searches" fill="#8884d8" name="Searches" />
                <Bar dataKey="found" fill="#82ca9d" name="Found" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Monthly Trends */}
        <Card sx={{ flex: 1, minWidth: 400 }}>
          <CardHeader title="Monthly Discovery Trends" />
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={monthlyTrends}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="month" />
                <YAxis />
                <RechartsTooltip />
                <Legend />
                <Line type="monotone" dataKey="alumni" stroke="#8884d8" strokeWidth={2} name="Alumni Found" />
                <Line type="monotone" dataKey="profiles" stroke="#82ca9d" strokeWidth={2} name="Profiles Created" />
                <Line type="monotone" dataKey="employment" stroke="#ffc658" strokeWidth={2} name="Employment Data" />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </Box>

      {/* Charts Row 2 */}
      <Box sx={{ display: 'flex', gap: 3, mb: 3, flexWrap: 'wrap' }}>
        {/* Geographic Distribution */}
        <Card sx={{ flex: 1, minWidth: 300 }}>
          <CardHeader title="Geographic Distribution" />
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={locationData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={(entry) => `${entry.location} (${entry.percentage}%)`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="count"
                >
                  {locationData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={`hsl(${index * 60}, 70%, 50%)`} />
                  ))}
                </Pie>
                <RechartsTooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Industry Distribution */}
        <Card sx={{ flex: 1, minWidth: 300 }}>
          <CardHeader title="Industry Distribution" />
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={industryData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="count"
                >
                  {industryData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <RechartsTooltip />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </Box>

      {/* Recent Findings Table */}
      <Card>
        <CardHeader 
          title="Recent Mining Activities" 
          action={
            <Button variant="outlined" size="small">
              View All
            </Button>
          }
        />
        <CardContent sx={{ p: 0 }}>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Alumni ID</TableCell>
                  <TableCell>Name</TableCell>
                  <TableCell>Source</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Results Found</TableCell>
                  <TableCell>Mining Date</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {(recentActivities || []).map((activity) => (
                  <TableRow key={activity.id} hover>
                    <TableCell>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                        <Avatar sx={{ width: 32, height: 32 }}>
                          {activity.alumni_name ? activity.alumni_name.split(' ').map((n: string) => n[0]).join('') : activity.alumni_id.slice(-2)}
                        </Avatar>
                        <Typography variant="body2" fontWeight="medium">
                          {activity.alumni_id}
                        </Typography>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" fontWeight="medium">
                        {activity.alumni_name || 'Unknown Alumni'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip 
                        label={activity.source}
                        size="small"
                        variant="outlined"
                        sx={{ 
                          bgcolor: getSourceColor(activity.source) + '20',
                          borderColor: getSourceColor(activity.source),
                          color: getSourceColor(activity.source)
                        }}
                      />
                    </TableCell>
                    <TableCell>
                      <Chip 
                        label={activity.status}
                        size="small"
                        color={activity.status === 'success' ? 'success' : 'error'}
                        variant={activity.status === 'success' ? 'filled' : 'outlined'}
                      />
                    </TableCell>
                    <TableCell>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <TrendingUpIcon sx={{ fontSize: 16, color: 'text.secondary' }} />
                        <Typography variant="body2">
                          {activity.results_count || 0} items
                        </Typography>
                      </Box>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" color="text.secondary">
                        {activity.timestamp ? new Date(activity.timestamp).toLocaleString() : 'Unknown'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Tooltip title="View Detailed Results">
                        <IconButton 
                          size="small"
                          onClick={() => handleViewDetails(activity.alumni_id)}
                          color="primary"
                        >
                          <Analytics />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                ))}
                {(!recentActivities || recentActivities.length === 0) && (
                  <TableRow>
                    <TableCell colSpan={7} align="center">
                      <Typography variant="body2" color="text.secondary">
                        No recent mining activities found
                      </Typography>
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </TableContainer>
        </CardContent>
      </Card>

      {/* Mining Progress & Success Rates */}
      <Box sx={{ mt: 3, display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minMax(300px, 1fr))', gap: 2 }}>
        <Card>
          <CardHeader title="Source Performance" />
          <CardContent>
            <Box sx={{ height: 300 }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={platformData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis />
                  <RechartsTooltip />
                  <Legend />
                  <Bar dataKey="searches" fill="#8884d8" name="Total Searches" />
                  <Bar dataKey="found" fill="#82ca9d" name="Successful Finds" />
                </BarChart>
              </ResponsiveContainer>
            </Box>
          </CardContent>
        </Card>

        <Card>
          <CardHeader title="Mining Success Rate by Source" />
          <CardContent>
            <Box sx={{ height: 300 }}>
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={platformData}
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    fill="#8884d8"
                    dataKey="success"
                    label={({name, success}) => `${name}: ${success}%`}
                  >
                    {platformData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <RechartsTooltip />
                </PieChart>
              </ResponsiveContainer>
            </Box>
          </CardContent>
        </Card>
      </Box>

      {/* Platform Status */}
      <Box sx={{ mt: 3, display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minWidth(200px, 1fr))', gap: 2 }}>
        {platformData.map((platform) => (
          <Card key={platform.name} variant="outlined">
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                <Web sx={{ color: platform.color }} />
                <Typography variant="h6">{platform.name}</Typography>
              </Box>
              <Typography variant="body2" color="text.secondary" gutterBottom>
                Success Rate: {platform.success}%
              </Typography>
              <LinearProgress 
                variant="determinate" 
                value={platform.success} 
                sx={{ mb: 1 }}
              />
              <Typography variant="caption" color="text.secondary">
                {platform.found} found / {platform.searches} searched
              </Typography>
            </CardContent>
          </Card>
        ))}
      </Box>
      
      {/* Mining Results Modal */}
      <MiningResultsModal
        open={resultsModalOpen}
        onClose={() => setResultsModalOpen(false)}
        alumniId={selectedAlumniId}
        alumniName={selectedAlumniName}
      />
    </Box>
  );
};

export default WebMining;