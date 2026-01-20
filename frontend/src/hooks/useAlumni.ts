import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { alumniService } from '../services';
import type { Alumni, AlumniQueryParams, CreateAlumniRequest, UpdateAlumniRequest } from '../services';

// Query keys
export const alumniKeys = {
  all: ['alumni'] as const,
  lists: () => [...alumniKeys.all, 'list'] as const,
  list: (params: AlumniQueryParams) => [...alumniKeys.lists(), params] as const,
  details: () => [...alumniKeys.all, 'detail'] as const,
  detail: (id: number) => [...alumniKeys.details(), id] as const,
  stats: () => [...alumniKeys.all, 'stats'] as const,
  search: (query: string) => [...alumniKeys.all, 'search', query] as const,
};

// Get alumni list with pagination and filters
export const useAlumni = (params?: AlumniQueryParams) => {
  return useQuery({
    queryKey: alumniKeys.list(params || {}),
    queryFn: () => alumniService.getAlumni(params),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

// Get single alumni by ID
export const useAlumniById = (id: number) => {
  return useQuery({
    queryKey: alumniKeys.detail(id),
    queryFn: () => alumniService.getAlumniById(id),
    enabled: !!id,
  });
};

// Get alumni statistics
export const useAlumniStats = () => {
  return useQuery({
    queryKey: alumniKeys.stats(),
    queryFn: () => alumniService.getAlumniStats(),
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
};

// Search alumni
export const useAlumniSearch = (query: string) => {
  return useQuery({
    queryKey: alumniKeys.search(query),
    queryFn: () => alumniService.searchAlumni(query),
    enabled: query.length > 2, // Only search if query is longer than 2 characters
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
};

// Create alumni mutation
export const useCreateAlumni = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateAlumniRequest) => alumniService.createAlumni(data),
    onSuccess: () => {
      // Invalidate and refetch alumni list
      queryClient.invalidateQueries({ queryKey: alumniKeys.lists() });
      queryClient.invalidateQueries({ queryKey: alumniKeys.stats() });
    },
  });
};

// Update alumni mutation
export const useUpdateAlumni = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: UpdateAlumniRequest }) =>
      alumniService.updateAlumni(id, data),
    onSuccess: (updatedAlumni: Alumni) => {
      // Update the alumni in the cache
      queryClient.setQueryData(
        alumniKeys.detail(updatedAlumni.id),
        updatedAlumni
      );
      // Invalidate lists to ensure they're up to date
      queryClient.invalidateQueries({ queryKey: alumniKeys.lists() });
      queryClient.invalidateQueries({ queryKey: alumniKeys.stats() });
    },
  });
};

// Delete alumni mutation
export const useDeleteAlumni = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => alumniService.deleteAlumni(id),
    onSuccess: (_, deletedId) => {
      // Remove the alumni from cache
      queryClient.removeQueries({ queryKey: alumniKeys.detail(deletedId) });
      // Invalidate lists
      queryClient.invalidateQueries({ queryKey: alumniKeys.lists() });
      queryClient.invalidateQueries({ queryKey: alumniKeys.stats() });
    },
  });
};

// Import alumni mutation
export const useImportAlumni = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => alumniService.importAlumni(file),
    onSuccess: () => {
      // Invalidate all alumni data
      queryClient.invalidateQueries({ queryKey: alumniKeys.all });
    },
  });
};

// Export alumni mutation
export const useExportAlumni = () => {
  return useMutation({
    mutationFn: (format: 'csv' | 'xlsx' = 'csv') => alumniService.exportAlumni(format),
    onSuccess: (blob, format) => {
      // Create download link
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `alumni_export.${format}`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    },
  });
};