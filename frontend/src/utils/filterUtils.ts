import type { MiningResultDetail } from '../types/miningResults';
import type { ResultFilters } from '../components/WebMining/FilterControls';

export const applyResultFilters = (
  results: MiningResultDetail[],
  filters: ResultFilters
): MiningResultDetail[] => {
  let filteredResults = [...results];

  // Apply confidence range filter
  filteredResults = filteredResults.filter(
    result => result.confidence_score >= filters.confidenceRange[0] && 
              result.confidence_score <= filters.confidenceRange[1]
  );

  // Apply data quality filter
  if (filters.dataQuality.length > 0) {
    filteredResults = filteredResults.filter(
      result => filters.dataQuality.includes(result.data_quality)
    );
  }

  // Apply verification status filter
  if (filters.verificationStatus.length > 0) {
    filteredResults = filteredResults.filter(
      result => filters.verificationStatus.includes(result.verification_status)
    );
  }

  // Apply sources filter
  if (filters.sources.length > 0) {
    filteredResults = filteredResults.filter(
      result => filters.sources.includes(result.source)
    );
  }

  // Apply search text filter
  if (filters.searchText.trim()) {
    const searchTerm = filters.searchText.toLowerCase().trim();
    filteredResults = filteredResults.filter(result => {
      const searchableText = [
        result.title,
        result.profile_data.name,
        result.profile_data.email,
        result.profile_data.company,
        result.profile_data.title,
        result.profile_data.location,
        result.profile_data.bio,
        result.profile_data.skills?.join(' '),
        result.notes
      ].filter(Boolean).join(' ').toLowerCase();

      return searchableText.includes(searchTerm);
    });
  }

  // Apply date range filter
  if (filters.dateRange !== 'all') {
    const now = new Date();
    const cutoffDate = new Date();
    
    switch (filters.dateRange) {
      case 'last-24-hours':
        cutoffDate.setHours(now.getHours() - 24);
        break;
      case 'last-7-days':
        cutoffDate.setDate(now.getDate() - 7);
        break;
      case 'last-30-days':
        cutoffDate.setDate(now.getDate() - 30);
        break;
      case 'last-90-days':
        cutoffDate.setDate(now.getDate() - 90);
        break;
    }

    filteredResults = filteredResults.filter(
      result => result.found_at >= cutoffDate
    );
  }

  // Apply sorting
  filteredResults.sort((a, b) => {
    let aValue, bValue;

    switch (filters.sortBy) {
      case 'confidence_score':
        aValue = a.confidence_score;
        bValue = b.confidence_score;
        break;
      case 'found_at':
        aValue = a.found_at.getTime();
        bValue = b.found_at.getTime();
        break;
      case 'data_quality':
        const qualityOrder = { 'high': 3, 'medium': 2, 'low': 1 };
        aValue = qualityOrder[a.data_quality];
        bValue = qualityOrder[b.data_quality];
        break;
      case 'source':
        aValue = a.source;
        bValue = b.source;
        break;
      case 'title':
        aValue = a.title.toLowerCase();
        bValue = b.title.toLowerCase();
        break;
      default:
        aValue = a.confidence_score;
        bValue = b.confidence_score;
    }

    if (filters.sortOrder === 'asc') {
      return aValue < bValue ? -1 : aValue > bValue ? 1 : 0;
    } else {
      return aValue > bValue ? -1 : aValue < bValue ? 1 : 0;
    }
  });

  return filteredResults;
};

export const getFilterStats = (
  allResults: MiningResultDetail[],
  filteredResults: MiningResultDetail[]
) => {
  return {
    total: allResults.length,
    filtered: filteredResults.length,
    highConfidence: filteredResults.filter(r => r.confidence_score >= 80).length,
    verified: filteredResults.filter(r => r.is_verified).length,
    bySource: filteredResults.reduce((acc, result) => {
      acc[result.source] = (acc[result.source] || 0) + 1;
      return acc;
    }, {} as Record<string, number>),
    byQuality: filteredResults.reduce((acc, result) => {
      acc[result.data_quality] = (acc[result.data_quality] || 0) + 1;
      return acc;
    }, {} as Record<string, number>)
  };
};