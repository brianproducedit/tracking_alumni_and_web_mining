import { useState, useEffect, useCallback } from 'react';
import { alumniMiningService } from '../services/alumniMiningService';
import { useSocket } from '../contexts/SocketContext';
import type {
  AlumniMiningDetails,
  StartMiningRequest,
  UpdateMiningPreferencesRequest,
  MiningActivity,
  MiningStatistics,
  SourcePerformance
} from '../types/alumni-mining';

interface UseAlumniMiningOptions {
  alumniId?: number;
  autoRefresh?: boolean;
  refreshInterval?: number;
}

interface UseAlumniMiningReturn {
  miningDetails: AlumniMiningDetails | null;
  loading: boolean;
  error: string | null;
  activeActivity: MiningActivity | null;
  
  // Actions
  refreshMiningData: () => Promise<void>;
  startMining: (request?: StartMiningRequest) => Promise<string>;
  updatePreferences: (request: UpdateMiningPreferencesRequest) => Promise<void>;
  
  // Real-time activity tracking
  trackActivity: (activityId: string) => void;
  stopTracking: () => void;
}

export const useAlumniMining = (options: UseAlumniMiningOptions = {}): UseAlumniMiningReturn => {
  const { alumniId, autoRefresh = false, refreshInterval = 30000 } = options;
  
  const [miningDetails, setMiningDetails] = useState<AlumniMiningDetails | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeActivity, setActiveActivity] = useState<MiningActivity | null>(null);
  const [trackingActivityId, setTrackingActivityId] = useState<string | null>(null);
  
  const { getMiningProgress, removeMiningProgress } = useSocket();

  // Fetch mining details for the alumni
  const refreshMiningData = useCallback(async () => {
    if (!alumniId) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const details = await alumniMiningService.getAlumniMiningDetails(alumniId);
      setMiningDetails(details);
      
      // Check if there's an active mining activity
      const currentActivity = details.recent_activities.find(
        activity => activity.status === 'in_progress' || activity.status === 'pending'
      );
      
      if (currentActivity) {
        setActiveActivity(currentActivity);
        setTrackingActivityId(currentActivity.activity_id);
      } else {
        setActiveActivity(null);
        setTrackingActivityId(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch mining data');
      console.error('Failed to fetch alumni mining details:', err);
    } finally {
      setLoading(false);
    }
  }, [alumniId]);

  // Start mining for the alumni
  const startMining = useCallback(async (request: StartMiningRequest = {}): Promise<string> => {
    if (!alumniId) throw new Error('Alumni ID is required');
    
    setError(null);
    
    try {
      const defaultRequest: StartMiningRequest = {
        sources: ['google_scholar', 'linkedin', 'researchgate', 'university_directory', 'company_websites'],
        priority: 1,
        ...request
      };
      
      const response = await alumniMiningService.startMiningForAlumni(alumniId, defaultRequest);
      
      // Start tracking the new activity
      setTrackingActivityId(response.activity_id);
      
      // Refresh mining data to get the new activity
      await refreshMiningData();
      
      return response.activity_id;
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to start mining';
      setError(errorMessage);
      throw new Error(errorMessage);
    }
  }, [alumniId, refreshMiningData]);

  // Update mining preferences
  const updatePreferences = useCallback(async (request: UpdateMiningPreferencesRequest): Promise<void> => {
    if (!alumniId) throw new Error('Alumni ID is required');
    
    setError(null);
    
    try {
      await alumniMiningService.updateMiningPreferences(alumniId, request);
      await refreshMiningData();
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to update preferences';
      setError(errorMessage);
      throw new Error(errorMessage);
    }
  }, [alumniId, refreshMiningData]);

  // Track a specific mining activity
  const trackActivity = useCallback((activityId: string) => {
    setTrackingActivityId(activityId);
  }, []);

  // Stop tracking the current activity
  const stopTracking = useCallback(() => {
    setTrackingActivityId(null);
    setActiveActivity(null);
  }, []);

  // Real-time activity updates via WebSocket
  useEffect(() => {
    if (!trackingActivityId) return;

    const progressData = getMiningProgress(trackingActivityId);
    
    if (progressData) {
      // Update the active activity with real-time progress
      setActiveActivity(prev => {
        if (!prev || prev.activity_id !== trackingActivityId) return prev;
        
        return {
          ...prev,
          progress_percentage: progressData.progress || prev.progress_percentage,
          status: progressData.status || prev.status,
          // Update other fields as needed from progressData
        };
      });
      
      // If activity is completed or failed, refresh full data
      if (progressData.status === 'completed' || progressData.status === 'failed') {
        refreshMiningData();
        removeMiningProgress(trackingActivityId);
        setTrackingActivityId(null);
      }
    }
  }, [trackingActivityId, getMiningProgress, removeMiningProgress, refreshMiningData]);

  // Auto-refresh functionality
  useEffect(() => {
    if (!autoRefresh || !alumniId) return;

    const interval = setInterval(refreshMiningData, refreshInterval);
    return () => clearInterval(interval);
  }, [autoRefresh, alumniId, refreshInterval, refreshMiningData]);

  // Initial data fetch
  useEffect(() => {
    if (alumniId) {
      refreshMiningData();
    }
  }, [alumniId, refreshMiningData]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (trackingActivityId) {
        removeMiningProgress(trackingActivityId);
      }
    };
  }, [trackingActivityId, removeMiningProgress]);

  return {
    miningDetails,
    loading,
    error,
    activeActivity,
    
    // Actions
    refreshMiningData,
    startMining,
    updatePreferences,
    
    // Real-time tracking
    trackActivity,
    stopTracking
  };
};

// Hook for mining statistics
export const useMiningStatistics = () => {
  const [statistics, setStatistics] = useState<MiningStatistics | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshStatistics = useCallback(async () => {
    setLoading(true);
    setError(null);
    
    try {
      const stats = await alumniMiningService.getMiningStatistics();
      setStatistics(stats);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch statistics');
      console.error('Failed to fetch mining statistics:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshStatistics();
  }, [refreshStatistics]);

  return {
    statistics,
    loading,
    error,
    refresh: refreshStatistics
  };
};

// Hook for source performance metrics
export const useSourcePerformance = (days: number = 30) => {
  const [performance, setPerformance] = useState<{
    period_days: number;
    source_performance: SourcePerformance[];
  } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshPerformance = useCallback(async () => {
    setLoading(true);
    setError(null);
    
    try {
      const perf = await alumniMiningService.getSourcePerformance(days);
      setPerformance(perf);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch performance metrics');
      console.error('Failed to fetch source performance:', err);
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    refreshPerformance();
  }, [refreshPerformance]);

  return {
    performance,
    loading,
    error,
    refresh: refreshPerformance
  };
};