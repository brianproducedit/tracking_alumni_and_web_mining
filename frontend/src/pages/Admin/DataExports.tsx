import { useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  TextField,
  Switch,
  FormControlLabel,
  Alert,
  CircularProgress,
  Divider,
  Chip
} from '@mui/material';
import {
  Download,
  Description,
  TableChart,
  PictureAsPdf
} from '@mui/icons-material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import { apiClient } from '../../services/apiClient';

// Interface for export request data structure
// interface ExportRequest {
//   type: 'audit-logs' | 'alumni' | 'web-mining' | 'system-report';
//   format: 'csv' | 'excel' | 'pdf';
//   filters: {
//     startDate?: Date;
//     endDate?: Date;
//     userId?: number;
//     action?: string;
//     graduationYear?: number;
//     department?: string;
//     includeContacts?: boolean;
//     sourceType?: string;
//     successOnly?: boolean;
//   };
// }

// Simple Grid replacement using Box
const Grid: React.FC<{
  container?: boolean;
  item?: boolean;
  spacing?: number;
  xs?: number;
  sm?: number;
  md?: number;
  children: React.ReactNode;
}> = ({ container, item, spacing, xs, sm, md, children }) => {
  if (container) {
    return (
      <Box display="flex" gap={spacing || 2} flexWrap="wrap">
        {children}
      </Box>
    );
  }
  if (item) {
    return (
      <Box sx={{ flex: md === 8 ? 2 : 1, minWidth: md === 4 ? 300 : xs === 12 ? '100%' : sm === 6 ? 250 : 200 }}>
        {children}
      </Box>
    );
  }
  return <Box>{children}</Box>;
};

const ExportCard: React.FC<{
  title: string;
  description: string;
  icon: React.ReactNode;
  formats: string[];
  onExport: (format: string) => void;
  loading?: boolean;
}> = ({ title, description, icon, formats, onExport, loading = false }) => (
  <Card sx={{ height: '100%' }}>
    <CardContent>
      <Box display="flex" alignItems="center" mb={2}>
        {icon}
        <Typography variant="h6" component="h3" sx={{ ml: 1 }}>
          {title}
        </Typography>
      </Box>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        {description}
      </Typography>
      <Box display="flex" gap={1} flexWrap="wrap">
        {formats.map((format) => (
          <Button
            key={format}
            variant="outlined"
            size="small"
            startIcon={loading ? <CircularProgress size={16} /> : <Download />}
            onClick={() => onExport(format)}
            disabled={loading}
          >
            {format.toUpperCase()}
          </Button>
        ))}
      </Box>
    </CardContent>
  </Card>
);

