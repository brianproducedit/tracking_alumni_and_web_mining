import axios from 'axios';

const API_BASE = 'http://localhost:8000/api/v1/audit';

export interface AuditLog {
  id: number;
  user_id?: number;
  username?: string;
  user_role?: string;
  action: string;
  resource_type?: string;
  resource_id?: string;
  description?: string;
  old_values?: Record<string, any>;
  new_values?: Record<string, any>;
  additional_data?: Record<string, any>;
  ip_address?: string;
  user_agent?: string;
  request_method?: string;
  request_path?: string;
  response_status?: number;
  duration_ms?: number;
  session_id?: string;
  timestamp: string;
  success: boolean;
  error_message?: string;
}

export interface AuditLogFilter {
  user_id?: number;
  username?: string;
  action?: string;
  resource_type?: string;
  resource_id?: string;
  success?: boolean;
  ip_address?: string;
  start_date?: string;
  end_date?: string;
  search?: string;
}

export interface AuditLogsPaginatedResponse {
  items: AuditLog[];
  total: number;
  page: number;
  size: number;
  pages: number;
  filters?: AuditLogFilter;
}

export interface UserActivitySummary {
  user_id: number;
  period_days: number;
  activity_counts: Record<string, number>;
  success_stats: Record<string, number>;
  total_actions: number;
  user: {
    id: number;
    username: string;
    full_name: string;
    role: string;
  };
}

export interface AuditStatistics {
  period_days: number;
  total_actions: number;
  actions_by_type: Array<{ action: string; count: number }>;
  actions_by_user: Array<{ username: string; count: number }>;
  success_stats: Array<{ success: boolean; count: number }>;
  actions_by_day: Array<{ date: string; count: number }>;
  top_ips: Array<{ ip_address: string; count: number }>;
}

export interface AvailableActions {
  actions: string[];
  resource_types: string[];
}

export const auditService = {
  // Get audit logs with filtering and pagination
  getAuditLogs: async (
    page: number = 1,
    size: number = 50,
    filters: AuditLogFilter = {}
  ): Promise<AuditLogsPaginatedResponse> => {
    const token = localStorage.getItem('access_token');
    const params = new URLSearchParams({
      page: page.toString(),
      size: size.toString(),
      ...Object.fromEntries(
        Object.entries(filters).filter(([_, value]) => value !== undefined && value !== '')
      )
    });

    const response = await axios.get(`${API_BASE}/logs?${params}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },

  // Get a specific audit log
  getAuditLog: async (logId: number): Promise<AuditLog> => {
    const token = localStorage.getItem('access_token');
    const response = await axios.get(`${API_BASE}/logs/${logId}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },

  // Get user activity summary
  getUserActivitySummary: async (userId: number, days: number = 30): Promise<UserActivitySummary> => {
    const token = localStorage.getItem('access_token');
    const response = await axios.get(`${API_BASE}/users/${userId}/activity?days=${days}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },

  // Get audit statistics
  getAuditStatistics: async (days: number = 30): Promise<AuditStatistics> => {
    const token = localStorage.getItem('access_token');
    const response = await axios.get(`${API_BASE}/stats?days=${days}`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },

  // Get available actions and resource types
  getAvailableActions: async (): Promise<AvailableActions> => {
    const token = localStorage.getItem('access_token');
    const response = await axios.get(`${API_BASE}/actions`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },

  // Clean up old logs
  cleanupOldLogs: async (daysToKeep: number = 365): Promise<any> => {
    const token = localStorage.getItem('access_token');
    const response = await axios.delete(`${API_BASE}/logs/cleanup?days_to_keep=${daysToKeep}&confirm=true`, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  },

  // Export audit logs
  exportAuditLogs: async (format: 'csv' | 'json' = 'csv', filters?: AuditLogFilter): Promise<any> => {
    const token = localStorage.getItem('access_token');
    const response = await axios.post(`${API_BASE}/logs/export?format=${format}`, filters, {
      headers: { Authorization: `Bearer ${token}` }
    });
    return response.data;
  }
};