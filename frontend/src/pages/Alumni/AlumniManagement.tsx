import { useState } from 'react';
import {
  Box,
  Typography,
  Button,
  Card,
  CardContent,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Chip,
  IconButton,
  Toolbar,
  Tooltip,
  Alert,
  CircularProgress,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Menu,
  ListItemText,
  ListItemIcon,
} from '@mui/material';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  Download as DownloadIcon,
  Upload as UploadIcon,
  Search as SearchIcon,
  Refresh as RefreshIcon,
  Web as WebIcon,
  TableChart as ExcelIcon,
  Description as CsvIcon,
} from '@mui/icons-material';
import { DataGrid } from '@mui/x-data-grid';
import type { GridColDef } from '@mui/x-data-grid';
import { useAlumni, useCreateAlumni, useUpdateAlumni, useDeleteAlumni, useAlumniStats, useExportAlumni } from '../../hooks/useAlumni';
import { webMiningService } from '../../services/webMiningService';
import type { Alumni, CreateAlumniRequest } from '../../services';

const AlumniManagement = () => {
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(25);
  const [searchQuery, setSearchQuery] = useState('');
  const [openDialog, setOpenDialog] = useState(false);
  const [editingAlumni, setEditingAlumni] = useState<Alumni | null>(null);
  const [webMiningLoading, setWebMiningLoading] = useState<{ [key: string]: boolean }>({});
  const [webMiningSuccess, setWebMiningSuccess] = useState<string | null>(null);
  const [alumniSuccess, setAlumniSuccess] = useState<string | null>(null);
  const [selectedFaculty, setSelectedFaculty] = useState<string>('');
  const [exportMenuAnchor, setExportMenuAnchor] = useState<null | HTMLElement>(null);
  const [formData, setFormData] = useState<CreateAlumniRequest>({
    student_id: '',
    full_name: '',
    email: '',
    phone: '',
    graduation_year: new Date().getFullYear(),
    degree: '',
    department: '',
    current_company: '',
    current_position: '',
    location: '',
    linkedin_url: '',
    facebook_url: '',
    twitter_url: '',
  });

  // Query hooks
  const { 
    data: alumniData, 
    isLoading, 
    error, 
    refetch 
  } = useAlumni({ 
    page: page + 1, 
    per_page: pageSize, 
    search: searchQuery || undefined 
  });

  const { data: statsData } = useAlumniStats();
  const createMutation = useCreateAlumni();
  const updateMutation = useUpdateAlumni();
  const deleteMutation = useDeleteAlumni();
  const exportMutation = useExportAlumni();

  // Dropdown options (matching mobile app)
  const faculties = [
    'Faculty of Science',
    'Faculty of Engineering', 
    'Faculty of Arts',
    'Faculty of Business',
    'Faculty of Medicine',
    'Faculty of Law',
    'Faculty of Education',
    'Faculty of Information Technology',
    'Faculty of Social Sciences',
    'Faculty of Agriculture',
  ];

  const departmentsByFaculty: Record<string, string[]> = {
    'Faculty of Science': [
      'Computer Science',
      'Mathematics', 
      'Physics',
      'Chemistry',
      'Biology',
      'Statistics',
    ],
    'Faculty of Engineering': [
      'Software Engineering',
      'Civil Engineering',
      'Mechanical Engineering', 
      'Electrical Engineering',
      'Chemical Engineering',
      'Industrial Engineering',
    ],
    'Faculty of Arts': [
      'English Literature',
      'History',
      'Philosophy',
      'Fine Arts',
      'Music',
      'Languages',
    ],
    'Faculty of Business': [
      'Business Administration',
      'Accounting',
      'Marketing',
      'Finance',
      'Human Resources',
      'International Business',
    ],
    'Faculty of Information Technology': [
      'Information Systems',
      'Computer Engineering',
      'Data Science',
      'Cybersecurity',
      'Software Development',
    ],
  };

  const degrees = [
    'Bachelor of Science (BSc)',
    'Bachelor of Engineering (BEng)',
    'Bachelor of Arts (BA)', 
    'Bachelor of Business Administration (BBA)',
    'Bachelor of Information Technology (BIT)',
    'Master of Science (MSc)',
    'Master of Engineering (MEng)',
    'Master of Arts (MA)',
    'Master of Business Administration (MBA)',
    'Doctor of Philosophy (PhD)',
  ];

  const employmentStatuses = [
    'Employed',
    'Self-Employed', 
    'Unemployed',
    'Student',
    'Retired',
  ];

  const graduationYears = Array.from({ length: 50 }, (_, i) => new Date().getFullYear() - i);

  // Helper function to find faculty for a department
  const findFacultyForDepartment = (department: string): string => {
    for (const [faculty, departments] of Object.entries(departmentsByFaculty)) {
      if (departments.includes(department)) {
        return faculty;
      }
    }
    return '';
  };

  // Data grid columns
  const columns: GridColDef[] = [
    { field: 'student_id', headerName: 'Student ID', width: 120 },
    { field: 'full_name', headerName: 'Full Name', width: 200 },
    { field: 'email', headerName: 'Email', width: 250 },
    { field: 'graduation_year', headerName: 'Graduation', width: 120 },
    { field: 'degree', headerName: 'Degree', width: 150 },
    { field: 'department', headerName: 'Department', width: 150 },
    { 
      field: 'current_company', 
      headerName: 'Company', 
      width: 180,
      renderCell: (params) => params.value || 'N/A'
    },
    { 
      field: 'current_position', 
      headerName: 'Position', 
      width: 150,
      renderCell: (params) => params.value || 'N/A'
    },
    {
      field: 'is_active',
      headerName: 'Status',
      width: 100,
      renderCell: (params) => (
        <Chip
          label={params.value ? 'Active' : 'Inactive'}
          color={params.value ? 'success' : 'default'}
          size="small"
        />
      ),
    },
    {
      field: 'actions',
      headerName: 'Actions',
      width: 180,
      sortable: false,
      renderCell: (params) => (
        <Box>
          <Tooltip title="Edit">
            <IconButton
              size="small"
              onClick={() => handleEdit(params.row)}
            >
              <EditIcon />
            </IconButton>
          </Tooltip>
          <Tooltip title="Web Mining">
            <IconButton
              size="small"
              onClick={() => handleWebMining(params.row)}
              color="primary"
              disabled={webMiningLoading[params.row.student_id]}
            >
              {webMiningLoading[params.row.student_id] ? (
                <CircularProgress size={20} />
              ) : (
                <WebIcon />
              )}
            </IconButton>
          </Tooltip>
          <Tooltip title="Delete">
            <IconButton
              size="small"
              onClick={() => handleDelete(params.row.id)}
              color="error"
            >
              <DeleteIcon />
            </IconButton>
          </Tooltip>
        </Box>
      ),
    },
  ];

  // Handlers
  const handleEdit = (alumni: Alumni) => {
    setEditingAlumni(alumni);
    setFormData({
      student_id: alumni.student_id,
      full_name: alumni.full_name,
      email: alumni.email,
      phone: alumni.phone || '',
      graduation_year: alumni.graduation_year,
      degree: alumni.degree,
      department: alumni.department,
      current_company: alumni.current_company || '',
      current_position: alumni.current_position || '',
      location: alumni.location || '',
      linkedin_url: alumni.linkedin_url || '',
      facebook_url: alumni.facebook_url || '',
      twitter_url: alumni.twitter_url || '',
    });
    // Set the faculty based on the department
    setSelectedFaculty(findFacultyForDepartment(alumni.department));
    setOpenDialog(true);
  };

  const handleAdd = () => {
    setEditingAlumni(null);
    setFormData({
      student_id: '',
      full_name: '',
      email: '',
      phone: '',
      graduation_year: new Date().getFullYear(),
      degree: '',
      department: '',
      current_company: '',
      current_position: '',
      location: '',
      linkedin_url: '',
      facebook_url: '',
      twitter_url: '',
    });
    setSelectedFaculty(''); // Reset faculty selection
    setOpenDialog(true);
  };

  const handleDelete = async (id: number) => {
    if (window.confirm('Are you sure you want to delete this alumni record?')) {
      try {
        await deleteMutation.mutateAsync(id);
      } catch (error) {
        console.error('Delete failed:', error);
      }
    }
  };

  const handleSubmit = async () => {
    try {
      if (editingAlumni) {
        await updateMutation.mutateAsync({
          id: editingAlumni.alumni_id,
          data: formData,
        });
        setAlumniSuccess(`Alumni "${formData.full_name}" updated successfully!`);
      } else {
        await createMutation.mutateAsync(formData);
        setAlumniSuccess(`Alumni "${formData.full_name}" created successfully!`);
      }
      setOpenDialog(false);
      
      // Auto-hide success message after 5 seconds
      setTimeout(() => setAlumniSuccess(null), 5000);
    } catch (error) {
      console.error('Submit failed:', error);
    }
  };

  const handleInputChange = (field: keyof CreateAlumniRequest, value: string | number) => {
    setFormData(prev => ({
      ...prev,
      [field]: value,
    }));
  };

  const handleExport = async (format: 'csv' | 'xlsx' = 'csv') => {
    try {
      await exportMutation.mutateAsync(format);
      setExportMenuAnchor(null); // Close menu after export
    } catch (error) {
      console.error('Export failed:', error);
    }
  };

  const handleExportMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
    setExportMenuAnchor(event.currentTarget);
  };

  const handleExportMenuClose = () => {
    setExportMenuAnchor(null);
  };

  const handleWebMining = async (alumni: Alumni) => {
    const alumniId = alumni.student_id;
    setWebMiningLoading(prev => ({ ...prev, [alumniId]: true }));
    setWebMiningSuccess(null);
    
    try {
      const result = await webMiningService.searchAlumni(alumniId);
      console.log('Web mining initiated:', result);
      setWebMiningSuccess(`Web mining initiated for ${alumni.full_name}. Check the Web Mining dashboard for results.`);
      
      // Auto-hide success message after 5 seconds
      setTimeout(() => setWebMiningSuccess(null), 5000);
    } catch (error) {
      console.error('Web mining failed:', error);
      alert(`Web mining failed for ${alumni.full_name}. Please try again.`);
    } finally {
      setWebMiningLoading(prev => ({ ...prev, [alumniId]: false }));
    }
  };

  const handleImport = () => {
    // Create a file input element
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.csv,.xlsx';
    input.onchange = async (e) => {
      const file = (e.target as HTMLInputElement).files?.[0];
      if (file) {
        // TODO: Implement import functionality
        console.log('Import file:', file.name);
      }
    };
    input.click();
  };

  return (
    <Box sx={{ flexGrow: 1, p: 3 }}>
      <Typography variant="h4" component="h1" gutterBottom>
        Alumni Management
      </Typography>

      {/* Web Mining Success Alert */}
      {webMiningSuccess && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setWebMiningSuccess(null)}>
          {webMiningSuccess}
        </Alert>
      )}

      {/* Alumni Operation Success Alert */}
      {alumniSuccess && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setAlumniSuccess(null)}>
          {alumniSuccess}
        </Alert>
      )}

      {/* Statistics Cards */}
      {statsData && (
        <Box sx={{ display: 'flex', gap: 3, mb: 3, flexWrap: 'wrap' }}>
          <Card sx={{ minWidth: 200, flex: 1 }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Total Alumni
              </Typography>
              <Typography variant="h5">
                {statsData.total_alumni || 0}
              </Typography>
            </CardContent>
          </Card>
          <Card sx={{ minWidth: 200, flex: 1 }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Recent Alumni (30 days)
              </Typography>
              <Typography variant="h5">
                {statsData.recent_alumni_30_days || 0}
              </Typography>
            </CardContent>
          </Card>
          <Card sx={{ minWidth: 200, flex: 1 }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Faculties
              </Typography>
              <Typography variant="h5">
                {statsData.faculty_distribution?.length || 0}
              </Typography>
            </CardContent>
          </Card>
          <Card sx={{ minWidth: 200, flex: 1 }}>
            <CardContent>
              <Typography color="textSecondary" gutterBottom>
                Graduation Years
              </Typography>
              <Typography variant="h5">
                {statsData.graduation_year_distribution?.length || 0}
              </Typography>
            </CardContent>
          </Card>
        </Box>
      )}

      {/* Toolbar */}
      <Card sx={{ mb: 2 }}>
        <Toolbar>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, flexGrow: 1 }}>
            <TextField
              size="small"
              placeholder="Search alumni..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              InputProps={{
                startAdornment: <SearchIcon sx={{ mr: 1, color: 'text.secondary' }} />,
              }}
              sx={{ minWidth: 300 }}
            />
            <Button
              variant="contained"
              startIcon={<AddIcon />}
              onClick={handleAdd}
            >
              Add Alumni
            </Button>
          </Box>
          <Box sx={{ display: 'flex', gap: 1 }}>
            <Tooltip title="Refresh">
              <IconButton onClick={() => refetch()}>
                <RefreshIcon />
              </IconButton>
            </Tooltip>
            <Tooltip title="Export">
              <IconButton onClick={handleExportMenuOpen}>
                <DownloadIcon />
              </IconButton>
            </Tooltip>
            <Menu
              anchorEl={exportMenuAnchor}
              open={Boolean(exportMenuAnchor)}
              onClose={handleExportMenuClose}
            >
              <MenuItem onClick={() => handleExport('csv')}>
                <ListItemIcon>
                  <CsvIcon fontSize="small" />
                </ListItemIcon>
                <ListItemText>Export as CSV</ListItemText>
              </MenuItem>
              <MenuItem onClick={() => handleExport('xlsx')}>
                <ListItemIcon>
                  <ExcelIcon fontSize="small" />
                </ListItemIcon>
                <ListItemText>Export as Excel</ListItemText>
              </MenuItem>
            </Menu>
            <Tooltip title="Import">
              <IconButton onClick={handleImport}>
                <UploadIcon />
              </IconButton>
            </Tooltip>
          </Box>
        </Toolbar>
      </Card>

      {/* Error Display */}
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          Failed to load alumni data. Please try again.
        </Alert>
      )}

      {/* Data Grid */}
      <Card>
        <Box sx={{ height: 600 }}>
          <DataGrid
            rows={alumniData?.alumni || []}
            columns={columns}
            loading={isLoading}
            getRowId={(row) => row.alumni_id}
            paginationModel={{ page, pageSize }}
            onPaginationModelChange={(model) => {
              setPage(model.page);
              setPageSize(model.pageSize);
            }}
            pageSizeOptions={[10, 25, 50, 100]}
            checkboxSelection
            disableRowSelectionOnClick
            sx={{
              '& .MuiDataGrid-root': {
                border: 'none',
              },
            }}
          />
        </Box>
      </Card>

      {/* Create/Edit Dialog */}
      <Dialog open={openDialog} onClose={() => setOpenDialog(false)} maxWidth="md" fullWidth>
        <DialogTitle>
          {editingAlumni ? 'Edit Alumni' : 'Add Alumni'}
        </DialogTitle>
        <DialogContent>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3, mt: 1 }}>
            <Box sx={{ display: 'flex', gap: 2 }}>
              <TextField
                label="Student ID"
                value={formData.student_id}
                onChange={(e) => handleInputChange('student_id', e.target.value)}
                fullWidth
                required
              />
              <TextField
                label="Full Name"
                value={formData.full_name}
                onChange={(e) => handleInputChange('full_name', e.target.value)}
                fullWidth
                required
              />
            </Box>
            <Box sx={{ display: 'flex', gap: 2 }}>
              <TextField
                label="Email"
                type="email"
                value={formData.email}
                onChange={(e) => handleInputChange('email', e.target.value)}
                fullWidth
                required
              />
              <TextField
                label="Phone"
                value={formData.phone}
                onChange={(e) => handleInputChange('phone', e.target.value)}
                fullWidth
              />
            </Box>
            <Box sx={{ display: 'flex', gap: 2 }}>
              <FormControl fullWidth required>
                <InputLabel>Graduation Year</InputLabel>
                <Select
                  value={formData.graduation_year}
                  label="Graduation Year"
                  onChange={(e) => handleInputChange('graduation_year', Number(e.target.value))}
                >
                  {graduationYears.map((year) => (
                    <MenuItem key={year} value={year}>
                      {year}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <FormControl fullWidth required>
                <InputLabel>Degree</InputLabel>
                <Select
                  value={formData.degree}
                  label="Degree"
                  onChange={(e) => handleInputChange('degree', e.target.value)}
                >
                  {degrees.map((degree) => (
                    <MenuItem key={degree} value={degree}>
                      {degree}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Box>
            <Box sx={{ display: 'flex', gap: 2 }}>
              <FormControl fullWidth>
                <InputLabel>Faculty</InputLabel>
                <Select
                  value={selectedFaculty}
                  label="Faculty"
                  onChange={(e) => {
                    const faculty = e.target.value;
                    setSelectedFaculty(faculty);
                    // Reset department when faculty changes
                    if (formData.department && !departmentsByFaculty[faculty]?.includes(formData.department)) {
                      handleInputChange('department', '');
                    }
                  }}
                >
                  {faculties.map((faculty) => (
                    <MenuItem key={faculty} value={faculty}>
                      {faculty}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <FormControl fullWidth required>
                <InputLabel>Department</InputLabel>
                <Select
                  value={formData.department}
                  label="Department"
                  onChange={(e) => handleInputChange('department', e.target.value)}
                  disabled={!selectedFaculty}
                >
                  {selectedFaculty && departmentsByFaculty[selectedFaculty]?.map((dept) => (
                    <MenuItem key={dept} value={dept}>
                      {dept}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Box>
            <Box sx={{ display: 'flex', gap: 2 }}>
              <FormControl fullWidth>
                <InputLabel>Employment Status</InputLabel>
                <Select
                  value={formData.current_position || ''}
                  label="Employment Status"
                  onChange={(e) => handleInputChange('current_position', e.target.value)}
                >
                  {employmentStatuses.map((status) => (
                    <MenuItem key={status} value={status}>
                      {status}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              <TextField
                label="Current Company"
                value={formData.current_company}
                onChange={(e) => handleInputChange('current_company', e.target.value)}
                fullWidth
              />
            </Box>
            <Box sx={{ display: 'flex', gap: 2 }}>
              <TextField
                label="Current Position"
                value={formData.current_position}
                onChange={(e) => handleInputChange('current_position', e.target.value)}
                fullWidth
              />
              <TextField
                label="Location"
                value={formData.location}
                onChange={(e) => handleInputChange('location', e.target.value)}
                fullWidth
              />
            </Box>
            <TextField
              label="LinkedIn URL"
              value={formData.linkedin_url}
              onChange={(e) => handleInputChange('linkedin_url', e.target.value)}
              fullWidth
            />
            <Box sx={{ display: 'flex', gap: 2 }}>
              <TextField
                label="Facebook URL"
                value={formData.facebook_url}
                onChange={(e) => handleInputChange('facebook_url', e.target.value)}
                fullWidth
              />
              <TextField
                label="Twitter URL"
                value={formData.twitter_url}
                onChange={(e) => handleInputChange('twitter_url', e.target.value)}
                fullWidth
              />
            </Box>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpenDialog(false)}>
            Cancel
          </Button>
          <Button
            onClick={handleSubmit}
            variant="contained"
            disabled={createMutation.isPending || updateMutation.isPending}
            startIcon={
              (createMutation.isPending || updateMutation.isPending) && (
                <CircularProgress size={16} />
              )
            }
          >
            {editingAlumni ? 'Update' : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default AlumniManagement;