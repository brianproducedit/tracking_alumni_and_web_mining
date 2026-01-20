import type { Alumni } from '../services/alumniService';

// Alumni Mining Integration Types
export interface AlumniMiningStatus {
  mining_status: string;
  mining_enabled: boolean;
  mining_consent_granted: boolean;
  last_mining_attempt: string | null;
  last_successful_mining: string | null;
  mining_results_count: number;
  mining_data_quality_score: number | null;
  mining_summary: MiningSummary;
  can_be_mined: boolean;
  needs_mining: boolean;
}

export interface MiningSummary {
  status: string;
  results_count: number;
  quality_score: number | null;
  last_mined: string | null;
  sources_summary: Record<string, SourceSummary>;
  latest_findings: LatestFinding[];
}

export interface SourceSummary {
  status: string;
  results_count: number;
  completed_at: string | null;
  error: string | null;
}

export interface LatestFinding {
  source: string;
  type: string;
  value: string;
  found_at: string | null;
}

export interface MiningActivity {
  id: number;
  activity_id: string;
  status: string;
  sources_requested: string[];
  progress_percentage: number;
  total_results_found: number;
  data_quality_score: number | null;
  started_at: string | null;
  completed_at: string | null;
  source_progress: Record<string, SourceProgress>;
}

export interface SourceProgress {
  status: string;
  results_count: number;
  completed_at: string | null;
  error: string | null;
}

export interface AlumniWithMining extends Alumni {
  mining_summary: MiningSummary;
  can_be_mined: boolean;
  needs_mining: boolean;
}

export interface AlumniMiningDetails {
  alumni: AlumniMiningStatus & {
    id: number;
    full_name: string;
    email: string;
  };
  recent_activities: MiningActivity[];
  mining_logs: MiningLog[];
}

export interface MiningLog {
  id: number;
  source_type: string;
  source_url: string;
  success: boolean;
  scraping_date: string;
  error_message: string | null;
  data_extracted: any;
}

export interface StartMiningRequest {
  sources?: string[];
  priority?: number;
}

export interface UpdateMiningPreferencesRequest {
  mining_enabled?: boolean;
  mining_consent_granted?: boolean;
  preferred_mining_frequency?: string;
  excluded_sources?: string[];
  mining_priority?: number;
}

export interface MiningFilters {
  mining_status?: string;
  department?: string;
  graduation_year?: number;
  needs_mining?: boolean;
}

export interface MiningStatistics {
  total_alumni: number;
  mining_enabled: number;
  mining_consented: number;
  status_distribution: Record<string, number>;
  recent_activities_30_days: number;
  successful_activities_30_days: number;
  average_quality_score: number;
  success_rate: number;
}

export interface SourcePerformance {
  source_type: string;
  total_attempts: number;
  successful_attempts: number;
  success_rate: number;
}

export interface AlumniMiningListResponse {
  alumni: AlumniWithMining[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}