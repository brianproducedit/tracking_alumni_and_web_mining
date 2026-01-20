import { ApiService } from './apiClient';
import type {
  AlumniMiningListResponse,
  AlumniMiningDetails,
  MiningActivity,
  StartMiningRequest,
  UpdateMiningPreferencesRequest,
  MiningFilters,
  MiningStatistics,
  SourcePerformance
} from '../types/alumni-mining';

interface AlumniMiningQueryParams extends MiningFilters {
  page?: number;
  per_page?: number;
}

class AlumniMiningService extends ApiService {
  // Get alumni with mining data
  async getAlumniWithMining(params?: AlumniMiningQueryParams): Promise<AlumniMiningListResponse> {
    return this.get<AlumniMiningListResponse>('/alumni-mining/alumni', params as any);
  }

  // Get detailed mining information for a specific alumni
  async getAlumniMiningDetails(alumniId: number): Promise<AlumniMiningDetails> {
    return this.get<AlumniMiningDetails>(`/alumni-mining/alumni/${alumniId}`);
  }

  // Start mining for a specific alumni
  async startMiningForAlumni(alumniId: number, request: StartMiningRequest): Promise<{
    message: string;
    activity_id: string;
    alumni_id: number;
  }> {
    return this.post(`/alumni-mining/alumni/${alumniId}/start-mining`, request);
  }

  // Get mining activity status
  async getMiningActivityStatus(activityId: string): Promise<MiningActivity & {
    alumni_id: number;
    alumni_name: string;
    estimated_completion: string | null;
    estimated_time_remaining: number | null;
    error_message: string | null;
  }> {
    return this.get(`/alumni-mining/activities/${activityId}`);
  }

  // Update mining preferences for an alumni
  async updateMiningPreferences(alumniId: number, request: UpdateMiningPreferencesRequest): Promise<{
    message: string;
    alumni_id: number;
  }> {
    return this.put(`/alumni-mining/alumni/${alumniId}/preferences`, request);
  }

  // Queue mining for eligible alumni
  async queueMiningForEligibleAlumni(maxQueueSize: number = 10): Promise<{
    message: string;
    activity_ids: string[];
    total_queued: number;
  }> {
    return this.post('/alumni-mining/queue-eligible', { max_queue_size: maxQueueSize });
  }

  // Get mining statistics
  async getMiningStatistics(): Promise<MiningStatistics> {
    return this.get<MiningStatistics>('/alumni-mining/statistics');
  }

  // Get source performance metrics
  async getSourcePerformance(days: number = 30): Promise<{
    period_days: number;
    source_performance: SourcePerformance[];
  }> {
    return this.get(`/alumni-mining/sources/performance`, { days });
  }

  // Helper methods for UI
  getMiningStatusColor(status: string): string {
    const colors: Record<string, string> = {
      'never_mined': '#9e9e9e',
      'pending': '#ff9800',
      'in_progress': '#2196f3',
      'completed': '#4caf50',
      'failed': '#f44336'
    };
    return colors[status] || '#9e9e9e';
  }

  getMiningStatusLabel(status: string): string {
    const labels: Record<string, string> = {
      'never_mined': 'Never Mined',
      'pending': 'Pending',
      'in_progress': 'In Progress',
      'completed': 'Completed',
      'failed': 'Failed'
    };
    return labels[status] || status;
  }

  getQualityScoreColor(score: number | null): string {
    if (!score) return '#9e9e9e';
    if (score >= 0.8) return '#4caf50';
    if (score >= 0.6) return '#ff9800';
    return '#f44336';
  }

  getQualityScoreLabel(score: number | null): string {
    if (!score) return 'No Data';
    if (score >= 0.8) return 'High';
    if (score >= 0.6) return 'Medium';
    return 'Low';
  }

  formatMiningFrequency(frequency: string): string {
    const labels: Record<string, string> = {
      'never': 'Never',
      'weekly': 'Weekly',
      'monthly': 'Monthly',
      'quarterly': 'Quarterly'
    };
    return labels[frequency] || frequency;
  }

  getSourceDisplayName(sourceType: string): string {
    const names: Record<string, string> = {
      'google_scholar': 'Google Scholar',
      'linkedin': 'LinkedIn',
      'researchgate': 'ResearchGate',
      'university_directory': 'University Directory',
      'company_websites': 'Company Websites'
    };
    return names[sourceType] || sourceType;
  }

  getSourceIcon(sourceType: string): string {
    const icons: Record<string, string> = {
      'google_scholar': '🎓',
      'linkedin': '💼',
      'researchgate': '🔬',
      'university_directory': '🏫',
      'company_websites': '🏢'
    };
    return icons[sourceType] || '📊';
  }

  // Format time utilities
  formatTimeAgo(dateString: string | null): string {
    if (!dateString) return 'Never';
    
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / (1000 * 60));
    const diffHours = Math.floor(diffMins / 60);
    const diffDays = Math.floor(diffHours / 24);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 30) return `${diffDays}d ago`;
    
    return date.toLocaleDateString();
  }

  formatEstimatedTime(minutes: number | null): string {
    if (!minutes) return 'Unknown';
    if (minutes < 60) return `${minutes}m`;
    const hours = Math.floor(minutes / 60);
    const remainingMins = minutes % 60;
    return remainingMins > 0 ? `${hours}h ${remainingMins}m` : `${hours}h`;
  }

  // Progress calculation utilities
  calculateOverallProgress(activities: MiningActivity[]): number {
    if (activities.length === 0) return 0;
    const totalProgress = activities.reduce((sum, activity) => sum + activity.progress_percentage, 0);
    return Math.round(totalProgress / activities.length);
  }

  getActiveActivitiesCount(activities: MiningActivity[]): number {
    return activities.filter(activity => 
      activity.status === 'in_progress' || activity.status === 'pending'
    ).length;
  }

  getCompletedActivitiesCount(activities: MiningActivity[]): number {
    return activities.filter(activity => activity.status === 'completed').length;
  }
}

export const alumniMiningService = new AlumniMiningService();
export type { AlumniMiningService };