"""
Web Mining Configuration
Configuration settings for different web mining sources
"""
from typing import Dict, List
from dataclasses import dataclass

@dataclass
class SourceConfig:
    """Configuration for a web mining source"""
    name: str
    enabled: bool
    daily_limit: int
    rate_limit_min: int  # Minimum seconds between requests
    rate_limit_max: int  # Maximum seconds between requests
    timeout: int  # Request timeout in seconds
    requires_consent: bool
    description: str

class WebMiningConfig:
    """Configuration manager for web mining sources"""
    
    def __init__(self):
        self.sources = {
            "google_scholar": SourceConfig(
                name="Google Scholar",
                enabled=True,
                daily_limit=50,  # Conservative limit
                rate_limit_min=3,
                rate_limit_max=8,
                timeout=15,
                requires_consent=True,
                description="Academic publications and citations from Google Scholar"
            ),
            
            "university_directory": SourceConfig(
                name="University Directory",
                enabled=True,
                daily_limit=100,
                rate_limit_min=2,
                rate_limit_max=5,
                timeout=10,
                requires_consent=True,
                description="University staff and alumni directories"
            ),
            
            "researchgate": SourceConfig(
                name="ResearchGate",
                enabled=True,
                daily_limit=75,
                rate_limit_min=2,
                rate_limit_max=6,
                timeout=12,
                requires_consent=True,
                description="Academic profiles and research from ResearchGate"
            ),
            
            "linkedin": SourceConfig(
                name="LinkedIn",
                enabled=False,  # Disabled by default due to restrictions
                daily_limit=20,  # Very conservative
                rate_limit_min=10,
                rate_limit_max=20,
                timeout=15,
                requires_consent=True,
                description="Professional profiles from LinkedIn (limited functionality)"
            ),
            
            "company_websites": SourceConfig(
                name="Company Websites",
                enabled=True,
                daily_limit=80,
                rate_limit_min=2,
                rate_limit_max=5,
                timeout=10,
                requires_consent=True,
                description="Team pages and employee directories from company websites"
            ),
            
            "university_news": SourceConfig(
                name="University News",
                enabled=True,
                daily_limit=60,
                rate_limit_min=2,
                rate_limit_max=4,
                timeout=8,
                requires_consent=True,
                description="News articles and press releases from university websites"
            )
        }
        
        # University-specific configurations
        self.university_domains = [
            "university.edu",  # Replace with actual university domain
            "alumni.university.edu",
            "news.university.edu"
        ]
        
        # Common search patterns for different types of information
        self.search_patterns = {
            "academic": [
                "publications", "research", "scholar", "academic", "professor", 
                "researcher", "phd", "doctorate", "faculty"
            ],
            "professional": [
                "ceo", "cto", "manager", "director", "engineer", "developer",
                "consultant", "analyst", "lead", "head", "president", "founder"
            ],
            "achievements": [
                "award", "honor", "recognition", "achievement", "fellowship",
                "grant", "prize", "medal", "distinction"
            ]
        }
        
        # Ethical guidelines
        self.ethical_guidelines = {
            "respect_robots_txt": True,
            "respect_rate_limits": True,
            "require_consent": True,
            "public_data_only": True,
            "no_personal_information": True,
            "comply_with_gdpr": True,
            "log_all_attempts": True,
            "allow_opt_out": True
        }
    
    def get_source_config(self, source_name: str) -> SourceConfig:
        """Get configuration for a specific source"""
        return self.sources.get(source_name)
    
    def get_enabled_sources(self) -> List[str]:
        """Get list of enabled sources"""
        return [name for name, config in self.sources.items() if config.enabled]
    
    def is_source_enabled(self, source_name: str) -> bool:
        """Check if a source is enabled"""
        config = self.get_source_config(source_name)
        return config.enabled if config else False
    
    def get_daily_limit(self, source_name: str) -> int:
        """Get daily request limit for a source"""
        config = self.get_source_config(source_name)
        return config.daily_limit if config else 0
    
    def get_rate_limits(self, source_name: str) -> tuple:
        """Get rate limit range for a source"""
        config = self.get_source_config(source_name)
        if config:
            return (config.rate_limit_min, config.rate_limit_max)
        return (2, 5)  # Default
    
    def update_source_config(self, source_name: str, **kwargs):
        """Update configuration for a source"""
        if source_name in self.sources:
            config = self.sources[source_name]
            for key, value in kwargs.items():
                if hasattr(config, key):
                    setattr(config, key, value)
    
    def add_university_domain(self, domain: str):
        """Add a university domain to search"""
        if domain not in self.university_domains:
            self.university_domains.append(domain)
    
    def get_all_configs(self) -> Dict:
        """Get all source configurations as dictionary"""
        return {
            name: {
                "name": config.name,
                "enabled": config.enabled,
                "daily_limit": config.daily_limit,
                "rate_limit_range": f"{config.rate_limit_min}-{config.rate_limit_max}s",
                "timeout": config.timeout,
                "requires_consent": config.requires_consent,
                "description": config.description
            }
            for name, config in self.sources.items()
        }

# Global configuration instance
web_mining_config = WebMiningConfig()