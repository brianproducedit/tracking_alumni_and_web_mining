import { useState, useEffect } from 'react';
import {
  Card,
  CardContent,
  Typography,
  Box,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  CircularProgress,
  Alert,
  Tabs,
  Tab,
  Paper
} from '@mui/material';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer
} from 'recharts';
import { apiClient } from '../../services/apiClient';

// Simple Grid replacement using Box
const Grid: React.FC<{
  container?: boolean;
  item?: boolean;
  spacing?: number;
  xs?: number;
  sm?: number;
  md?: number;
  sx?: any;
  children: React.ReactNode;
}> = ({ container, item, spacing, xs, sm, md, sx, children }) => {
  if (container) {
    return (
      <Box display="flex" gap={spacing || 2} flexWrap="wrap" sx={sx}>
        {children}
      </Box>
    );
  }
  if (item) {
    const width = md === 8 ? '66%' : md === 6 ? '50%' : md === 4 ? '33%' : md === 3 ? '25%' : 
                 sm === 6 ? '50%' : xs === 12 ? '100%' : 'auto';
    return (
      <Box sx={{ width, minWidth: md === 3 ? 200 : md === 4 ? 250 : md === 6 ? 300 : xs === 12 ? '100%' : 200, ...sx }}>
        {children}
      </Box>
    );
  }
  return <Box sx={sx}>{children}</Box>;
};

interface SystemOverview {
  totals: {
    users: number;
    alumni: number;
    vehicles: number;
    events: number;
  };
  activity: {
    active_users_30d: number;
    recent_actions_7d: number;
    verified_alumni: number;
    scraping_success_rate: number;
  };
  system_health: {
    database_connected: boolean;
    last_updated: string;
  };
}

interface UserActivity {
  period_days: number;
  daily_logins: Array<{ date: string; unique_logins: number }>;
  role_distribution: Array<{ role: string; count: number }>;
  most_active_users: Array<{ username: string; full_name: string; action_count: number }>;
  action_breakdown: Array<{ action: string; count: number }>;
}

interface AlumniAnalytics {
  graduation_years: Array<{ year: number; count: number }>;
  departments: Array<{ department: string; count: number }>;
  geographic_distribution: Array<{ country: string; city: string; count: number }>;
  industries: Array<{ industry: string; count: number }>;
  contact_completeness: {
    total_alumni: number;
    has_email: number;
    has_phone: number;
    has_address: number;
    has_linkedin: number;
    email_percentage: number;
    phone_percentage: number;
    address_percentage: number;
    linkedin_percentage: number;
  };
  recent_additions_30d: number;
}

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8', '#82ca9d'];

const MetricCard: React.FC<{ title: string; value: string | number; subtitle?: string }> = ({
  title,
  value,
  subtitle
}) => (
  <Card>
    <CardContent>
      <Typography variant="h6" component="div" gutterBottom>
        {title}
      </Typography>
      <Typography variant="h4" component="div" color="primary">
        {value}
      </Typography>
      {subtitle && (
        <Typography variant="body2" color="text.secondary">
          {subtitle}
        </Typography>
      )}
    </CardContent>
  </Card>
);

