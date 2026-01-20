import { ApiService } from './apiClient';

// Alumni interfaces
export interface Alumni {
  id: number;
  alumni_id: number; // backend returns this field via serialization_alias
  student_id: string;
  full_name: string;
  email: string;
  phone?: string;
  graduation_year: number;
  degree: string;
  department: string;
  current_company?: string;
  current_position?: string;
  location?: string;
  linkedin_url?: string;
  facebook_url?: string;
  twitter_url?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CreateAlumniRequest {
  student_id: string;
  full_name: string;
  email: string;
  phone?: string;
  graduation_year: number;
  degree: string;
  department: string;
  current_company?: string;
  current_position?: string;
  location?: string;
  linkedin_url?: string;
  facebook_url?: string;
  twitter_url?: string;
}

export interface UpdateAlumniRequest extends Partial<CreateAlumniRequest> {
  is_active?: boolean;
  full_name?: string; // Add this for consistency
}

export interface AlumniListResponse {
  alumni: Alumni[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

export interface AlumniQueryParams {
  page?: number;
  per_page?: number;
  search?: string;
  graduation_year?: number;
  department?: string;
  is_active?: boolean;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
}

// Mining-related interfaces
export interface MiningStatus {
  status: string;
  results_count: number;
  quality_score?: number;
  last_mined?: string;
  sources_summary: Record<string, any>;
  latest_findings?: Array<{
    source: string;
    type: string;
    value: string;
    found_at?: string;
  }>;
}

export interface AlumniWithMining extends Alumni {
  mining_status: string;
  mining_summary: MiningStatus;
  can_be_mined: boolean;
  needs_mining: boolean;
}

export interface MiningActivity {
  id: string;
  activity_id: string;
  alumni_id: number;
  alumni_name: string;
  status: string;
  progress_percentage: number;
  total_sources: number;
  completed_sources: number;
  successful_sources: number;
  failed_sources: number;
  total_results_found: number;
  data_quality_score?: number;
  source_progress: Record<string, any>;
  started_at?: string;
  estimated_completion?: string;
  estimated_time_remaining?: number;
  error_message?: string;
}

export interface StartMiningRequest {
  sources?: string[];
  priority?: number;
}

// Alumni service
class AlumniService extends ApiService {
  // Get all alumni with pagination and filters
  async getAlumni(params?: AlumniQueryParams): Promise<AlumniListResponse> {
    // Backend returns a simple list without pagination metadata currently
    const list = await this.get<Alumni[]>('/alumni', params as any);
    return {
      alumni: list,
      total: list.length,
      page: 1,
      per_page: list.length,
      total_pages: 1
    };
  }

  // Get alumni by ID
  async getAlumniById(id: number): Promise<Alumni> {
    return this.get<Alumni>(`/alumni/${id}`);
  }

  // Helper function to split full name into individual name fields
  private splitFullName(fullName: string): { first_name: string; last_name: string; middle_name?: string } {
    const nameParts = fullName.trim().split(/\s+/);
    if (nameParts.length === 1) {
      return { first_name: nameParts[0], last_name: '' };
    } else if (nameParts.length === 2) {
      return { first_name: nameParts[0], last_name: nameParts[1] };
    } else if (nameParts.length >= 3) {
      return {
        first_name: nameParts[0],
        middle_name: nameParts.slice(1, -1).join(' '),
        last_name: nameParts[nameParts.length - 1]
      };
    }
    return { first_name: fullName, last_name: '' };
  }

  // Create new alumni
  async createAlumni(data: CreateAlumniRequest): Promise<Alumni> {
    const { full_name, ...rest } = data;
    const nameFields = this.splitFullName(full_name);
    const backendData = {
      ...rest,
      ...nameFields
      // No longer need to map degree to degree_program - backend now uses degree
    };
    return this.post<Alumni>('/alumni', backendData);
  }

  // Update alumni
  async updateAlumni(id: number, data: UpdateAlumniRequest): Promise<Alumni> {
    let updateData: any = { ...data };
    
    // If full_name is provided, split it into individual name fields
    if (data.full_name) {
      const { full_name, ...rest } = data;
      const nameFields = this.splitFullName(full_name);
      updateData = {
        ...rest,
        ...nameFields
      };
    }
    
    // No longer need to map degree to degree_program - backend now uses degree
    
    return this.put<Alumni>(`/alumni/${id}`, updateData);
  }

  // Delete alumni
  async deleteAlumni(id: number): Promise<void> {
    await this.delete(`/alumni/${id}`);
  }

  // Get alumni statistics
  async getAlumniStats(): Promise<{
    total_alumni: number;
    recent_alumni_30_days: number;
    graduation_year_distribution: { year: number; count: number }[];
    faculty_distribution: { faculty: string; count: number }[];
    verification_status_distribution: { status: string; count: number }[];
    current_status_distribution: { status: string; count: number }[];
  }> {
    return this.get('/alumni/statistics/overview');
  }

  // Search alumni
  async searchAlumni(query: string): Promise<Alumni[]> {
    // Backend search endpoint: /alumni/search/alumni returns structure with alumni list
    const res = await this.get<{ alumni: Alumni[] }>(
      '/alumni/search/alumni',
      { q: query }
    );
    return res.alumni || [];
  }

  // Export alumni data
  async exportAlumni(format: 'csv' | 'xlsx' = 'csv'): Promise<Blob> {
    const endpoint = format === 'xlsx' ? '/exports/alumni/excel' : '/exports/alumni/csv';
    
    // Make request with responseType set to blob for file download
    const response = await this.client.get(endpoint, {
      responseType: 'blob'
    });
    
    return response.data;
  }

  // Import alumni data
  async importAlumni(_file: File): Promise<{
    success: number;
    errors: string[];
  }> {
    throw new Error('Alumni import not implemented on backend');
  }

  // Mining-related methods
  async getAlumniWithMining(params?: {
    page?: number;
    per_page?: number;
    mining_status?: string;
    department?: string;
    graduation_year?: number;
    needs_mining?: boolean;
  }): Promise<{
    alumni: AlumniWithMining[];
    total: number;
    page: number;
    per_page: number;
    total_pages: number;
  }> {
    return this.get('/alumni-mining/alumni', params as any);
  }

  async getAlumniMiningDetails(alumniId: number): Promise<{
    alumni: AlumniWithMining;
    recent_activities: MiningActivity[];
    mining_logs: Array<{
      id: number;
      source_type: string;
      source_url: string;
      success: boolean;
      scraping_date: string;
      error_message?: string;
      data_extracted?: any;
    }>;
  }> {
    return this.get(`/alumni-mining/alumni/${alumniId}`);
  }

  async startMiningForAlumni(alumniId: number, request: StartMiningRequest): Promise<{
    message: string;
    activity_id: string;
    alumni_id: number;
  }> {
    return this.post(`/alumni-mining/alumni/${alumniId}/start-mining`, request);
  }

  async getMiningActivityStatus(activityId: string): Promise<MiningActivity> {
    return this.get(`/alumni-mining/activities/${activityId}`);
  }

  async updateMiningPreferences(alumniId: number, preferences: {
    mining_enabled?: boolean;
    mining_consent_granted?: boolean;
    preferred_mining_frequency?: string;
    excluded_sources?: string[];
    mining_priority?: number;
  }): Promise<{
    message: string;
    alumni_id: number;
  }> {
    return this.put(`/alumni-mining/alumni/${alumniId}/preferences`, preferences);
  }

  async queueMiningForEligibleAlumni(maxQueueSize: number = 10): Promise<{
    message: string;
    activity_ids: string[];
    total_queued: number;
  }> {
    return this.post(`/alumni-mining/queue-eligible?max_queue_size=${maxQueueSize}`, {});
  }

  async getMiningStatistics(): Promise<{
    total_alumni: number;
    mining_enabled: number;
    mining_consented: number;
    status_distribution: Record<string, number>;
    recent_activities_30_days: number;
    successful_activities_30_days: number;
    average_quality_score: number;
    success_rate: number;
  }> {
    return this.get('/alumni-mining/statistics');
  }

  async getSourcePerformance(days: number = 30): Promise<{
    period_days: number;
    source_performance: Array<{
      source_type: string;
      total_attempts: number;
      successful_attempts: number;
      success_rate: number;
    }>;
  }> {
    return this.get(`/alumni-mining/sources/performance?days=${days}`);
  }
}

export const alumniService = new AlumniService();