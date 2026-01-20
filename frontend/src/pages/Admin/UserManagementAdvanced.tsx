import { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Alert,
  CircularProgress,
  Tabs,
  Tab,
  FormControl,
  InputLabel,
  Select,
  MenuItem
} from '@mui/material';
import {
  Visibility,
  Security,
  Warning,
  Refresh
} from '@mui/icons-material';
import { DataGrid, type GridColDef, type GridRowSelectionModel } from '@mui/x-data-grid';
import { apiClient } from '../../services/apiClient';

interface User {
  id: number;
  username: string;
  full_name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

interface UserActivity {
  user_info: {
    id: number;
    username: string;
    full_name: string;
    email: string;
    role: string;
    is_active: boolean;
    created_at: string;
  };
  activity_summary: {
    period_days: number;
    total_actions: number;
    active_days: number;
    unique_ip_addresses: number;
    first_action: string | null;
    last_action: string | null;
    error_rate: number;
  };
  action_breakdown: Array<{ action: string; count: number }>;
  daily_activity: Array<{ date: string; actions: number; unique_actions: number }>;
  ip_addresses: Array<{
    ip_address: string;
    usage_count: number;
    first_seen: string;
    last_seen: string;
  }>;
}

interface SecurityReview {
  period_days: number;
  failed_logins: Array<{ id: number; username: string; full_name: string; failed_attempts: number }>;
  multi_ip_users: Array<{ id: number; username: string; full_name: string; unique_ips: number }>;
  recent_role_changes: Array<{
    id: number;
    username: string;
    full_name: string;
    current_role: string;
    change_timestamp: string;
    old_values: any;
    new_values: any;
  }>;
  inactive_users: Array<{
    id: number;
    username: string;
    full_name: string;
    email: string;
    role: string;
    created_at: string;
  }>;
  high_error_rate_users: Array<{
    id: number;
    username: string;
    full_name: string;
    total_actions: number;
    errors: number;
    error_rate: number;
  }>;
}

const getRoleColor = (role: string) => {
  switch (role.toLowerCase()) {
    case 'super_admin': return 'error';
    case 'admin': return 'warning';
    case 'staff': return 'info';
    case 'alumnus': return 'success';
    case 'driver': return 'secondary';
    default: return 'default';
  }
};

const UserManagementAdvanced: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  
  // User activity dialog
  const [activityDialogOpen, setActivityDialogOpen] = useState(false);
  const [selectedUserActivity, setSelectedUserActivity] = useState<UserActivity | null>(null);
  const [activityLoading, setActivityLoading] = useState(false);
  
  // Security review
  const [securityReview, setSecurityReview] = useState<SecurityReview | null>(null);
  const [securityDays, setSecurityDays] = useState(7);
  