const AnalyticsDashboard: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [timeRange, setTimeRange] = useState(30);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const [systemOverview, setSystemOverview] = useState<SystemOverview | null>(null);
  const [userActivity, setUserActivity] = useState<UserActivity | null>(null);
  const [alumniAnalytics, setAlumniAnalytics] = useState<AlumniAnalytics | null>(null);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);

      const [overviewRes, activityRes, alumniRes] = await Promise.all([
        apiClient.get('/analytics/overview'),
        apiClient.get(`/analytics/user-activity?days=${timeRange}`),
        apiClient.get('/analytics/alumni-analytics')
      ]);

      setSystemOverview(overviewRes.data);
      setUserActivity(activityRes.data);
      setAlumniAnalytics(alumniRes.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load analytics data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [timeRange]);

  const handleTabChange = (_event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        {error}
      </Alert>
    );
  }

  const renderOverviewTab = () => (
    <Box>
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard 
            title="Total Users" 
            value={systemOverview?.totals.users || 0}
            subtitle="Registered system users"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard 
            title="Total Alumni" 
            value={systemOverview?.totals.alumni || 0}
            subtitle="Alumni in database"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard 
            title="Active Users (30d)" 
            value={systemOverview?.activity.active_users_30d || 0}
            subtitle="Users who logged in recently"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard 
            title="Web Scraping Success" 
            value={`${systemOverview?.activity.scraping_success_rate || 0}%`}
            subtitle="Success rate last 30 days"
          />
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Recent Activity (7 days)
            </Typography>
            <Typography variant="h4" color="primary">
              {systemOverview?.activity.recent_actions_7d || 0}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Total system actions
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Verified Alumni
            </Typography>
            <Typography variant="h4" color="primary">
              {systemOverview?.activity.verified_alumni || 0}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Alumni with complete contact info
            </Typography>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );

  const renderUserActivityTab = () => (
    <Box>
      <Box sx={{ mb: 3 }}>
        <FormControl sx={{ minWidth: 120 }}>
          <InputLabel>Time Range</InputLabel>
          <Select
            value={timeRange}
            label="Time Range"
            onChange={(e) => setTimeRange(Number(e.target.value))}
          >
            <MenuItem value={7}>Last 7 days</MenuItem>
            <MenuItem value={30}>Last 30 days</MenuItem>
            <MenuItem value={90}>Last 90 days</MenuItem>
          </Select>
        </FormControl>
      </Box>

      <Grid container spacing={3}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Daily Login Activity
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={userActivity?.daily_logins || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="unique_logins" stroke="#8884d8" />
              </LineChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              User Role Distribution
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={userActivity?.role_distribution || []}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ role, percent }: any) => `${role} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="count"
                >
                  {userActivity?.role_distribution.map((_entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Most Active Users
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={userActivity?.most_active_users || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="username" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar dataKey="action_count" fill="#8884d8" />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );

  const renderAlumniAnalyticsTab = () => (
    <Box>
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard 
            title="Total Alumni" 
            value={alumniAnalytics?.contact_completeness.total_alumni || 0}
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard 
            title="Email Coverage" 
            value={`${alumniAnalytics?.contact_completeness.email_percentage || 0}%`}
            subtitle={`${alumniAnalytics?.contact_completeness.has_email || 0} alumni`}
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard 
            title="Phone Coverage" 
            value={`${alumniAnalytics?.contact_completeness.phone_percentage || 0}%`}
            subtitle={`${alumniAnalytics?.contact_completeness.has_phone || 0} alumni`}
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard 
            title="Recent Additions" 
            value={alumniAnalytics?.recent_additions_30d || 0}
            subtitle="Last 30 days"
          />
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Alumni by Department
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={alumniAnalytics?.departments.slice(0, 10) || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="department" angle={-45} textAnchor="end" height={100} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" fill="#8884d8" />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Graduation Years
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={alumniAnalytics?.graduation_years || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="year" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="count" stroke="#82ca9d" />
              </LineChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
        <Grid item xs={12}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Top Industries
            </Typography>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={alumniAnalytics?.industries.slice(0, 10) || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="industry" angle={-45} textAnchor="end" height={100} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" fill="#FFBB28" />
              </BarChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );

  return (
    <Box sx={{ width: '100%' }}>
      <Typography variant="h4" component="h1" gutterBottom>
        Analytics Dashboard
      </Typography>
      
      <Paper sx={{ width: '100%', mb: 2 }}>
        <Tabs
          value={tabValue}
          onChange={handleTabChange}
          indicatorColor="primary"
          textColor="primary"
        >
          <Tab label="System Overview" />
          <Tab label="User Activity" />
          <Tab label="Alumni Analytics" />
        </Tabs>
      </Paper>

      <Box sx={{ p: 3 }}>
        {tabValue === 0 && renderOverviewTab()}
        {tabValue === 1 && renderUserActivityTab()}
        {tabValue === 2 && renderAlumniAnalyticsTab()}
      </Box>
    </Box>
  );
};

export default AnalyticsDashboard;