const DataExports: React.FC = () => {
  const [loading, setLoading] = useState<{ [key: string]: boolean }>({});
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  
  // Filter states
  const [auditFilters, setAuditFilters] = useState({
    startDate: null as Date | null,
    endDate: null as Date | null,
    userId: '',
    action: ''
  });
  
  const [alumniFilters, setAlumniFilters] = useState({
    graduationYear: '',
    department: '',
    includeContacts: true
  });
  
  const [webMiningFilters, setWebMiningFilters] = useState({
    startDate: null as Date | null,
    endDate: null as Date | null,
    sourceType: '',
    successOnly: false
  });

  const handleExport = async (type: string, format: string) => {
    const exportKey = `${type}-${format}`;
    setLoading({ ...loading, [exportKey]: true });
    setError(null);
    setSuccess(null);

    try {
      let url = '';
      let params: any = {};

      switch (type) {
        case 'audit-logs':
          url = `/exports/audit-logs/${format}`;
          if (auditFilters.startDate) params.start_date = auditFilters.startDate.toISOString();
          if (auditFilters.endDate) params.end_date = auditFilters.endDate.toISOString();
          if (auditFilters.userId) params.user_id = auditFilters.userId;
          if (auditFilters.action) params.action = auditFilters.action;
          break;
          
        case 'alumni':
          url = `/exports/alumni/${format}`;
          if (alumniFilters.graduationYear) params.graduation_year = alumniFilters.graduationYear;
          if (alumniFilters.department) params.department = alumniFilters.department;
          if (format !== 'pdf') params.include_contacts = alumniFilters.includeContacts;
          break;
          
        case 'web-mining':
          url = `/exports/web-mining/csv`;
          if (webMiningFilters.startDate) params.start_date = webMiningFilters.startDate.toISOString();
          if (webMiningFilters.endDate) params.end_date = webMiningFilters.endDate.toISOString();
          if (webMiningFilters.sourceType) params.source_type = webMiningFilters.sourceType;
          params.success_only = webMiningFilters.successOnly;
          break;
          
        case 'system-report':
          url = '/exports/system-report/pdf';
          break;
      }

      const response = await apiClient.get(url, {
        params,
        responseType: 'blob'
      });

      // Create download link
      const blob = new Blob([response.data]);
      const downloadUrl = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = downloadUrl;
      
      // Extract filename from response headers or create default
      const contentDisposition = response.headers['content-disposition'];
      let filename = `export_${type}_${format}_${new Date().toISOString().split('T')[0]}`;
      if (contentDisposition) {
        const filenameMatch = contentDisposition.match(/filename="(.+)"/);
        if (filenameMatch) {
          filename = filenameMatch[1];
        }
      } else {
        filename += `.${format === 'excel' ? 'xlsx' : format}`;
      }
      
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(downloadUrl);

      setSuccess(`${type} data exported successfully as ${format.toUpperCase()}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || `Failed to export ${type} data`);
    } finally {
      setLoading({ ...loading, [exportKey]: false });
    }
  };

  return (
    <LocalizationProvider dateAdapter={AdapterDateFns}>
      <Box>
        <Typography variant="h4" component="h1" gutterBottom>
          Data Exports
        </Typography>
        <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
          Export system data in various formats for analysis, reporting, or backup purposes.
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

        {/* Audit Logs Export */}
        <Box sx={{ mb: 4 }}>
          <Typography variant="h5" component="h2" gutterBottom>
            Audit Logs
          </Typography>
          <Box display="flex" gap={3} flexWrap="wrap">
            <Box sx={{ flex: 2, minWidth: 400 }}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Filter Options
                  </Typography>
                  <Box display="flex" flexDirection="column" gap={2}>
                    <Box display="flex" gap={2} flexWrap="wrap">
                      <Box sx={{ flex: 1, minWidth: 200 }}>
                        <DatePicker
                          label="Start Date"
                          value={auditFilters.startDate}
                          onChange={(date) => setAuditFilters({ ...auditFilters, startDate: date })}
                          slotProps={{ textField: { fullWidth: true, size: 'small' } }}
                        />
                      </Box>
                      <Box sx={{ flex: 1, minWidth: 200 }}>
                        <DatePicker
                          label="End Date"
                          value={auditFilters.endDate}
                          onChange={(date) => setAuditFilters({ ...auditFilters, endDate: date })}
                          slotProps={{ textField: { fullWidth: true, size: 'small' } }}
                        />
                      </Box>
                    </Box>
                    <Box display="flex" gap={2} flexWrap="wrap">
                      <Box sx={{ flex: 1, minWidth: 200 }}>
                        <TextField
                          label="User ID"
                          type="number"
                          fullWidth
                          size="small"
                          value={auditFilters.userId}
                          onChange={(e) => setAuditFilters({ ...auditFilters, userId: e.target.value })}
                        />
                      </Box>
                      <Box sx={{ flex: 1, minWidth: 200 }}>
                        <FormControl fullWidth size="small">
                          <InputLabel>Action</InputLabel>
                        <Select
                          value={auditFilters.action}
                          label="Action"
                          onChange={(e) => setAuditFilters({ ...auditFilters, action: e.target.value })}
                        >
                          <MenuItem value="">All Actions</MenuItem>
                          <MenuItem value="LOGIN">Login</MenuItem>
                          <MenuItem value="LOGOUT">Logout</MenuItem>
                          <MenuItem value="USER_CREATE">User Create</MenuItem>
                          <MenuItem value="USER_UPDATE">User Update</MenuItem>
                          <MenuItem value="ALUMNI_CREATE">Alumni Create</MenuItem>
                          <MenuItem value="ALUMNI_UPDATE">Alumni Update</MenuItem>
                        </Select>
                      </FormControl>
                      </Box>
                    </Box>
                  </Box>
                </CardContent>
              </Card>
            </Box>
            <Box sx={{ flex: 1, minWidth: 300 }}>
              <ExportCard
                title="Audit Logs"
                description="Export audit trail logs with user actions, timestamps, and metadata."
                icon={<Description color="primary" />}
                formats={['csv']}
                onExport={(format) => handleExport('audit-logs', format)}
                loading={loading['audit-logs-csv']}
              />
            </Box>
          </Box>
        </Box>

        <Divider sx={{ my: 4 }} />

        {/* Alumni Export */}
        <Box sx={{ mb: 4 }}>
          <Typography variant="h5" component="h2" gutterBottom>
            Alumni Data
          </Typography>
          <Grid container spacing={3}>
            <Grid item xs={12} md={8}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Filter Options
                  </Typography>
                  <Grid container spacing={2}>
                    <Grid item xs={12} sm={6}>
                      <TextField
                        label="Graduation Year"
                        type="number"
                        fullWidth
                        size="small"
                        value={alumniFilters.graduationYear}
                        onChange={(e) => setAlumniFilters({ ...alumniFilters, graduationYear: e.target.value })}
                      />
                    </Grid>
                    <Grid item xs={12} sm={6}>
                      <TextField
                        label="Department"
                        fullWidth
                        size="small"
                        value={alumniFilters.department}
                        onChange={(e) => setAlumniFilters({ ...alumniFilters, department: e.target.value })}
                      />
                    </Grid>
                    <Grid item xs={12}>
                      <FormControlLabel
                        control={
                          <Switch
                            checked={alumniFilters.includeContacts}
                            onChange={(e) => setAlumniFilters({ ...alumniFilters, includeContacts: e.target.checked })}
                          />
                        }
                        label="Include Contact Information"
                      />
                    </Grid>
                  </Grid>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <ExportCard
                title="Alumni Database"
                description="Export complete alumni information including academic and professional data."
                icon={<TableChart color="primary" />}
                formats={['csv', 'excel']}
                onExport={(format) => handleExport('alumni', format)}
                loading={loading['alumni-csv'] || loading['alumni-excel']}
              />
            </Grid>
          </Grid>
        </Box>

        <Divider sx={{ my: 4 }} />

        {/* Web Mining Export */}
        <Box sx={{ mb: 4 }}>
          <Typography variant="h5" component="h2" gutterBottom>
            Web Mining Logs
          </Typography>
          <Grid container spacing={3}>
            <Grid item xs={12} md={8}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Filter Options
                  </Typography>
                  <Grid container spacing={2}>
                    <Grid item xs={12} sm={6}>
                      <DatePicker
                        label="Start Date"
                        value={webMiningFilters.startDate}
                        onChange={(date) => setWebMiningFilters({ ...webMiningFilters, startDate: date })}
                        slotProps={{ textField: { fullWidth: true, size: 'small' } }}
                      />
                    </Grid>
                    <Grid item xs={12} sm={6}>
                      <DatePicker
                        label="End Date"
                        value={webMiningFilters.endDate}
                        onChange={(date) => setWebMiningFilters({ ...webMiningFilters, endDate: date })}
                        slotProps={{ textField: { fullWidth: true, size: 'small' } }}
                      />
                    </Grid>
                    <Grid item xs={12} sm={6}>
                      <FormControl fullWidth size="small">
                        <InputLabel>Source Type</InputLabel>
                        <Select
                          value={webMiningFilters.sourceType}
                          label="Source Type"
                          onChange={(e) => setWebMiningFilters({ ...webMiningFilters, sourceType: e.target.value })}
                        >
                          <MenuItem value="">All Sources</MenuItem>
                          <MenuItem value="linkedin">LinkedIn</MenuItem>
                          <MenuItem value="google_scholar">Google Scholar</MenuItem>
                          <MenuItem value="facebook">Facebook</MenuItem>
                          <MenuItem value="twitter">Twitter</MenuItem>
                        </Select>
                      </FormControl>
                    </Grid>
                    <Grid item xs={12} sm={6}>
                      <FormControlLabel
                        control={
                          <Switch
                            checked={webMiningFilters.successOnly}
                            onChange={(e) => setWebMiningFilters({ ...webMiningFilters, successOnly: e.target.checked })}
                          />
                        }
                        label="Successful Attempts Only"
                      />
                    </Grid>
                  </Grid>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <ExportCard
                title="Web Mining Data"
                description="Export web scraping logs with source URLs, success rates, and extracted data."
                icon={<Download color="primary" />}
                formats={['csv']}
                onExport={(format) => handleExport('web-mining', format)}
                loading={loading['web-mining-csv']}
              />
            </Grid>
          </Grid>
        </Box>

        <Divider sx={{ my: 4 }} />

        {/* System Report */}
        <Box sx={{ mb: 4 }}>
          <Typography variant="h5" component="h2" gutterBottom>
            System Reports
          </Typography>
          <Grid container spacing={3}>
            <Grid item xs={12} md={8}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Comprehensive System Report
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Generate a comprehensive PDF report containing system overview, user statistics, 
                    alumni analytics, and recent activity summaries. Perfect for executive reporting 
                    and system health monitoring.
                  </Typography>
                  <Box sx={{ mt: 2 }}>
                    <Chip label="System Overview" variant="outlined" sx={{ mr: 1, mb: 1 }} />
                    <Chip label="User Statistics" variant="outlined" sx={{ mr: 1, mb: 1 }} />
                    <Chip label="Alumni Analytics" variant="outlined" sx={{ mr: 1, mb: 1 }} />
                    <Chip label="Recent Activity" variant="outlined" sx={{ mr: 1, mb: 1 }} />
                  </Box>
                </CardContent>
              </Card>
            </Grid>
            <Grid item xs={12} md={4}>
              <ExportCard
                title="System Report"
                description="Generate comprehensive system report with analytics and summaries."
                icon={<PictureAsPdf color="primary" />}
                formats={['pdf']}
                onExport={(format) => handleExport('system-report', format)}
                loading={loading['system-report-pdf']}
              />
            </Grid>
          </Grid>
        </Box>
      </Box>
    </LocalizationProvider>
  );
};

export default DataExports;