  // Bulk operations
  const [selectedUsers, setSelectedUsers] = useState<number[]>([]);
  const [bulkAction, setBulkAction] = useState('');

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const response = await apiClient.get('/users/');
      setUsers(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load users');
    } finally {
      setLoading(false);
    }
  };

  const fetchSecurityReview = async () => {
    try {
      setLoading(true);
      const response = await apiClient.get(`/users/security-review?days=${securityDays}`);
      setSecurityReview(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load security review');
    } finally {
      setLoading(false);
    }
  };

  const viewUserActivity = async (userId: number) => {
    try {
      setActivityLoading(true);
      setActivityDialogOpen(true);
      const response = await apiClient.get(`/users/${userId}/activity?days=30`);
      setSelectedUserActivity(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load user activity');
    } finally {
      setActivityLoading(false);
    }
  };

  const resetUserPassword = async (userId: number) => {
    try {
      const response = await apiClient.post(`/api/v1/users/${userId}/reset-password`);
      setSuccess(`Password reset for ${response.data.username}. Temporary password: ${response.data.temporary_password}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to reset password');
    }
  };

  // Handle DataGrid row selection
  const handleRowSelectionChange = (selectionModel: GridRowSelectionModel) => {
    // GridRowSelectionModel has 'ids' property containing the selected IDs
    setSelectedUsers(Array.from(selectionModel.ids) as number[]);
  };
  
  const performBulkAction = async () => {
    if (!bulkAction || selectedUsers.length === 0) return;

    try {
      setLoading(true);
      let endpoint = '';
      let data: any = { user_ids: selectedUsers };

      switch (bulkAction) {
        case 'activate':
          endpoint = '/users/bulk-activate';
          break;
        case 'deactivate':
          endpoint = '/users/bulk-deactivate';
          break;
        case 'export':
          // Handle export separately
          const response = await apiClient.get('/exports/users/csv', {
            params: { user_ids: selectedUsers.join(',') },
            responseType: 'blob'
          });
          
          const blob = new Blob([response.data]);
          const url = window.URL.createObjectURL(blob);
          const link = document.createElement('a');
          link.href = url;
          link.download = `selected_users_${new Date().toISOString().split('T')[0]}.csv`;
          document.body.appendChild(link);
          link.click();
          document.body.removeChild(link);
          window.URL.revokeObjectURL(url);
          
          setSuccess(`Exported ${selectedUsers.length} users successfully`);
          return;
      }

      if (endpoint) {
        const response = await apiClient.post(endpoint, data);
        setSuccess(`Bulk ${bulkAction} completed: ${response.data.processed_count} users processed`);
        fetchUsers(); // Refresh data
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || `Failed to perform bulk ${bulkAction}`);
    } finally {
      setLoading(false);
      setSelectedUsers([]);
      setBulkAction('');
    }
  };

  useEffect(() => {
    if (tabValue === 0) {
      fetchUsers();
    } else if (tabValue === 1) {
      fetchSecurityReview();
    }
  }, [tabValue, securityDays]);

  const userColumns: GridColDef[] = [
    { field: 'id', headerName: 'ID', width: 70 },
    { field: 'username', headerName: 'Username', width: 130 },
    { field: 'full_name', headerName: 'Full Name', width: 180 },
    { field: 'email', headerName: 'Email', width: 200 },
    {
      field: 'role',
      headerName: 'Role',
      width: 120,
      renderCell: (params) => (
        <Chip
          label={params.value}
          color={getRoleColor(params.value) as any}
          size="small"
        />
      )
    },
    {
      field: 'is_active',
      headerName: 'Status',
      width: 100,
      renderCell: (params) => (
        <Chip
          label={params.value ? 'Active' : 'Inactive'}
          color={params.value ? 'success' : 'error'}
          size="small"
        />
      )
    },
    {
      field: 'created_at',
      headerName: 'Created',
      width: 120,
      valueFormatter: (value) => new Date(value).toLocaleDateString()
    },
    {
      field: 'actions',
      headerName: 'Actions',
      width: 150,
      renderCell: (params) => (
        <Box>
          <IconButton
            size="small"
            onClick={() => viewUserActivity(params.row.id)}
            title="View Activity"
          >
            <Visibility />
          </IconButton>
          <IconButton
            size="small"
            onClick={() => resetUserPassword(params.row.id)}
            title="Reset Password"
          >
            <Security />
          </IconButton>
        </Box>
      )
    }
  ];

  const renderUserManagementTab = () => (
    <Box>
      {/* Bulk Actions */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Bulk Operations
          </Typography>
          <Box display="flex" gap={2} alignItems="center" flexWrap="wrap">
            <Box sx={{ flex: 1, minWidth: 200 }}>
              <FormControl fullWidth size="small">
                <InputLabel>Bulk Action</InputLabel>
                <Select
                  value={bulkAction}
                  label="Bulk Action"
                  onChange={(e) => setBulkAction(e.target.value)}
                >
                  <MenuItem value="activate">Activate Users</MenuItem>
                  <MenuItem value="deactivate">Deactivate Users</MenuItem>
                  <MenuItem value="export">Export Selected</MenuItem>
                </Select>
              </FormControl>
            </Box>
            <Box>
              <Typography variant="body2" color="text.secondary">
                {selectedUsers.length} user(s) selected
              </Typography>
            </Box>
            <Box>
              <Button
                variant="contained"
                onClick={performBulkAction}
                disabled={!bulkAction || selectedUsers.length === 0 || loading}
                startIcon={loading ? <CircularProgress size={16} /> : undefined}
              >
                Execute
              </Button>
            </Box>
          </Box>
        </CardContent>
      </Card>

      {/* Users Data Grid */}
      <Box sx={{ height: 600, width: '100%' }}>
        <DataGrid
          rows={users}
          columns={userColumns}
          checkboxSelection
          onRowSelectionModelChange={handleRowSelectionChange}
          rowSelectionModel={{ type: 'include', ids: new Set(selectedUsers) }}
          loading={loading}
          pageSizeOptions={[25, 50, 100]}
          initialState={{
            pagination: { paginationModel: { pageSize: 25 } }
          }}
        />
      </Box>
    </Box>
  );

  const renderSecurityReviewTab = () => (
    <Box>
      <Box sx={{ mb: 3, display: 'flex', alignItems: 'center', gap: 2 }}>
        <FormControl sx={{ minWidth: 120 }}>
          <InputLabel>Period</InputLabel>
          <Select
            value={securityDays}
            label="Period"
            onChange={(e) => setSecurityDays(Number(e.target.value))}
            size="small"
          >
            <MenuItem value={7}>Last 7 days</MenuItem>
            <MenuItem value={14}>Last 14 days</MenuItem>
            <MenuItem value={30}>Last 30 days</MenuItem>
          </Select>
        </FormControl>
        <Button
          variant="outlined"
          startIcon={<Refresh />}
          onClick={fetchSecurityReview}
          disabled={loading}
        >
          Refresh
        </Button>
      </Box>

      {securityReview && (
        <Box display="flex" flexDirection="column" gap={3}>
          <Box display="flex" gap={3} flexWrap="wrap">
            {/* Failed Logins */}
            <Box sx={{ flex: 1, minWidth: 400 }}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom color="error">
                    <Warning sx={{ mr: 1, verticalAlign: 'middle' }} />
                    Failed Login Attempts
                  </Typography>
                <TableContainer>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Username</TableCell>
                        <TableCell>Failed Attempts</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {securityReview.failed_logins.map((user) => (
                        <TableRow key={user.id}>
                          <TableCell>{user.username}</TableCell>
                          <TableCell>
                            <Chip label={user.failed_attempts} color="error" size="small" />
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              </CardContent>
            </Card>
            </Box>

            {/* Multiple IP Users */}
            <Box sx={{ flex: 1, minWidth: 400 }}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom color="warning.main">
                    <Security sx={{ mr: 1, verticalAlign: 'middle' }} />
                  Multiple IP Addresses
                </Typography>
                <TableContainer>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Username</TableCell>
                        <TableCell>Unique IPs</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {securityReview.multi_ip_users.map((user) => (
                        <TableRow key={user.id}>
                          <TableCell>{user.username}</TableCell>
                          <TableCell>
                            <Chip label={user.unique_ips} color="warning" size="small" />
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              </CardContent>
            </Card>
            </Box>
          </Box>

          <Box display="flex" gap={3} flexWrap="wrap">
            {/* High Error Rate Users */}
            <Box sx={{ flex: 1, minWidth: 400 }}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom color="error">
                    High Error Rate Users
                  </Typography>
                <TableContainer>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Username</TableCell>
                        <TableCell>Error Rate</TableCell>
                        <TableCell>Total Actions</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {securityReview.high_error_rate_users.map((user) => (
                        <TableRow key={user.id}>
                          <TableCell>{user.username}</TableCell>
                          <TableCell>
                            <Chip label={`${user.error_rate}%`} color="error" size="small" />
                          </TableCell>
                          <TableCell>{user.total_actions}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              </CardContent>
            </Card>
            </Box>

            {/* Inactive Users */}
            <Box sx={{ flex: 1, minWidth: 400 }}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Inactive Users
                  </Typography>
                <TableContainer>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>Username</TableCell>
                        <TableCell>Role</TableCell>
                        <TableCell>Created</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {securityReview.inactive_users.map((user) => (
                        <TableRow key={user.id}>
                          <TableCell>{user.username}</TableCell>
                          <TableCell>
                            <Chip
                              label={user.role}
                              color={getRoleColor(user.role) as any}
                              size="small"
                            />
                          </TableCell>
                          <TableCell>
                            {new Date(user.created_at).toLocaleDateString()}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              </CardContent>
            </Card>
            </Box>
          </Box>
        </Box>
      )}
    </Box>
  );

  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Advanced User Management
      </Typography>

      {success && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess(null)}>
          {success}
        </Alert>
      )}

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Paper sx={{ width: '100%', mb: 2 }}>
        <Tabs
          value={tabValue}
          onChange={(_e, newValue) => setTabValue(newValue)}
          indicatorColor="primary"
          textColor="primary"
        >
          <Tab label="User Management" />
          <Tab label="Security Review" />
        </Tabs>
      </Paper>

      <Box sx={{ p: 3 }}>
        {tabValue === 0 && renderUserManagementTab()}
        {tabValue === 1 && renderSecurityReviewTab()}
      </Box>

      {/* User Activity Dialog */}
      <Dialog
        open={activityDialogOpen}
        onClose={() => setActivityDialogOpen(false)}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>
          User Activity Details
          {selectedUserActivity && ` - ${selectedUserActivity.user_info.username}`}
        </DialogTitle>
        <DialogContent>
          {activityLoading ? (
            <Box display="flex" justifyContent="center" p={3}>
              <CircularProgress />
            </Box>
          ) : selectedUserActivity ? (
            <Box display="flex" gap={3} flexWrap="wrap">
              <Box sx={{ flex: 1, minWidth: 300 }}>
                <Typography variant="h6" gutterBottom>
                  Activity Summary
                </Typography>
                <Table size="small">
                  <TableBody>
                    <TableRow>
                      <TableCell>Total Actions</TableCell>
                      <TableCell>{selectedUserActivity.activity_summary.total_actions}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell>Active Days</TableCell>
                      <TableCell>{selectedUserActivity.activity_summary.active_days}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell>Unique IPs</TableCell>
                      <TableCell>{selectedUserActivity.activity_summary.unique_ip_addresses}</TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell>Error Rate</TableCell>
                      <TableCell>{selectedUserActivity.activity_summary.error_rate}%</TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </Box>
              <Box sx={{ flex: 1, minWidth: 300 }}>
                <Typography variant="h6" gutterBottom>
                  Top Actions
                </Typography>
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Action</TableCell>
                      <TableCell>Count</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {selectedUserActivity.action_breakdown.slice(0, 5).map((action, index) => (
                      <TableRow key={index}>
                        <TableCell>{action.action}</TableCell>
                        <TableCell>{action.count}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </Box>
            </Box>
          ) : null}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setActivityDialogOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default UserManagementAdvanced;