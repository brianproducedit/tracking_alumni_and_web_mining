import React, { useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Button,
  Typography,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  Snackbar,
  Avatar,
  Tooltip,
  Stack,
  Switch,
  FormControlLabel,
  Paper,
  Toolbar,
  IconButton,
  Badge,
  LinearProgress,
} from '@mui/material';
import {
  Edit as EditIcon,
  Delete as DeleteIcon,
  DeleteForever as DeleteForeverIcon,
  PersonAdd as PersonAddIcon,
  AdminPanelSettings as AdminIcon,
  Person as PersonIcon,
  DriveEta as DriverIcon,
  School as AlumnusIcon,
  Search as SearchIcon,
  Refresh as RefreshIcon,
  CheckBox as CheckBoxIcon,
  CheckBoxOutlineBlank as CheckBoxOutlineBlankIcon,
  Clear as ClearIcon,
  SecurityUpdate as BulkRoleIcon,
  GroupRemove as BulkDeleteIcon,
  PersonOff as BulkDeactivateIcon,
  SelectAll as SelectAllIcon,
} from '@mui/icons-material';
import { DataGrid, GridActionsCellItem } from '@mui/x-data-grid';
import type { GridColDef, GridRowParams } from '@mui/x-data-grid';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import axios from 'axios';

// Enhanced validation functions
const validateEmail = (email: string): string | null => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!email.trim()) return 'Email is required';
  if (!emailRegex.test(email)) return 'Please enter a valid email address';
  return null;
};

const validateUsername = (username: string): string | null => {
  if (!username.trim()) return 'Username is required';
  if (username.length < 3) return 'Username must be at least 3 characters';
  if (username.length > 50) return 'Username must be less than 50 characters';
  if (!/^[a-zA-Z0-9_.-]+$/.test(username)) return 'Username can only contain letters, numbers, dots, hyphens, and underscores';
  return null;
};

const validatePassword = (password: string): string | null => {
  if (!password.trim()) return 'Password is required';
  if (password.length < 8) return 'Password must be at least 8 characters';
  if (password.length > 128) return 'Password must be less than 128 characters';
  if (!/(?=.*[a-z])/.test(password)) return 'Password must contain at least one lowercase letter';
  if (!/(?=.*[A-Z])/.test(password)) return 'Password must contain at least one uppercase letter';
  if (!/(?=.*\d)/.test(password)) return 'Password must contain at least one number';
  return null;
};

const validateFullName = (fullName: string): string | null => {
  if (!fullName.trim()) return 'Full name is required';
  if (fullName.length < 2) return 'Full name must be at least 2 characters';
  if (fullName.length > 100) return 'Full name must be less than 100 characters';
  return null;
};

// Enhanced error message generator
const getErrorMessage = (error: any): string => {
  if (error.response?.status === 422) {
    const detail = error.response?.data?.detail;
    if (Array.isArray(detail)) {
      return detail.map((err: any) => err.msg).join(', ');
    }
    return detail || 'Validation error occurred';
  }
  if (error.response?.status === 409) {
    return 'Username or email already exists';
  }
  if (error.response?.status === 403) {
    return 'You do not have permission to perform this action';
  }
  if (error.response?.status === 401) {
    return 'Session expired. Please log in again';
  }
  return error.response?.data?.detail || error.message || 'An unexpected error occurred';
};

// Types based on our backend schema
interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: 'super_admin' | 'admin' | 'staff' | 'alumnus' | 'driver';
  is_active: boolean;
  created_at: string;
  updated_at?: string;
}

interface CreateUserData {
  username: string;
  email: string;
  full_name: string;
  password: string;
  role: User['role'];
  is_active: boolean;
}

interface UpdateUserData {
  email?: string;
  full_name?: string;
  role?: User['role'];
  is_active?: boolean;
}

// Role configuration with colors and icons inspired by modern design systems
const roleConfig = {
  super_admin: {
    label: 'Super Admin',
    color: 'error' as const,
    icon: <AdminIcon fontSize="small" />,
    bgColor: '#fff3e0',
    textColor: '#e65100',
  },
  admin: {
    label: 'Admin',
    color: 'warning' as const,
    icon: <AdminIcon fontSize="small" />,
    bgColor: '#fff8e1',
    textColor: '#f57c00',
  },
  staff: {
    label: 'Staff',
    color: 'info' as const,
    icon: <PersonIcon fontSize="small" />,
    bgColor: '#e3f2fd',
    textColor: '#1976d2',
  },
  alumnus: {
    label: 'Alumnus',
    color: 'success' as const,
    icon: <AlumnusIcon fontSize="small" />,
    bgColor: '#e8f5e8',
    textColor: '#388e3c',
  },
  driver: {
    label: 'Driver',
    color: 'secondary' as const,
    icon: <DriverIcon fontSize="small" />,
    bgColor: '#fce4ec',
    textColor: '#c2185b',
  },
};

const API_BASE = 'http://127.0.0.1:8000/api/v1';

