import React, { useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  Stack,
  Alert,
  Snackbar,
} from '@mui/material';
import {
  Refresh as RefreshIcon,
} from '@mui/icons-material';
import { DataGrid } from '@mui/x-data-grid';
import type { GridColDef } from '@mui/x-data-grid';
import { useQuery } from '@tanstack/react-query';

import { auditService } from '../../services/auditService';
import type { AuditLogsPaginatedResponse } from '../../services/auditService';

const AuditLogsSimple: React.FC = () => {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [snackbar, setSnackbar] = useState({ 
    open: false, 
    message: '', 
    severity: 'success' as 'success' | 'error' 
  });

  // Fetch audit logs
  const { data: auditData, isLoading, refetch } = useQuery<AuditLogsPaginatedResponse>({
    queryKey: ['auditLogs', page, pageSize],
    queryFn: () => auditService.getAuditLogs(page, pageSize, {}),
  });

  // DataGrid columns
  const columns: GridColDef[] = [
    {
      field: 'timestamp',
      headerName: 'Timestamp',
      width: 180,
      valueFormatter: (value: string) => {
        try {
          return new Date(value).toLocaleString();
        } catch {
          return value;
        }
      }
    },
    {
      field: 'username',
      headerName: 'User',
      width: 150,
      valueFormatter: (value: string | undefined) => value || 'System',
    },
    {
      field: 'action',
      headerName: 'Action',
      width: 200,
    },
    {
      field: 'resource_type',
      headerName: 'Resource',
      width: 150,
      valueFormatter: (value: string | undefined) => value || '-',
    },
    {
      field: 'success',
      headerName: 'Status',
      width: 100,
      valueFormatter: (value: boolean) => value ? 'Success' : 'Failed',
    },
    {
      field: 'ip_address',
      headerName: 'IP Address',
      width: 150,
      valueFormatter: (value: string | undefined) => value || '-',
    },
    {
      field: 'description',
      headerName: 'Description',
      width: 300,
      valueFormatter: (value: string | undefined) => value || '-',
    },
  ];

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h4" gutterBottom fontWeight={600}>
        Audit Logs
      </Typography>
      <Typography variant="body1" color="text.secondary" gutterBottom>
        Monitor and track all system activities and user actions
      </Typography>

      {/* Controls */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Stack direction="row" spacing={2}>
            <Button
              variant="outlined"
              startIcon={<RefreshIcon />}
              onClick={() => refetch()}
            >
              Refresh
            </Button>
          </Stack>
        </CardContent>
      </Card>

      {/* Data Grid */}
      <Card>
        <CardContent sx={{ p: 0 }}>
          <DataGrid
            rows={auditData?.items || []}
            columns={columns}
            loading={isLoading}
            pagination
            paginationModel={{ page: page - 1, pageSize }}
            onPaginationModelChange={(model) => {
              setPage(model.page + 1);
              setPageSize(model.pageSize);
            }}
            pageSizeOptions={[25, 50, 100]}
            rowCount={auditData?.total || 0}
            paginationMode="server"
            disableRowSelectionOnClick
            sx={{
              border: 'none',
              minHeight: 400,
            }}
          />
        </CardContent>
      </Card>

      {/* Snackbar */}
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

export default AuditLogsSimple;