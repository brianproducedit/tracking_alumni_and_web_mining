// Detailed mining result interfaces
export interface MiningResultDetail {
  id: string;
  source: 'google_scholar' | 'linkedin' | 'researchgate' | 'university_directory' | 'company_websites';
  url: string;
  title: string;
  confidence_score: number; // 0-100
  is_verified: boolean;
  is_potential_match: boolean;
  data_quality: 'high' | 'medium' | 'low';
  found_at: Date;
  profile_data: ProfileData;
  verification_status: 'unverified' | 'verified' | 'dismissed' | 'merged';
  notes?: string;
}

export interface ProfileData {
  name?: string;
  email?: string;
  phone?: string;
  title?: string;
  company?: string;
  location?: string;
  education?: EducationInfo[];
  skills?: string[];
  experience?: ExperienceInfo[];
  publications?: PublicationInfo[];
  social_links?: SocialLink[];
  profile_image?: string;
  bio?: string;
  graduation_year?: number;
  degree?: string;
  department?: string;
}

export interface EducationInfo {
  institution: string;
  degree: string;
  field_of_study?: string;
  start_year?: number;
  end_year?: number;
  gpa?: string;
  honors?: string[];
}

export interface ExperienceInfo {
  company: string;
  title: string;
  location?: string;
  start_date?: string;
  end_date?: string;
  description?: string;
  is_current?: boolean;
}

export interface PublicationInfo {
  title: string;
  authors: string[];
  journal?: string;
  year?: number;
  citations?: number;
  doi?: string;
  url?: string;
}

export interface SocialLink {
  platform: string;
  url: string;
  username?: string;
}

export interface MiningResultSummary {
  alumni_id: string;
  alumni_name: string;
  total_results: number;
  high_confidence_results: number;
  verified_results: number;
  sources_searched: string[];
  mining_date: Date;
  results_by_source: {
    [source: string]: {
      total: number;
      high_confidence: number;
      verified: number;
      results: MiningResultDetail[];
    };
  };
  overall_confidence: number;
  data_completeness: number; // 0-100 percentage
  recommended_actions: string[];
}

export interface ResultAction {
  type: 'verify' | 'dismiss' | 'merge' | 'edit' | 'export';
  label: string;
  icon: string;
  description: string;
}