// API functions
const userApi = {
  getUsers: async (): Promise<User[]> => {
    const token = localStorage.getItem('access_token');
    const response = await axios.get(`${API_BASE}/users/`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },

  createUser: async (userData: CreateUserData): Promise<User> => {
    const token = localStorage.getItem('access_token');
    console.log('Creating user with data:', userData);
    console.log('Using token:', token?.substring(0, 20) + '...');
    try {
      const response = await axios.post(`${API_BASE}/users/`, userData, {
        headers: { Authorization: `Bearer ${token}` }
      });
      console.log('Create user response:', response.data);
      return response.data;
    } catch (error) {
      console.error('Create user error:', error);
      throw error;
    }
  },

  updateUser: async ({ id, ...data }: { id: number } & UpdateUserData): Promise<User> => {
    const token = localStorage.getItem('access_token');
    const response = await axios.patch(`${API_BASE}/users/${id}`, data, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },

  deleteUser: async (id: number): Promise<void> => {
    const token = localStorage.getItem('access_token');
    await axios.delete(`${API_BASE}/users/${id}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
  },

  deleteUserPermanent: async (id: number): Promise<void> => {
    const token = localStorage.getItem('access_token');
    await axios.delete(`${API_BASE}/users/${id}/permanent`, {
      headers: { Authorization: `Bearer ${token}` }
    });
  },

  changeRole: async (id: number, role: User['role']): Promise<void> => {
    const token = localStorage.getItem('access_token');
    await axios.put(`${API_BASE}/users/${id}/role`, { value: role }, {
      headers: { Authorization: `Bearer ${token}` }
    });
  },

  // Bulk operations
  bulkDeactivateUsers: async (userIds: number[]): Promise<void> => {
    const token = localStorage.getItem('access_token');
    await axios.post(`${API_BASE}/users/bulk/deactivate`, { user_ids: userIds }, {
      headers: { Authorization: `Bearer ${token}` }
    });
  },

  bulkDeleteUsers: async (userIds: number[]): Promise<void> => {
    const token = localStorage.getItem('access_token');
    await axios.post(`${API_BASE}/users/bulk/delete`, { user_ids: userIds }, {
      headers: { Authorization: `Bearer ${token}` }
    });
  },

  bulkPermanentDeleteUsers: async (userIds: number[]): Promise<void> => {
    const token = localStorage.getItem('access_token');
    await axios.post(`${API_BASE}/users/bulk/delete/permanent`, { user_ids: userIds }, {
      headers: { Authorization: `Bearer ${token}` }
    });
  },

  bulkChangeRole: async (userIds: number[], role: User['role']): Promise<void> => {
    const token = localStorage.getItem('access_token');
    await axios.post(`${API_BASE}/users/bulk/role`, { user_ids: userIds, role }, {
      headers: { Authorization: `Bearer ${token}` }
    });
  },
};

const UserManagement: React.FC = () => {
  console.log('UserManagement component mounted');
  
  const queryClient = useQueryClient();
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: 'success' | 'error' }>({
    open: false,
    message: '',
    severity: 'success'
  });
  const [roleFilter, setRoleFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');

  // Bulk operations state
  const [selectedUserIds, setSelectedUserIds] = useState<number[]>([]);
  const [bulkDialogOpen, setBulkDialogOpen] = useState(false);
  const [bulkOperation, setBulkOperation] = useState<'deactivate' | 'delete' | 'permanent_delete' | 'role_change' | null>(null);
  const [bulkRoleChange, setBulkRoleChange] = useState<User['role']>('staff');
  const [bulkProgress, setBulkProgress] = useState(false);

  // Form states with validation errors
  const [createForm, setCreateForm] = useState<CreateUserData>({
    username: '',
    email: '',
    full_name: '',
    password: '',
    role: 'staff',
    is_active: true,
  });

  const [createFormErrors, setCreateFormErrors] = useState<{
    username?: string;
    email?: string;
    full_name?: string;
    password?: string;
  }>({});

  const [editForm, setEditForm] = useState<UpdateUserData>({});
  
  const [editFormErrors, setEditFormErrors] = useState<{
    email?: string;
    full_name?: string;
  }>({});

  const [confirmDialog, setConfirmDialog] = useState<{
    open: boolean;
    title: string;
    message: string;
    onConfirm: () => void;
    type: 'deactivate' | 'delete' | 'other';
  }>({
    open: false,
    title: '',
    message: '',
    onConfirm: () => {},
    type: 'other',
  });

  // Queries and mutations
  const { data: users = [], isLoading, refetch, error } = useQuery<User[]>({
    queryKey: ['users'],
    queryFn: userApi.getUsers,
  });

  // Debug logging
  React.useEffect(() => {
    if (users.length > 0) {
      console.log('Users fetched successfully:', users);
    }
    if (error) {
      console.error('Failed to fetch users:', error);
    }
  }, [users, error]);

  const createUserMutation = useMutation({
    mutationFn: userApi.createUser,
    onSuccess: (newUser) => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setCreateDialogOpen(false);
      setCreateForm({
        username: '',
        email: '',
        full_name: '',
        password: '',
        role: 'staff',
        is_active: true,
      });
      setCreateFormErrors({});
      setSnackbar({ 
        open: true, 
        message: `User "${newUser.username}" created successfully!`, 
        severity: 'success' 
      });
    },
    onError: (error: any) => {
      console.error('Create user mutation error:', error);
      const errorMessage = getErrorMessage(error);
      setSnackbar({ open: true, message: errorMessage, severity: 'error' });
      
      // Handle field-specific validation errors
      if (error.response?.status === 422 && Array.isArray(error.response?.data?.detail)) {
        const fieldErrors: any = {};
        error.response.data.detail.forEach((err: any) => {
          if (err.loc && err.loc.length > 1) {
            const fieldName = err.loc[1];
            fieldErrors[fieldName] = err.msg;
          }
        });
        setCreateFormErrors(fieldErrors);
      }
    },
  });

  const updateUserMutation = useMutation({
    mutationFn: userApi.updateUser,
    onSuccess: (updatedUser) => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setEditDialogOpen(false);
      setSelectedUser(null);
      setEditForm({});
      setEditFormErrors({});
      setSnackbar({ 
        open: true, 
        message: `User "${updatedUser.username}" updated successfully!`, 
        severity: 'success' 
      });
    },
    onError: (error: any) => {
      console.error('Update user mutation error:', error);
      const errorMessage = getErrorMessage(error);
      setSnackbar({ open: true, message: errorMessage, severity: 'error' });
      
      // Handle field-specific validation errors
      if (error.response?.status === 422 && Array.isArray(error.response?.data?.detail)) {
        const fieldErrors: any = {};
        error.response.data.detail.forEach((err: any) => {
          if (err.loc && err.loc.length > 1) {
            const fieldName = err.loc[1];
            fieldErrors[fieldName] = err.msg;
          }
        });
        setEditFormErrors(fieldErrors);
      }
    },
  });

  const deleteUserMutation = useMutation({
    mutationFn: userApi.deleteUser,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setSnackbar({ 
        open: true, 
        message: 'User deactivated successfully!', 
        severity: 'success' 
      });
      setConfirmDialog({ ...confirmDialog, open: false, type: 'other' });
    },
    onError: (error: any) => {
      console.error('Delete user mutation error:', error);
      const errorMessage = getErrorMessage(error);
      setSnackbar({ open: true, message: errorMessage, severity: 'error' });
      setConfirmDialog({ ...confirmDialog, open: false, type: 'other' });
    },
  });

  const deleteUserPermanentMutation = useMutation({
    mutationFn: userApi.deleteUserPermanent,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setSnackbar({ 
        open: true, 
        message: 'User permanently deleted!', 
        severity: 'success' 
      });
      setConfirmDialog({ ...confirmDialog, open: false, type: 'other' });
    },
    onError: (error: any) => {
      console.error('Permanent delete user mutation error:', error);
      const errorMessage = getErrorMessage(error);
      setSnackbar({ open: true, message: errorMessage, severity: 'error' });
      setConfirmDialog({ ...confirmDialog, open: false, type: 'other' });
    },
  });

  // Bulk operation mutations
  const bulkDeactivateMutation = useMutation({
    mutationFn: userApi.bulkDeactivateUsers,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setSnackbar({ 
        open: true, 
        message: `${selectedUserIds.length} users deactivated successfully!`, 
        severity: 'success' 
      });
      setBulkDialogOpen(false);
      setSelectedUserIds([]);
      setBulkProgress(false);
    },
    onError: (error: any) => {
      console.error('Bulk deactivate error:', error);
      const errorMessage = getErrorMessage(error);
      setSnackbar({ open: true, message: errorMessage, severity: 'error' });
      setBulkProgress(false);
    },
  });

  const bulkDeleteMutation = useMutation({
    mutationFn: userApi.bulkDeleteUsers,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setSnackbar({ 
        open: true, 
        message: `${selectedUserIds.length} users deleted successfully!`, 
        severity: 'success' 
      });
      setBulkDialogOpen(false);
      setSelectedUserIds([]);
      setBulkProgress(false);
    },
    onError: (error: any) => {
      console.error('Bulk delete error:', error);
      const errorMessage = getErrorMessage(error);
      setSnackbar({ open: true, message: errorMessage, severity: 'error' });
      setBulkProgress(false);
    },
  });

  const bulkPermanentDeleteMutation = useMutation({
    mutationFn: userApi.bulkPermanentDeleteUsers,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setSnackbar({ 
        open: true, 
        message: `${selectedUserIds.length} users permanently deleted!`, 
        severity: 'success' 
      });
      setBulkDialogOpen(false);
      setSelectedUserIds([]);
      setBulkProgress(false);
    },
    onError: (error: any) => {
      console.error('Bulk permanent delete error:', error);
      const errorMessage = getErrorMessage(error);
      setSnackbar({ open: true, message: errorMessage, severity: 'error' });
      setBulkProgress(false);
    },
  });

  const bulkRoleChangeMutation = useMutation({
    mutationFn: ({ userIds, role }: { userIds: number[], role: User['role'] }) => 
      userApi.bulkChangeRole(userIds, role),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      setSnackbar({ 
        open: true, 
        message: `${selectedUserIds.length} users' roles updated successfully!`, 
        severity: 'success' 
      });
      setBulkDialogOpen(false);
      setSelectedUserIds([]);
      setBulkProgress(false);
    },
    onError: (error: any) => {
      console.error('Bulk role change error:', error);
      const errorMessage = getErrorMessage(error);
      setSnackbar({ open: true, message: errorMessage, severity: 'error' });
      setBulkProgress(false);
    },
  });

  // Selection handlers
  const handleSelectUser = (userId: number) => {
    setSelectedUserIds(prev => 
      prev.includes(userId) 
        ? prev.filter(id => id !== userId)
        : [...prev, userId]
    );
  };

  const handleSelectAll = () => {
    if (selectedUserIds.length === filteredUsers.length) {
      setSelectedUserIds([]);
    } else {
      setSelectedUserIds(filteredUsers.map(user => user.id));
    }
  };

  const clearSelection = () => {
    setSelectedUserIds([]);
  };

  // Bulk operation handlers
  const handleBulkOperation = (operation: typeof bulkOperation) => {
    if (selectedUserIds.length === 0) {
      setSnackbar({ 
        open: true, 
        message: 'Please select users first', 
        severity: 'error' 
      });
      return;
    }
    setBulkOperation(operation);
    setBulkDialogOpen(true);
  };

  const confirmBulkOperation = () => {
    if (!bulkOperation || selectedUserIds.length === 0) return;
    
    setBulkProgress(true);
    
    switch (bulkOperation) {
      case 'deactivate':
        bulkDeactivateMutation.mutate(selectedUserIds);
        break;
      case 'delete':
        bulkDeleteMutation.mutate(selectedUserIds);
        break;
      case 'permanent_delete':
        bulkPermanentDeleteMutation.mutate(selectedUserIds);
        break;
      case 'role_change':
        bulkRoleChangeMutation.mutate({ userIds: selectedUserIds, role: bulkRoleChange });
        break;
    }
  };

  // Enhanced filtering with search
  const filteredUsers = users.filter(user => {
    const roleMatch = roleFilter === 'all' || user.role === roleFilter;
    const statusMatch = statusFilter === 'all' || 
      (statusFilter === 'active' && user.is_active) || 
      (statusFilter === 'inactive' && !user.is_active);
    
    const searchMatch = searchQuery === '' || 
      user.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      user.username.toLowerCase().includes(searchQuery.toLowerCase()) ||
      user.email.toLowerCase().includes(searchQuery.toLowerCase());
    
    return roleMatch && statusMatch && searchMatch;
  });

  // DataGrid columns with modern styling
  const columns: GridColDef[] = [
    {
      field: 'select',
      headerName: '',
      width: 60,
      sortable: false,
      disableColumnMenu: true,
      renderHeader: () => (
        <IconButton
          size="small"
          onClick={handleSelectAll}
          sx={{ 
            color: selectedUserIds.length === filteredUsers.length && filteredUsers.length > 0 
              ? 'primary.main' 
              : 'text.secondary' 
          }}
        >
          {selectedUserIds.length === filteredUsers.length && filteredUsers.length > 0 ? (
            <CheckBoxIcon />
          ) : (
            <CheckBoxOutlineBlankIcon />
          )}
        </IconButton>
      ),
      renderCell: (params) => (
        <IconButton
          size="small"
          onClick={() => handleSelectUser(params.row.id)}
          sx={{ 
            color: selectedUserIds.includes(params.row.id) 
              ? 'primary.main' 
              : 'text.secondary' 
          }}
        >
          {selectedUserIds.includes(params.row.id) ? (
            <CheckBoxIcon />
          ) : (
            <CheckBoxOutlineBlankIcon />
          )}
        </IconButton>
      ),
    },
    {
      field: 'user',
      headerName: 'User',
      width: 280,
      renderCell: (params) => (
        <Box display="flex" alignItems="center" gap={2}>
          <Avatar 
            sx={{ 
              width: 40, 
              height: 40,
              bgcolor: roleConfig[params.row.role as keyof typeof roleConfig].textColor,
              fontSize: '14px',
              fontWeight: 600,
            }}
          >
            {params.row.full_name.charAt(0).toUpperCase()}
          </Avatar>
          <Box>
            <Typography variant="body2" fontWeight={600} color="text.primary">
              {params.row.full_name}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              @{params.row.username}
            </Typography>
          </Box>
        </Box>
      ),
    },
    {
      field: 'email',
      headerName: 'Email',
      width: 250,
      renderCell: (params) => (
        <Typography variant="body2" color="text.secondary">
          {params.value}
        </Typography>
      ),
    },
    {
      field: 'role',
      headerName: 'Role',
      width: 140,
      renderCell: (params) => {
        const config = roleConfig[params.value as keyof typeof roleConfig];
        return (
          <Chip
            icon={config.icon}
            label={config.label}
            size="small"
            sx={{
              backgroundColor: config.bgColor,
              color: config.textColor,
              fontWeight: 600,
              '& .MuiChip-icon': {
                color: config.textColor,
              },
            }}
          />
        );
      },
    },
    {
      field: 'is_active',
      headerName: 'Status',
      width: 100,
      renderCell: (params) => (
        <Chip
          label={params.value ? 'Active' : 'Inactive'}
          size="small"
          color={params.value ? 'success' : 'default'}
          variant={params.value ? 'filled' : 'outlined'}
        />
      ),
    },
    {
      field: 'created_at',
      headerName: 'Created',
      width: 120,
      renderCell: (params) => (
        <Typography variant="caption" color="text.secondary">
          {new Date(params.value).toLocaleDateString()}
        </Typography>
      ),
    },
    {
      field: 'actions',
      type: 'actions',
      headerName: 'Actions',
      width: 180,
      getActions: (params: GridRowParams<User>) => [
        <GridActionsCellItem
          icon={
            <Tooltip title="Edit User">
              <EditIcon />
            </Tooltip>
          }
          label="Edit"
          onClick={() => {
            setSelectedUser(params.row);
            setEditForm({
              email: params.row.email,
              full_name: params.row.full_name,
              role: params.row.role,
              is_active: params.row.is_active,
            });
            setEditFormErrors({});
            setEditDialogOpen(true);
          }}
        />,
        <GridActionsCellItem
          icon={
            <Tooltip title="Deactivate User">
              <DeleteIcon />
            </Tooltip>
          }
          label="Deactivate"
          onClick={() => handleDeleteUser(params.row)}
        />,
        <GridActionsCellItem
          icon={
            <Tooltip title="Permanently Delete User">
              <DeleteForeverIcon sx={{ color: 'error.main' }} />
            </Tooltip>
          }
          label="Delete Permanently"
          onClick={() => handleDeleteUserPermanent(params.row)}
        />,
      ],
    },
  ];

  const handleCreateUser = () => {
    console.log('Form data before submission:', createForm);
    
    // Clear previous errors
    setCreateFormErrors({});
    
    // Validate all fields
    const errors: any = {};
    
    const usernameError = validateUsername(createForm.username);
    if (usernameError) errors.username = usernameError;
    
    const emailError = validateEmail(createForm.email);
    if (emailError) errors.email = emailError;
    
    const fullNameError = validateFullName(createForm.full_name);
    if (fullNameError) errors.full_name = fullNameError;
    
    const passwordError = validatePassword(createForm.password);
    if (passwordError) errors.password = passwordError;
    
    // If there are validation errors, show them and return
    if (Object.keys(errors).length > 0) {
      setCreateFormErrors(errors);
      setSnackbar({ 
        open: true, 
        message: 'Please fix the validation errors before submitting', 
        severity: 'error' 
      });
      return;
    }
    
    createUserMutation.mutate(createForm);
  };

  const handleUpdateUser = () => {
    if (!selectedUser) return;
    
    // Clear previous errors
    setEditFormErrors({});
    
    // Validate fields that are being updated
    const errors: any = {};
    
    if (editForm.email) {
      const emailError = validateEmail(editForm.email);
      if (emailError) errors.email = emailError;
    }
    
    if (editForm.full_name) {
      const fullNameError = validateFullName(editForm.full_name);
      if (fullNameError) errors.full_name = fullNameError;
    }
    
    // If there are validation errors, show them and return
    if (Object.keys(errors).length > 0) {
      setEditFormErrors(errors);
      setSnackbar({ 
        open: true, 
        message: 'Please fix the validation errors before submitting', 
        severity: 'error' 
      });
      return;
    }
    
    updateUserMutation.mutate({ id: selectedUser.id, ...editForm });
  };

  const handleDeleteUser = (user: User) => {
    setConfirmDialog({
      open: true,
      title: 'Confirm User Deactivation',
      message: `Are you sure you want to deactivate "${user.full_name}" (${user.username})? The user will be deactivated but not permanently removed.`,
      onConfirm: () => deleteUserMutation.mutate(user.id),
      type: 'deactivate',
    });
  };

  const handleDeleteUserPermanent = (user: User) => {
    setConfirmDialog({
      open: true,
      title: 'Confirm Permanent Deletion',
      message: `⚠️ WARNING: This will permanently delete "${user.full_name}" (${user.username}) from the database. This action CANNOT be undone! Are you absolutely sure?`,
      onConfirm: () => deleteUserPermanentMutation.mutate(user.id),
      type: 'delete',
    });
  };

  return (
    <Box sx={{ p: 3 }}>
      {/* Header Section - Enhanced */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Box>
          <Typography variant="h4" fontWeight={700} color="text.primary" gutterBottom>
            User Management
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Manage system users, roles, and permissions
          </Typography>
        </Box>
        <Button
          variant="contained"
          startIcon={<PersonAddIcon />}
          onClick={() => setCreateDialogOpen(true)}
          sx={{
            borderRadius: 2,
            textTransform: 'none',
            fontWeight: 600,
            px: 3,
            boxShadow: '0 4px 12px rgba(25, 118, 210, 0.15)',
          }}
        >
          Add User
        </Button>
      </Box>

      {/* Enhanced Filters and Search Bar */}
      <Card sx={{ mb: 3, boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
        <CardContent>
          <Stack direction="row" spacing={2} alignItems="center" flexWrap="wrap">
            <TextField
              size="small"
              placeholder="Search users..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              InputProps={{
                startAdornment: <SearchIcon sx={{ color: 'text.secondary', mr: 1 }} />,
              }}
              sx={{ minWidth: 200 }}
            />
            
            <FormControl size="small" sx={{ minWidth: 120 }}>
              <InputLabel>Role</InputLabel>
              <Select
                value={roleFilter}
                onChange={(e) => setRoleFilter(e.target.value)}
                label="Role"
              >
                <MenuItem value="all">All Roles</MenuItem>
                <MenuItem value="super_admin">Super Admin</MenuItem>
                <MenuItem value="admin">Admin</MenuItem>
                <MenuItem value="staff">Staff</MenuItem>
                <MenuItem value="alumnus">Alumnus</MenuItem>
                <MenuItem value="driver">Driver</MenuItem>
              </Select>
            </FormControl>

            <FormControl size="small" sx={{ minWidth: 120 }}>
              <InputLabel>Status</InputLabel>
              <Select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                label="Status"
              >
                <MenuItem value="all">All Status</MenuItem>
                <MenuItem value="active">Active</MenuItem>
                <MenuItem value="inactive">Inactive</MenuItem>
              </Select>
            </FormControl>

            <Box flexGrow={1} />
            
            <Chip 
              label={`${filteredUsers.length} users found`} 
              variant="outlined" 
              size="small"
              sx={{ fontWeight: 600 }}
            />
            
            <Button
              variant="outlined"
              startIcon={<RefreshIcon />}
              onClick={() => refetch()}
              disabled={isLoading}
              sx={{ textTransform: 'none' }}
            >
              {isLoading ? 'Loading...' : 'Refresh'}
            </Button>
          </Stack>
        </CardContent>
      </Card>

      {/* User Data Grid */}
      <Card sx={{ boxShadow: '0 2px 8px rgba(0,0,0,0.1)' }}>
        {/* Bulk Operations Toolbar */}
        {selectedUserIds.length > 0 && (
          <Paper
            elevation={0}
            sx={{
              p: 2,
              backgroundColor: '#e3f2fd',
              borderBottom: '1px solid #e2e8f0',
            }}
          >
            <Toolbar sx={{ minHeight: 'auto', px: 0 }}>
              <Badge
                badgeContent={selectedUserIds.length}
                color="primary"
                sx={{ mr: 2 }}
              >
                <SelectAllIcon />
              </Badge>
              
              <Typography variant="subtitle2" sx={{ flex: 1 }}>
                {selectedUserIds.length} user{selectedUserIds.length !== 1 ? 's' : ''} selected
              </Typography>

              <Stack direction="row" spacing={1}>
                <Button
                  size="small"
                  startIcon={<BulkDeactivateIcon />}
                  onClick={() => handleBulkOperation('deactivate')}
                  sx={{ color: 'warning.main' }}
                >
                  Deactivate
                </Button>
                
                <Button
                  size="small"
                  startIcon={<BulkDeleteIcon />}
                  onClick={() => handleBulkOperation('delete')}
                  sx={{ color: 'error.main' }}
                >
                  Delete
                </Button>
                
                <Button
                  size="small"
                  startIcon={<DeleteForeverIcon />}
                  onClick={() => handleBulkOperation('permanent_delete')}
                  sx={{ color: 'error.dark' }}
                >
                  Permanent Delete
                </Button>
                
                <Button
                  size="small"
                  startIcon={<BulkRoleIcon />}
                  onClick={() => handleBulkOperation('role_change')}
                  sx={{ color: 'info.main' }}
                >
                  Change Role
                </Button>
                
                <IconButton
                  size="small"
                  onClick={clearSelection}
                  sx={{ ml: 1 }}
                >
                  <ClearIcon />
                </IconButton>
              </Stack>
            </Toolbar>
            
            {bulkProgress && <LinearProgress />}
          </Paper>
        )}
        
        <CardContent sx={{ p: 0 }}>
          <DataGrid
            rows={filteredUsers}
            columns={columns}
            loading={isLoading}
            pageSizeOptions={[10, 25, 50]}
            initialState={{
              pagination: { paginationModel: { pageSize: 10 } },
            }}
            disableRowSelectionOnClick
            sx={{
              border: 'none',
              '& .MuiDataGrid-columnHeaders': {
                backgroundColor: '#f8fafc',
                borderBottom: '1px solid #e2e8f0',
                '& .MuiDataGrid-columnHeader': {
                  fontWeight: 600,
                  fontSize: '14px',
                  color: '#475569',
                },
              },
              '& .MuiDataGrid-cell': {
                borderBottom: '1px solid #f1f5f9',
                fontSize: '14px',
              },
              '& .MuiDataGrid-row:hover': {
                backgroundColor: '#f8fafc',
              },
              minHeight: 400,
            }}
          />
        </CardContent>
      </Card>

      {/* Create User Dialog */}
      <Dialog 
        open={createDialogOpen} 
        onClose={() => setCreateDialogOpen(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: { borderRadius: 2 }
        }}
      >
        <DialogTitle sx={{ fontWeight: 600, fontSize: '20px' }}>
          Create New User
        </DialogTitle>
        <DialogContent>
          <Stack spacing={3} sx={{ mt: 1 }}>
            <TextField
              label="Username"
              fullWidth
              value={createForm.username}
              onChange={(e) => {
                setCreateForm({ ...createForm, username: e.target.value });
                if (createFormErrors.username) {
                  setCreateFormErrors({ ...createFormErrors, username: undefined });
                }
              }}
              variant="outlined"
              error={!!createFormErrors.username}
              helperText={createFormErrors.username}
              placeholder="Enter unique username"
            />
            <TextField
              label="Full Name"
              fullWidth
              value={createForm.full_name}
              onChange={(e) => {
                setCreateForm({ ...createForm, full_name: e.target.value });
                if (createFormErrors.full_name) {
                  setCreateFormErrors({ ...createFormErrors, full_name: undefined });
                }
              }}
              variant="outlined"
              error={!!createFormErrors.full_name}
              helperText={createFormErrors.full_name}
              placeholder="Enter full name"
            />
            <TextField
              label="Email"
              type="email"
              fullWidth
              value={createForm.email}
              onChange={(e) => {
                setCreateForm({ ...createForm, email: e.target.value });
                if (createFormErrors.email) {
                  setCreateFormErrors({ ...createFormErrors, email: undefined });
                }
              }}
              variant="outlined"
              error={!!createFormErrors.email}
              helperText={createFormErrors.email}
              placeholder="Enter email address"
            />
            <TextField
              label="Password"
              type="password"
              fullWidth
              value={createForm.password}
              onChange={(e) => {
                setCreateForm({ ...createForm, password: e.target.value });
                if (createFormErrors.password) {
                  setCreateFormErrors({ ...createFormErrors, password: undefined });
                }
              }}
              variant="outlined"
              error={!!createFormErrors.password}
              helperText={createFormErrors.password || "Minimum 8 characters with uppercase, lowercase, and number"}
              placeholder="Enter secure password"
            />
            <FormControl fullWidth>
              <InputLabel>Role</InputLabel>
              <Select
                value={createForm.role}
                onChange={(e) => setCreateForm({ ...createForm, role: e.target.value as User['role'] })}
                label="Role"
              >
                <MenuItem value="staff">Staff</MenuItem>
                <MenuItem value="admin">Admin</MenuItem>
                <MenuItem value="alumnus">Alumnus</MenuItem>
                <MenuItem value="driver">Driver</MenuItem>
              </Select>
            </FormControl>
            <FormControlLabel
              control={
                <Switch
                  checked={createForm.is_active}
                  onChange={(e) => setCreateForm({ ...createForm, is_active: e.target.checked })}
                />
              }
              label="Active User"
            />
          </Stack>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setCreateDialogOpen(false)} sx={{ textTransform: 'none' }}>
            Cancel
          </Button>
          <Button 
            variant="contained" 
            onClick={handleCreateUser}
            disabled={createUserMutation.isPending}
            sx={{ textTransform: 'none', fontWeight: 600 }}
          >
            {createUserMutation.isPending ? 'Creating...' : 'Create User'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Edit User Dialog */}
      <Dialog 
        open={editDialogOpen} 
        onClose={() => setEditDialogOpen(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: { borderRadius: 2 }
        }}
      >
        <DialogTitle sx={{ fontWeight: 600, fontSize: '20px' }}>
          Edit User: {selectedUser?.full_name}
        </DialogTitle>
        <DialogContent>
          <Stack spacing={3} sx={{ mt: 1 }}>
            <TextField
              label="Full Name"
              fullWidth
              value={editForm.full_name || ''}
              onChange={(e) => {
                setEditForm({ ...editForm, full_name: e.target.value });
                if (editFormErrors.full_name) {
                  setEditFormErrors({ ...editFormErrors, full_name: undefined });
                }
              }}
              variant="outlined"
              error={!!editFormErrors.full_name}
              helperText={editFormErrors.full_name}
              placeholder="Enter full name"
            />
            <TextField
              label="Email"
              type="email"
              fullWidth
              value={editForm.email || ''}
              onChange={(e) => {
                setEditForm({ ...editForm, email: e.target.value });
                if (editFormErrors.email) {
                  setEditFormErrors({ ...editFormErrors, email: undefined });
                }
              }}
              variant="outlined"
              error={!!editFormErrors.email}
              helperText={editFormErrors.email}
              placeholder="Enter email address"
            />
            <FormControl fullWidth>
              <InputLabel>Role</InputLabel>
              <Select
                value={editForm.role || ''}
                onChange={(e) => setEditForm({ ...editForm, role: e.target.value as User['role'] })}
                label="Role"
              >
                <MenuItem value="staff">Staff</MenuItem>
                <MenuItem value="admin">Admin</MenuItem>
                <MenuItem value="alumnus">Alumnus</MenuItem>
                <MenuItem value="driver">Driver</MenuItem>
              </Select>
            </FormControl>
            <FormControlLabel
              control={
                <Switch
                  checked={editForm.is_active ?? true}
                  onChange={(e) => setEditForm({ ...editForm, is_active: e.target.checked })}
                />
              }
              label="Active User"
            />
          </Stack>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setEditDialogOpen(false)} sx={{ textTransform: 'none' }}>
            Cancel
          </Button>
          <Button 
            variant="contained" 
            onClick={handleUpdateUser}
            disabled={updateUserMutation.isPending}
            sx={{ textTransform: 'none', fontWeight: 600 }}
          >
            {updateUserMutation.isPending ? 'Updating...' : 'Update User'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Confirmation Dialog */}
      <Dialog
        open={confirmDialog.open}
        onClose={() => setConfirmDialog({ ...confirmDialog, open: false })}
        maxWidth="sm"
        fullWidth
        PaperProps={{
          sx: { borderRadius: 2 }
        }}
      >
        <DialogTitle sx={{ fontWeight: 600, fontSize: '18px' }}>
          {confirmDialog.title}
        </DialogTitle>
        <DialogContent>
          <Typography variant="body1" color="text.secondary">
            {confirmDialog.message}
          </Typography>
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button 
            onClick={() => setConfirmDialog({ ...confirmDialog, open: false })} 
            sx={{ textTransform: 'none' }}
          >
            Cancel
          </Button>
          {confirmDialog.type === 'deactivate' ? (
            <Button 
              variant="contained" 
              color="warning"
              onClick={confirmDialog.onConfirm}
              disabled={deleteUserMutation.isPending}
              sx={{ textTransform: 'none', fontWeight: 600 }}
            >
              {deleteUserMutation.isPending ? 'Deactivating...' : 'Deactivate User'}
            </Button>
          ) : confirmDialog.type === 'delete' ? (
            <Button 
              variant="contained" 
              color="error"
              onClick={confirmDialog.onConfirm}
              disabled={deleteUserPermanentMutation.isPending}
              sx={{ textTransform: 'none', fontWeight: 600 }}
            >
              {deleteUserPermanentMutation.isPending ? 'Deleting...' : 'Delete Permanently'}
            </Button>
          ) : (
            <Button 
              variant="contained" 
              color="primary"
              onClick={confirmDialog.onConfirm}
              sx={{ textTransform: 'none', fontWeight: 600 }}
            >
              Confirm
            </Button>
          )}
        </DialogActions>
      </Dialog>

      {/* Bulk Operations Confirmation Dialog */}
      <Dialog 
        open={bulkDialogOpen} 
        onClose={() => setBulkDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle sx={{ fontWeight: 600, fontSize: '18px' }}>
          Confirm Bulk Operation
        </DialogTitle>
        <DialogContent>
          <Typography variant="body1" gutterBottom>
            {bulkOperation === 'deactivate' && `Are you sure you want to deactivate ${selectedUserIds.length} selected user${selectedUserIds.length !== 1 ? 's' : ''}?`}
            {bulkOperation === 'delete' && `Are you sure you want to delete ${selectedUserIds.length} selected user${selectedUserIds.length !== 1 ? 's' : ''}? This will deactivate them but they can be restored.`}
            {bulkOperation === 'permanent_delete' && `Are you sure you want to PERMANENTLY delete ${selectedUserIds.length} selected user${selectedUserIds.length !== 1 ? 's' : ''}? This action cannot be undone!`}
            {bulkOperation === 'role_change' && `Are you sure you want to change the role of ${selectedUserIds.length} selected user${selectedUserIds.length !== 1 ? 's' : ''} to ${roleConfig[bulkRoleChange]?.label}?`}
          </Typography>
          
          {bulkOperation === 'role_change' && (
            <Box sx={{ mt: 2 }}>
              <FormControl fullWidth size="small">
                <InputLabel>New Role</InputLabel>
                <Select
                  value={bulkRoleChange}
                  onChange={(e) => setBulkRoleChange(e.target.value as User['role'])}
                  label="New Role"
                >
                  {Object.entries(roleConfig).map(([key, config]) => (
                    <MenuItem key={key} value={key}>
                      <Box display="flex" alignItems="center" gap={1}>
                        {config.icon}
                        {config.label}
                      </Box>
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Box>
          )}
          
          {(bulkOperation === 'permanent_delete') && (
            <Alert severity="error" sx={{ mt: 2 }}>
              <Typography variant="body2">
                <strong>Warning:</strong> Permanent deletion cannot be undone. All user data will be permanently removed from the system.
              </Typography>
            </Alert>
          )}
        </DialogContent>
        <DialogActions sx={{ p: 3 }}>
          <Button 
            onClick={() => setBulkDialogOpen(false)}
            disabled={bulkProgress}
          >
            Cancel
          </Button>
          <Button 
            variant="contained" 
            color={
              bulkOperation === 'permanent_delete' ? 'error' : 
              bulkOperation === 'delete' ? 'error' :
              bulkOperation === 'deactivate' ? 'warning' : 'primary'
            }
            onClick={confirmBulkOperation}
            disabled={bulkProgress}
            sx={{ textTransform: 'none', fontWeight: 600 }}
          >
            {bulkProgress ? 'Processing...' : `Confirm ${bulkOperation === 'permanent_delete' ? 'Permanent Delete' : bulkOperation === 'role_change' ? 'Role Change' : bulkOperation ? bulkOperation.charAt(0).toUpperCase() + bulkOperation.slice(1) : 'Operation'}`}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Snackbar for notifications */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={6000}
        onClose={() => setSnackbar({ ...snackbar, open: false })}
      >
        <Alert severity={snackbar.severity} onClose={() => setSnackbar({ ...snackbar, open: false })}>
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default UserManagement;