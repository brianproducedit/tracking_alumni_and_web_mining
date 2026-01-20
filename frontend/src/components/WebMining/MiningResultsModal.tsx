import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Box,
  Typography,
  Tabs,
  Tab,
  Card,
  CardContent,
  CardHeader,
  Chip,
  Avatar,
  IconButton,
  Tooltip,
  LinearProgress,
  List,
  ListItem,
  ListItemText,
  Badge,
  Stack,
  Alert,
} from '@mui/material';
import {
  Close as CloseIcon,
  CheckCircle as VerifyIcon,
  Cancel as DismissIcon,
  Merge as MergeIcon,
  Edit as EditIcon,
  Download as ExportIcon,
  ExpandMore as ExpandMoreIcon,
  School as SchoolIcon,
  Work as WorkIcon,
  Article as PublicationIcon,
  Star as StarIcon,
  Verified as VerifiedIcon,
  Info as InfoIcon,
} from '@mui/icons-material';
import type { MiningResultSummary, MiningResultDetail, ProfileData } from '../../types/miningResults';
import FilterControls, { type ResultFilters } from './FilterControls';
import { applyResultFilters } from '../../utils/filterUtils';

interface MiningResultsModalProps {
  open: boolean;
  onClose: () => void;
  alumniId: string;
  alumniName?: string;
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

const TabPanel: React.FC<TabPanelProps> = ({ children, value, index, ...other }) => (
  <div
    role="tabpanel"
    hidden={value !== index}
    id={`mining-results-tabpanel-${index}`}
    aria-labelledby={`mining-results-tab-${index}`}
    {...other}
  >
    {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
  </div>
);

const MiningResultsModal: React.FC<MiningResultsModalProps> = ({
  open,
  onClose,
  alumniId,
  alumniName
}) => {
  const [loading, setLoading] = useState(false);
  const [tabValue, setTabValue] = useState(0);
  const [resultsData, setResultsData] = useState<MiningResultSummary | null>(null);
  const [expandedResults, setExpandedResults] = useState<Set<string>>(new Set());
  
  // Filter state
  const [filters, setFilters] = useState<ResultFilters>({
    confidenceRange: [0, 100],
    dataQuality: [],
    verificationStatus: [],
    sources: [],
    searchText: '',
    dateRange: 'all',
    sortBy: 'confidence_score',
    sortOrder: 'desc'
  });
  
  // Filtered results based on current tab and filters
  const [filteredResults, setFilteredResults] = useState<MiningResultDetail[]>([]);
  const [allResults, setAllResults] = useState<MiningResultDetail[]>([]);

  useEffect(() => {
    if (open && alumniId) {
      loadMiningResults();
    }
  }, [open, alumniId]);

  // Update filtered results when data or filters change
  useEffect(() => {
    if (!resultsData) return;

    let currentResults: MiningResultDetail[] = [];
    
    if (tabValue === 0) {
      // All results tab - combine all sources
      currentResults = Object.values(resultsData.results_by_source)
        .flatMap(sourceData => sourceData.results);
    } else {
      // Individual source tab
      const sourceIndex = tabValue - 1;
      const sourceName = resultsData.sources_searched[sourceIndex];
      currentResults = resultsData.results_by_source[sourceName]?.results || [];
    }

    setAllResults(currentResults);
    const filtered = applyResultFilters(currentResults, filters);
    setFilteredResults(filtered);
  }, [resultsData, tabValue, filters]);

  const loadMiningResults = async () => {
    setLoading(true);
    try {
      // In real implementation, this would fetch from webMiningService.getHistory(alumniId)
      // For demo, we'll generate mock detailed results
      const mockResults = generateMockResults(alumniId, alumniName || 'Unknown Alumni');
      setResultsData(mockResults);
      
      // Reset filters when loading new data
      setFilters({
        confidenceRange: [0, 100],
        dataQuality: [],
        verificationStatus: [],
        sources: [],
        searchText: '',
        dateRange: 'all',
        sortBy: 'confidence_score',
        sortOrder: 'desc'
      });
    } catch (error) {
      console.error('Failed to load mining results:', error);
    } finally {
      setLoading(false);
    }
  };

  const generateMockResults = (alumniId: string, name: string): MiningResultSummary => {
    const sources = ['google_scholar', 'linkedin', 'researchgate', 'university_directory', 'company_websites'];
    const resultsBySource: any = {};

    sources.forEach(source => {
      const resultCount = Math.floor(Math.random() * 6) + 2; // 2-7 results per source
      const results: MiningResultDetail[] = [];

      for (let i = 0; i < resultCount; i++) {
        results.push({
          id: `${source}_result_${i + 1}`,
          source: source as any,
          url: `https://${source}.com/profile/${alumniId}_${i + 1}`,
          title: generateMockTitle(source, name, i),
          confidence_score: Math.floor(Math.random() * 40) + 60, // 60-100
          is_verified: Math.random() > 0.7,
          is_potential_match: Math.random() > 0.3,
          data_quality: ['high', 'medium', 'low'][Math.floor(Math.random() * 3)] as any,
          found_at: new Date(Date.now() - Math.random() * 7 * 24 * 60 * 60 * 1000), // Within last 7 days
          profile_data: generateMockProfileData(source, name),
          verification_status: ['unverified', 'verified', 'dismissed'][Math.floor(Math.random() * 3)] as any,
          notes: Math.random() > 0.8 ? 'Manually reviewed and verified' : undefined
        });
      }

      resultsBySource[source] = {
        total: results.length,
        high_confidence: results.filter(r => r.confidence_score >= 80).length,
        verified: results.filter(r => r.is_verified).length,
        results
      };
    });

    const totalResults = Object.values(resultsBySource).reduce((sum: number, source: any) => sum + source.total, 0);
    const highConfidenceResults = Object.values(resultsBySource).reduce((sum: number, source: any) => sum + source.high_confidence, 0);

    return {
      alumni_id: alumniId,
      alumni_name: name,
      total_results: totalResults,
      high_confidence_results: highConfidenceResults,
      verified_results: Object.values(resultsBySource).reduce((sum: number, source: any) => sum + source.verified, 0),
      sources_searched: sources,
      mining_date: new Date(),
      results_by_source: resultsBySource,
      overall_confidence: Math.floor((highConfidenceResults / totalResults) * 100),
      data_completeness: Math.floor(Math.random() * 30) + 70, // 70-100%
      recommended_actions: [
        'Review high-confidence matches for verification',
        'Merge duplicate profiles from different sources',
        'Update alumni contact information'
      ]
    };
  };

  const generateMockTitle = (source: string, name: string, index: number): string => {
    const titles: { [key: string]: string[] } = {
      google_scholar: [`Dr. ${name} - Research Publications`, `${name} - Academic Profile`, `Publications by ${name}`],
      linkedin: [`${name} - Senior Software Engineer`, `${name} | Marketing Director`, `${name} - Consultant`],
      researchgate: [`${name} Research Profile`, `Dr. ${name} - Researcher`, `${name} Publications`],
      university_directory: [`${name} - Alumni Directory`, `Graduate: ${name}`, `${name} - Class of 2018`],
      company_websites: [`${name} - Team Member`, `About ${name}`, `${name} - Employee Profile`]
    };
    
    const sourceOptions = titles[source] || [`${name} - Profile ${index + 1}`];
    return sourceOptions[index % sourceOptions.length];
  };

  const generateMockProfileData = (source: string, name: string): ProfileData => {
    const baseData: ProfileData = {
      name,
      email: Math.random() > 0.5 ? `${name.toLowerCase().replace(' ', '.')}@email.com` : undefined,
      location: ['Manila, Philippines', 'Cebu City, Philippines', 'Davao, Philippines'][Math.floor(Math.random() * 3)],
    };

    switch (source) {
      case 'linkedin':
        return {
          ...baseData,
          title: 'Senior Software Engineer',
          company: 'Tech Solutions Inc.',
          experience: [
            {
              company: 'Tech Solutions Inc.',
              title: 'Senior Software Engineer',
              start_date: '2020-01',
              is_current: true
            }
          ],
          skills: ['React', 'TypeScript', 'Python', 'Machine Learning']
        };
      
      case 'google_scholar':
        return {
          ...baseData,
          title: 'Research Scientist',
          education: [
            {
              institution: 'University of the Philippines',
              degree: 'PhD Computer Science',
              end_year: 2018
            }
          ],
          publications: [
            {
              title: 'Machine Learning Applications in Web Mining',
              authors: [name, 'Co-Author'],
              year: 2023,
              citations: 15
            }
          ]
        };
      
      default:
        return baseData;
    }
  };

  const handleResultAction = async (resultId: string, action: string) => {
    console.log(`Performing ${action} on result ${resultId}`);
    // Implement actual result actions here
    switch (action) {
      case 'verify':
        // Update result verification status
        break;
      case 'dismiss':
        // Mark result as dismissed
        break;
      case 'merge':
        // Open merge dialog
        break;
    }
  };

  const toggleResultExpansion = (resultId: string) => {
    const newExpanded = new Set(expandedResults);
    if (newExpanded.has(resultId)) {
      newExpanded.delete(resultId);
    } else {
      newExpanded.add(resultId);
    }
    setExpandedResults(newExpanded);
  };

  const getSourceIcon = (source: string) => {
    const icons: { [key: string]: React.ReactNode } = {
      google_scholar: <SchoolIcon />,
      linkedin: <WorkIcon />,
      researchgate: <PublicationIcon />,
      university_directory: <SchoolIcon />,
      company_websites: <WorkIcon />
    };
    return icons[source] || <InfoIcon />;
  };

  const getSourceColor = (source: string) => {
    const colors: { [key: string]: string } = {
      google_scholar: '#4285F4',
      linkedin: '#0077B5',
      researchgate: '#00D4AA',
      university_directory: '#FF6B6B',
      company_websites: '#4ECDC4'
    };
    return colors[source] || '#8884d8';
  };

  const getConfidenceColor = (score: number) => {
    if (score >= 80) return 'success';
    if (score >= 60) return 'warning';
    return 'error';
  };

  const renderResultCard = (result: MiningResultDetail) => (
    <Card key={result.id} sx={{ mb: 2 }} variant="outlined">
      <CardHeader
        avatar={
          <Badge
            badgeContent={result.confidence_score}
            color={getConfidenceColor(result.confidence_score) as any}
            sx={{ '& .MuiBadge-badge': { fontSize: '0.7rem' } }}
          >
            <Avatar sx={{ bgcolor: getSourceColor(result.source) }}>
              {getSourceIcon(result.source)}
            </Avatar>
          </Badge>
        }
        title={
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Typography variant="subtitle1">{result.title}</Typography>
            {result.is_verified && <VerifiedIcon color="success" fontSize="small" />}
            {result.is_potential_match && <StarIcon color="warning" fontSize="small" />}
          </Box>
        }
        subheader={
          <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
            <Chip label={result.data_quality} size="small" color={
              result.data_quality === 'high' ? 'success' : 
              result.data_quality === 'medium' ? 'warning' : 'error'
            } />
            <Chip label={result.verification_status} size="small" variant="outlined" />
          </Box>
        }
        action={
          <Box>
            <IconButton onClick={() => toggleResultExpansion(result.id)}>
              <ExpandMoreIcon 
                sx={{
                  transform: expandedResults.has(result.id) ? 'rotate(180deg)' : 'rotate(0deg)',
                  transition: 'transform 0.2s'
                }}
              />
            </IconButton>
          </Box>
        }
      />
      
      {expandedResults.has(result.id) && (
        <CardContent>
          <Box sx={{ display: 'flex', gap: 2 }}>
            <Box sx={{ width: '50%' }}>
              <Typography variant="subtitle2" gutterBottom>Profile Data</Typography>
              <List dense>
                {result.profile_data.email && (
                  <ListItem>
                    <ListItemText primary="Email" secondary={result.profile_data.email} />
                  </ListItem>
                )}
                {result.profile_data.title && (
                  <ListItem>
                    <ListItemText primary="Title" secondary={result.profile_data.title} />
                  </ListItem>
                )}
                {result.profile_data.company && (
                  <ListItem>
                    <ListItemText primary="Company" secondary={result.profile_data.company} />
                  </ListItem>
                )}
                {result.profile_data.location && (
                  <ListItem>
                    <ListItemText primary="Location" secondary={result.profile_data.location} />
                  </ListItem>
                )}
              </List>
            </Box>
            
            <Box sx={{ width: '50%' }}>
              <Typography variant="subtitle2" gutterBottom>Actions</Typography>
              <Stack direction="row" spacing={1}>
                <Tooltip title="Mark as Verified">
                  <IconButton 
                    color="success" 
                    onClick={() => handleResultAction(result.id, 'verify')}
                  >
                    <VerifyIcon />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Dismiss Result">
                  <IconButton 
                    color="error" 
                    onClick={() => handleResultAction(result.id, 'dismiss')}
                  >
                    <DismissIcon />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Merge with Profile">
                  <IconButton 
                    color="primary" 
                    onClick={() => handleResultAction(result.id, 'merge')}
                  >
                    <MergeIcon />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Edit Details">
                  <IconButton onClick={() => handleResultAction(result.id, 'edit')}>
                    <EditIcon />
                  </IconButton>
                </Tooltip>
              </Stack>
              
              <Box sx={{ mt: 2 }}>
                <Typography variant="caption" color="text.secondary">
                  Found: {result.found_at.toLocaleDateString()}
                </Typography>
                <br />
                <Typography variant="caption" color="text.secondary">
                  URL: <a href={result.url} target="_blank" rel="noopener">{result.url}</a>
                </Typography>
              </Box>
            </Box>
          </Box>
        </CardContent>
      )}
    </Card>
  );

  if (!resultsData) return null;

  return (
    <Dialog 
      open={open} 
      onClose={onClose} 
      maxWidth="xl" 
      fullWidth
      PaperProps={{ sx: { height: '90vh' } }}
    >
      <DialogTitle>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Typography variant="h5">
            Mining Results: {resultsData.alumni_name}
          </Typography>
          <IconButton onClick={onClose}>
            <CloseIcon />
          </IconButton>
        </Box>
      </DialogTitle>

      <DialogContent dividers>
        {loading ? (
          <Box sx={{ p: 4, textAlign: 'center' }}>
            <LinearProgress />
            <Typography sx={{ mt: 2 }}>Loading mining results...</Typography>
          </Box>
        ) : (
          <>
            {/* Summary Cards */}
            <Box sx={{ display: 'flex', gap: 2, mb: 3 }}>
              <Box sx={{ flex: 1 }}>
                <Card>
                  <CardContent sx={{ textAlign: 'center' }}>
                    <Typography variant="h4" color="primary">
                      {resultsData.total_results}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Total Results
                    </Typography>
                  </CardContent>
                </Card>
              </Box>
              
              <Box sx={{ flex: 1 }}>
                <Card>
                  <CardContent sx={{ textAlign: 'center' }}>
                    <Typography variant="h4" color="success.main">
                      {resultsData.high_confidence_results}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      High Confidence
                    </Typography>
                  </CardContent>
                </Card>
              </Box>
              
              <Box sx={{ flex: 1 }}>
                <Card>
                  <CardContent sx={{ textAlign: 'center' }}>
                    <Typography variant="h4" color="info.main">
                      {resultsData.verified_results}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Verified
                    </Typography>
                  </CardContent>
                </Card>
              </Box>
              
              <Box sx={{ flex: 1 }}>
                <Card>
                  <CardContent sx={{ textAlign: 'center' }}>
                    <Typography variant="h4" color="warning.main">
                      {resultsData.overall_confidence}%
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Overall Confidence
                    </Typography>
                  </CardContent>
                </Card>
              </Box>
            </Box>

            {/* Recommended Actions */}
            <Alert severity="info" sx={{ mb: 3 }}>
              <Typography variant="subtitle2" gutterBottom>Recommended Actions:</Typography>
              <ul style={{ margin: 0, paddingLeft: '20px' }}>
                {resultsData.recommended_actions.map((action, index) => (
                  <li key={index}>{action}</li>
                ))}
              </ul>
            </Alert>

            {/* Advanced Filter Controls */}
            <FilterControls
              filters={filters}
              onFiltersChange={setFilters}
              availableSources={resultsData.sources_searched}
              resultCount={allResults.length}
              filteredCount={filteredResults.length}
            />

            {/* Source Tabs */}
            <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
              <Tabs value={tabValue} onChange={(_, newValue) => setTabValue(newValue)}>
                <Tab label="All Results" />
                {resultsData.sources_searched.map((source) => (
                  <Tab 
                    key={source}
                    label={
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        {getSourceIcon(source)}
                        {source.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                        <Chip 
                          label={resultsData.results_by_source[source]?.total || 0}
                          size="small"
                          color="primary"
                        />
                      </Box>
                    }
                  />
                ))}
              </Tabs>
            </Box>

            {/* All Results Tab */}
            <TabPanel value={tabValue} index={0}>
              <Typography variant="h6" gutterBottom>
                All Mining Results ({filteredResults.length} of {allResults.length} shown)
              </Typography>
              {filteredResults.length === 0 ? (
                <Box sx={{ textAlign: 'center', py: 4 }}>
                  <Typography variant="body1" color="text.secondary">
                    No results match your current filters
                  </Typography>
                  <Button 
                    variant="outlined" 
                    onClick={() => setFilters({
                      confidenceRange: [0, 100],
                      dataQuality: [],
                      verificationStatus: [],
                      sources: [],
                      searchText: '',
                      dateRange: 'all',
                      sortBy: 'confidence_score',
                      sortOrder: 'desc'
                    })}
                    sx={{ mt: 2 }}
                  >
                    Clear All Filters
                  </Button>
                </Box>
              ) : (
                filteredResults.map(renderResultCard)
              )}
            </TabPanel>

            {/* Individual Source Tabs */}
            {resultsData.sources_searched.map((source, index) => (
              <TabPanel key={source} value={tabValue} index={index + 1}>
                <Typography variant="h6" gutterBottom>
                  {source.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())} Results
                </Typography>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                  {filteredResults.length} of {allResults.length} results shown
                </Typography>
                {filteredResults.length === 0 ? (
                  <Box sx={{ textAlign: 'center', py: 4 }}>
                    <Typography variant="body1" color="text.secondary">
                      No results from this source match your current filters
                    </Typography>
                  </Box>
                ) : (
                  filteredResults.map(renderResultCard)
                )}
              </TabPanel>
            ))}
          </>
        )}
      </DialogContent>

      <DialogActions>
        <Button startIcon={<ExportIcon />} variant="outlined">
          Export Results
        </Button>
        <Button onClick={onClose} variant="contained">
          Close
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default MiningResultsModal;