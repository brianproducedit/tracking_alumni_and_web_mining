import React, { useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Chip,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Slider,
  TextField,
  IconButton,
  Tooltip,
  Collapse,
  Divider,
  Stack,
  Badge,
} from '@mui/material';
import {
  FilterList as FilterIcon,
  Clear as ClearIcon,
  ExpandMore as ExpandMoreIcon,
  Search as SearchIcon,
  Bookmark as BookmarkIcon,
} from '@mui/icons-material';

export interface ResultFilters {
  confidenceRange: [number, number];
  dataQuality: string[];
  verificationStatus: string[];
  sources: string[];
  searchText: string;
  dateRange: string;
  sortBy: string;
  sortOrder: 'asc' | 'desc';
}

interface FilterControlsProps {
  filters: ResultFilters;
  onFiltersChange: (filters: ResultFilters) => void;
  availableSources: string[];
  resultCount: number;
  filteredCount: number;
}

const FilterControls: React.FC<FilterControlsProps> = ({
  filters,
  onFiltersChange,
  availableSources,
  resultCount,
  filteredCount
}) => {
  const [expanded, setExpanded] = useState(false);
  const [presetMenuOpen, setPresetMenuOpen] = useState(false);

  const handleFilterChange = (key: keyof ResultFilters, value: any) => {
    onFiltersChange({ ...filters, [key]: value });
  };

  const clearAllFilters = () => {
    onFiltersChange({
      confidenceRange: [0, 100],
      dataQuality: [],
      verificationStatus: [],
      sources: [],
      searchText: '',
      dateRange: 'all',
      sortBy: 'confidence_score',
      sortOrder: 'desc'
    });
  };

  const applyPreset = (preset: string) => {
    const presets: { [key: string]: Partial<ResultFilters> } = {
      'high-confidence': {
        confidenceRange: [80, 100],
        dataQuality: ['high'],
        verificationStatus: [],
        sources: []
      },
      'verified-only': {
        confidenceRange: [0, 100],
        dataQuality: [],
        verificationStatus: ['verified'],
        sources: []
      },
      'recent-discoveries': {
        confidenceRange: [0, 100],
        dataQuality: [],
        verificationStatus: [],
        sources: [],
        dateRange: 'last-7-days'
      },
      'potential-matches': {
        confidenceRange: [60, 100],
        dataQuality: ['high', 'medium'],
        verificationStatus: ['unverified'],
        sources: []
      }
    };

    if (presets[preset]) {
      onFiltersChange({ ...filters, ...presets[preset] });
    }
    setPresetMenuOpen(false);
  };

  const getActiveFilterCount = () => {
    let count = 0;
    if (filters.confidenceRange[0] > 0 || filters.confidenceRange[1] < 100) count++;
    if (filters.dataQuality.length > 0) count++;
    if (filters.verificationStatus.length > 0) count++;
    if (filters.sources.length > 0) count++;
    if (filters.searchText.trim()) count++;
    if (filters.dateRange !== 'all') count++;
    return count;
  };

  const formatSourceName = (source: string) => {
    return source.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent sx={{ pb: expanded ? 2 : 1 }}>
        {/* Filter Header */}
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: expanded ? 2 : 0 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Badge badgeContent={getActiveFilterCount()} color="primary">
              <FilterIcon />
            </Badge>
            <Typography variant="h6">
              Filters & Search
            </Typography>
            <Chip 
              label={`${filteredCount} of ${resultCount} results`}
              size="small"
              color={filteredCount < resultCount ? 'warning' : 'default'}
            />
          </Box>
          
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Tooltip title="Filter Presets">
              <IconButton onClick={() => setPresetMenuOpen(!presetMenuOpen)}>
                <BookmarkIcon />
              </IconButton>
            </Tooltip>
            <Tooltip title="Clear All Filters">
              <IconButton onClick={clearAllFilters} disabled={getActiveFilterCount() === 0}>
                <ClearIcon />
              </IconButton>
            </Tooltip>
            <IconButton onClick={() => setExpanded(!expanded)}>
              <ExpandMoreIcon 
                sx={{
                  transform: expanded ? 'rotate(180deg)' : 'rotate(0deg)',
                  transition: 'transform 0.2s'
                }}
              />
            </IconButton>
          </Box>
        </Box>

        {/* Quick Presets */}
        <Collapse in={presetMenuOpen}>
          <Box sx={{ mb: 2 }}>
            <Typography variant="subtitle2" gutterBottom>Quick Filters:</Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap">
              <Chip 
                label="High Confidence" 
                onClick={() => applyPreset('high-confidence')}
                clickable
                size="small"
              />
              <Chip 
                label="Verified Only" 
                onClick={() => applyPreset('verified-only')}
                clickable
                size="small"
              />
              <Chip 
                label="Recent Discoveries" 
                onClick={() => applyPreset('recent-discoveries')}
                clickable
                size="small"
              />
              <Chip 
                label="Potential Matches" 
                onClick={() => applyPreset('potential-matches')}
                clickable
                size="small"
              />
            </Stack>
          </Box>
        </Collapse>

        {/* Expanded Filter Controls */}
        <Collapse in={expanded}>
          <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: 3 }}>
            
            {/* Search Text */}
            <FormControl fullWidth>
              <TextField
                label="Search in results"
                placeholder="Name, company, location, etc."
                value={filters.searchText}
                onChange={(e) => handleFilterChange('searchText', e.target.value)}
                InputProps={{
                  startAdornment: <SearchIcon sx={{ mr: 1, color: 'text.secondary' }} />
                }}
                size="small"
              />
            </FormControl>

            {/* Confidence Score Range */}
            <FormControl fullWidth>
              <Typography variant="subtitle2" gutterBottom>
                Confidence Score: {filters.confidenceRange[0]}% - {filters.confidenceRange[1]}%
              </Typography>
              <Slider
                value={filters.confidenceRange}
                onChange={(_, value) => handleFilterChange('confidenceRange', value)}
                valueLabelDisplay="auto"
                min={0}
                max={100}
                step={5}
                marks={[
                  { value: 0, label: '0%' },
                  { value: 50, label: '50%' },
                  { value: 100, label: '100%' }
                ]}
              />
            </FormControl>

            {/* Data Quality */}
            <FormControl fullWidth size="small">
              <InputLabel>Data Quality</InputLabel>
              <Select
                multiple
                value={filters.dataQuality}
                onChange={(e) => handleFilterChange('dataQuality', e.target.value)}
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {(selected as string[]).map((value) => (
                      <Chip key={value} label={value} size="small" />
                    ))}
                  </Box>
                )}
              >
                <MenuItem value="high">High Quality</MenuItem>
                <MenuItem value="medium">Medium Quality</MenuItem>
                <MenuItem value="low">Low Quality</MenuItem>
              </Select>
            </FormControl>

            {/* Verification Status */}
            <FormControl fullWidth size="small">
              <InputLabel>Verification Status</InputLabel>
              <Select
                multiple
                value={filters.verificationStatus}
                onChange={(e) => handleFilterChange('verificationStatus', e.target.value)}
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {(selected as string[]).map((value) => (
                      <Chip key={value} label={value} size="small" />
                    ))}
                  </Box>
                )}
              >
                <MenuItem value="verified">Verified</MenuItem>
                <MenuItem value="unverified">Unverified</MenuItem>
                <MenuItem value="dismissed">Dismissed</MenuItem>
              </Select>
            </FormControl>

            {/* Sources */}
            <FormControl fullWidth size="small">
              <InputLabel>Sources</InputLabel>
              <Select
                multiple
                value={filters.sources}
                onChange={(e) => handleFilterChange('sources', e.target.value)}
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {(selected as string[]).map((value) => (
                      <Chip key={value} label={formatSourceName(value)} size="small" />
                    ))}
                  </Box>
                )}
              >
                {availableSources.map((source) => (
                  <MenuItem key={source} value={source}>
                    {formatSourceName(source)}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            {/* Date Range */}
            <FormControl fullWidth size="small">
              <InputLabel>Discovery Date</InputLabel>
              <Select
                value={filters.dateRange}
                onChange={(e) => handleFilterChange('dateRange', e.target.value)}
              >
                <MenuItem value="all">All Time</MenuItem>
                <MenuItem value="last-24-hours">Last 24 Hours</MenuItem>
                <MenuItem value="last-7-days">Last 7 Days</MenuItem>
                <MenuItem value="last-30-days">Last 30 Days</MenuItem>
                <MenuItem value="last-90-days">Last 90 Days</MenuItem>
              </Select>
            </FormControl>

            {/* Sort Options */}
            <Box sx={{ display: 'flex', gap: 1 }}>
              <FormControl fullWidth size="small">
                <InputLabel>Sort By</InputLabel>
                <Select
                  value={filters.sortBy}
                  onChange={(e) => handleFilterChange('sortBy', e.target.value)}
                >
                  <MenuItem value="confidence_score">Confidence Score</MenuItem>
                  <MenuItem value="found_at">Discovery Date</MenuItem>
                  <MenuItem value="data_quality">Data Quality</MenuItem>
                  <MenuItem value="source">Source</MenuItem>
                  <MenuItem value="title">Title</MenuItem>
                </Select>
              </FormControl>
              
              <FormControl size="small" sx={{ minWidth: 100 }}>
                <InputLabel>Order</InputLabel>
                <Select
                  value={filters.sortOrder}
                  onChange={(e) => handleFilterChange('sortOrder', e.target.value)}
                >
                  <MenuItem value="desc">Desc</MenuItem>
                  <MenuItem value="asc">Asc</MenuItem>
                </Select>
              </FormControl>
            </Box>
          </Box>

          {/* Active Filters Summary */}
          {getActiveFilterCount() > 0 && (
            <>
              <Divider sx={{ my: 2 }} />
              <Box>
                <Typography variant="subtitle2" gutterBottom>Active Filters:</Typography>
                <Stack direction="row" spacing={1} flexWrap="wrap">
                  {(filters.confidenceRange[0] > 0 || filters.confidenceRange[1] < 100) && (
                    <Chip 
                      label={`Confidence: ${filters.confidenceRange[0]}%-${filters.confidenceRange[1]}%`}
                      onDelete={() => handleFilterChange('confidenceRange', [0, 100])}
                      size="small"
                    />
                  )}
                  {filters.dataQuality.map(quality => (
                    <Chip 
                      key={quality}
                      label={`Quality: ${quality}`}
                      onDelete={() => handleFilterChange('dataQuality', filters.dataQuality.filter(q => q !== quality))}
                      size="small"
                    />
                  ))}
                  {filters.verificationStatus.map(status => (
                    <Chip 
                      key={status}
                      label={`Status: ${status}`}
                      onDelete={() => handleFilterChange('verificationStatus', filters.verificationStatus.filter(s => s !== status))}
                      size="small"
                    />
                  ))}
                  {filters.sources.map(source => (
                    <Chip 
                      key={source}
                      label={`Source: ${formatSourceName(source)}`}
                      onDelete={() => handleFilterChange('sources', filters.sources.filter(s => s !== source))}
                      size="small"
                    />
                  ))}
                  {filters.searchText && (
                    <Chip 
                      label={`Search: "${filters.searchText}"`}
                      onDelete={() => handleFilterChange('searchText', '')}
                      size="small"
                    />
                  )}
                  {filters.dateRange !== 'all' && (
                    <Chip 
                      label={`Date: ${filters.dateRange}`}
                      onDelete={() => handleFilterChange('dateRange', 'all')}
                      size="small"
                    />
                  )}
                </Stack>
              </Box>
            </>
          )}
        </Collapse>
      </CardContent>
    </Card>
  );
};

export default FilterControls;