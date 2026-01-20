import { ApiService } from './apiClient';

// Web mining interfaces
export interface WebMiningJob {
  id: number;
  job_name: string;
  platform: 'linkedin' | 'facebook' | 'twitter' | 'instagram' | 'general';
  search_query: string;
  search_parameters: Record<string, any>;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
  progress_percentage: number;
  results_count: number;
  started_at?: string;
  completed_at?: string;
  error_message?: string;
  created_at: string;
  updated_at: string;
}

export interface WebMiningResult {
  id: number;
  job_id: number;
  platform: string;
  profile_url: string;
  profile_data: {
    name?: string;
    title?: string;
    company?: string;
    location?: string;
    education?: string[];
    skills?: string[];
    connections?: number;
    profile_image?: string;
    [key: string]: any;
  };
  confidence_score: number;
  is_potential_alumni: boolean;
  is_verified: boolean;
  created_at: string;
}

export interface CreateWebMiningJobRequest {
  job_name: string;
  platform: 'linkedin' | 'facebook' | 'twitter' | 'instagram' | 'general';
  search_query: string;
  search_parameters?: Record<string, any>;
}

export interface WebMiningStats {
  total_jobs: number;
  active_jobs: number;
  completed_jobs: number;
  total_results: number;
  verified_alumni: number;
  potential_alumni: number;
  platforms_stats: {
    platform: string;
    jobs_count: number;
    results_count: number;
  }[];
}

export interface SearchTemplate {
  id: number;
  name: string;
  description: string;
  platform: string;
  template_query: string;
  parameters_schema: Record<string, any>;
  is_active: boolean;
  created_at: string;
}

// Web mining service
class WebMiningService extends ApiService {
  // Implemented backend endpoints mapping

  // Initiate single alumni mining search
  async searchAlumni(alumniId: string): Promise<any> {
    return this.post(`/web-mining/search/alumni/${alumniId}`);
  }

  // Batch search
  async batchSearch(alumniIds: string[]): Promise<any> {
    // Backend expects query params list; simplify by joining
    const params = new URLSearchParams();
    alumniIds.forEach(id => params.append('alumni_ids', id));
    return this.post(`/web-mining/search/batch?${params.toString()}`);
  }

  // Mining history
  async getHistory(alumniId: string, days: number = 30): Promise<any> {
    return this.get(`/web-mining/history/${alumniId}`, { days });
  }

  // Statistics
  async getStatistics(): Promise<any> {
    return this.get('/web-mining/statistics');
  }

  // Sources/platform status
  async getSourcesStatus(): Promise<any> {
    return this.get('/web-mining/sources/status');
  }

  // Recent activities
  async getActivities(limit: number = 20): Promise<any> {
    return this.get('/web-mining/activities', { limit });
  }

  // Update consent
  async updateConsent(alumniId: string, consent: boolean): Promise<any> {
    return this.post(`/web-mining/alumni/${alumniId}/consent?consent=${consent}`);
  }

  // Placeholders for unimplemented features
  private unsupported(feature: string): never {
    throw new Error(`${feature} not implemented on backend`);
  }

  // Legacy method stubs (to avoid runtime surprises in UI components that might call them)
  async getJobs(): Promise<any> { return this.unsupported('Jobs listing'); }
  async getJobById(_id: number): Promise<any> { return this.unsupported('Job detail'); }
  async createJob(_data: any): Promise<any> { return this.unsupported('Create job'); }
  async updateJob(_id: number, _data: any): Promise<any> { return this.unsupported('Update job'); }
  async deleteJob(_id: number): Promise<void> { return this.unsupported('Delete job'); }
  async startJob(_id: number): Promise<any> { return this.unsupported('Start job'); }
  async pauseJob(_id: number): Promise<any> { return this.unsupported('Pause job'); }
  async cancelJob(_id: number): Promise<any> { return this.unsupported('Cancel job'); }
  async resumeJob(_id: number): Promise<any> { return this.unsupported('Resume job'); }
  async getJobResults(_jobId: number): Promise<any> { return this.unsupported('Job results'); }
  async getResultById(_id: number): Promise<any> { return this.unsupported('Result detail'); }
  async updateResult(_id: number, _data: any): Promise<any> { return this.unsupported('Update result'); }
  async deleteResult(_id: number): Promise<void> { return this.unsupported('Delete result'); }
  async verifyResults(_ids: number[]): Promise<any> { return this.unsupported('Verify results'); }
  async markAsPotentialAlumni(_ids: number[]): Promise<any> { return this.unsupported('Mark potential alumni'); }
  async getStats(): Promise<any> { return this.unsupported('Stats (use getStatistics)'); }
  async getJobStats(_jobId: number): Promise<any> { return this.unsupported('Job stats'); }
  async getSearchTemplates(): Promise<any> { return this.unsupported('Search templates'); }
  async getTemplateById(_id: number): Promise<any> { return this.unsupported('Template detail'); }
  async createTemplate(_data: any): Promise<any> { return this.unsupported('Create template'); }
  async updateTemplate(_id: number, _data: any): Promise<any> { return this.unsupported('Update template'); }
  async deleteTemplate(_id: number): Promise<void> { return this.unsupported('Delete template'); }
  async getPlatformStats(): Promise<any> { return this.unsupported('Platform stats (use getSourcesStatus)'); }
  async testPlatformConnection(_platform: string): Promise<any> { return this.unsupported('Test platform connection'); }
  async exportResults(): Promise<any> { return this.unsupported('Export results'); }
  async exportAllResults(): Promise<any> { return this.unsupported('Export all results'); }
}

export const webMiningService = new WebMiningService();