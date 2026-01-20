"""
Web Mining Service
Implements ethical web mining for collecting alumni data from public sources
"""
import asyncio
import aiohttp
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from scholarly import scholarly
from typing import Dict, List, Optional, Any
import time
import random
import logging
from datetime import datetime, timedelta
import json
import re
from urllib.parse import urljoin, urlparse
from sqlalchemy.orm import Session
from app.models.models import Alumni, WebScrapingLog
from app.core.web_mining_config import web_mining_config
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebMiningService:
    """
    Ethical web mining service for collecting alumni data from public sources
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.config = web_mining_config
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # Use configuration for rate limiting
        self.min_delay = 2  # Default values
        self.max_delay = 5
        self.daily_request_limit = 100
        
        # Configure Chrome options for Selenium
        self.chrome_options = Options()
        self.chrome_options.add_argument('--headless')
        self.chrome_options.add_argument('--no-sandbox')
        self.chrome_options.add_argument('--disable-dev-shm-usage')
        self.chrome_options.add_argument('--disable-gpu')
        self.chrome_options.add_argument('--window-size=1920,1080')
    
    def _respect_rate_limit(self):
        """Implement respectful rate limiting"""
        delay = random.uniform(self.min_delay, self.max_delay)
        time.sleep(delay)
    
    def _log_scraping_attempt(self, alumni_db_id: int, source_url: str, source_type: str, 
                            success: bool, data_extracted: Dict = None, error_message: str = None):
        """Log scraping attempt to database"""
        log_entry = WebScrapingLog(
            alumni_id=alumni_db_id,  # Use the integer primary key
            source_url=source_url,
            source_type=source_type,
            success=success,
            data_extracted=data_extracted,
            error_message=error_message,
            scraping_date=datetime.utcnow(),
            requests_made=1
        )
        
        self.db.add(log_entry)
        self.db.commit()
        
        return log_entry
    
    def _check_daily_limits(self, source_type: str) -> bool:
        """Check if daily request limit has been reached for a source"""
        today = datetime.utcnow().date()
        daily_count = self.db.query(WebScrapingLog).filter(
            WebScrapingLog.source_type == source_type,
            WebScrapingLog.scraping_date >= today
        ).count()
        
        return daily_count < self.daily_request_limit
    
    async def search_google_scholar(self, alumni_name: str, affiliation: str = None) -> Dict[str, Any]:
        """
        Search Google Scholar for alumni publications and academic information
        """
        try:
            if not self._check_daily_limits("google_scholar"):
                raise Exception("Daily request limit reached for Google Scholar")
            
            # Construct search query
            search_query = f'"{alumni_name}"'
            if affiliation:
                search_query += f' "{affiliation}"'
            
            # Use scholarly library to search
            search_results = scholarly.search_author(search_query)
            
            extracted_data = {
                "publications": [],
                "citations": 0,
                "h_index": 0,
                "affiliations": [],
                "research_interests": []
            }
            
            # Get first few results
            for i, author in enumerate(search_results):
                if i >= 3:  # Limit to first 3 results
                    break
                
                try:
                    # Fill author details
                    author_filled = scholarly.fill(author)
                    
                    extracted_data["citations"] = author_filled.get("citedby", 0)
                    extracted_data["h_index"] = author_filled.get("hindex", 0)
                    extracted_data["affiliations"] = author_filled.get("affiliation", [])
                    extracted_data["research_interests"] = author_filled.get("interests", [])
                    
                    # Get publications
                    publications = author_filled.get("publications", [])
                    for pub in publications[:10]:  # Limit to 10 publications
                        pub_data = {
                            "title": pub.get("bib", {}).get("title", ""),
                            "year": pub.get("bib", {}).get("pub_year", ""),
                            "venue": pub.get("bib", {}).get("venue", ""),
                            "citations": pub.get("num_citations", 0)
                        }
                        extracted_data["publications"].append(pub_data)
                    
                    break  # Use first matching author
                    
                except Exception as e:
                    logger.warning(f"Error processing Google Scholar author: {e}")
                    continue
            
            self._respect_rate_limit()
            return extracted_data
            
        except Exception as e:
            logger.error(f"Google Scholar search failed: {e}")
            return {"error": str(e)}
    
    def search_university_directory(self, alumni_name: str, university_domain: str) -> Dict[str, Any]:
        """
        Search university directory/website for alumni information
        """
        try:
            if not self._check_daily_limits("university_directory"):
                raise Exception("Daily request limit reached for university directory")
            
            # Common university directory patterns
            search_urls = [
                f"https://{university_domain}/directory/search?q={alumni_name.replace(' ', '+')}",
                f"https://{university_domain}/alumni/search?name={alumni_name.replace(' ', '+')}",
                f"https://{university_domain}/people/search?q={alumni_name.replace(' ', '+')}",
            ]
            
            extracted_data = {
                "profile_url": None,
                "current_position": None,
                "department": None,
                "email": None,
                "bio": None
            }
            
            for url in search_urls:
                try:
                    response = self.session.get(url, timeout=10)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'html.parser')
                        
                        # Look for profile links and information
                        profile_links = soup.find_all('a', href=True)
                        for link in profile_links:
                            if alumni_name.lower() in link.get_text().lower():
                                extracted_data["profile_url"] = urljoin(url, link['href'])
                                break
                        
                        # Extract basic information from search results
                        text_content = soup.get_text().lower()
                        if alumni_name.lower() in text_content:
                            # Try to extract email
                            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                            emails = re.findall(email_pattern, soup.get_text())
                            if emails:
                                extracted_data["email"] = emails[0]
                        
                        break
                        
                except Exception as e:
                    logger.warning(f"Error searching university URL {url}: {e}")
                    continue
                
                self._respect_rate_limit()
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"University directory search failed: {e}")
            return {"error": str(e)}
    
    def search_linkedin_basic(self, alumni_name: str, company: str = None) -> Dict[str, Any]:
        """
        Basic LinkedIn search using public search (respects robots.txt)
        Note: This is a limited implementation due to LinkedIn's restrictions
        """
        try:
            if not self._check_daily_limits("linkedin"):
                raise Exception("Daily request limit reached for LinkedIn")
            
            # LinkedIn public search URL
            search_query = alumni_name.replace(' ', '%20')
            url = f"https://www.linkedin.com/pub/dir/{search_query}"
            
            extracted_data = {
                "profile_found": False,
                "public_profile_url": None,
                "headline": None,
                "location": None,
                "note": "Limited data due to LinkedIn's privacy policies"
            }
            
            try:
                # Use Selenium for JavaScript-heavy sites
                driver = webdriver.Chrome(options=self.chrome_options)
                driver.get(url)
                
                # Wait for page to load
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                
                # Look for profile links
                profile_links = driver.find_elements(By.CSS_SELECTOR, "a[href*='/in/']")
                
                if profile_links:
                    extracted_data["profile_found"] = True
                    extracted_data["public_profile_url"] = profile_links[0].get_attribute('href')
                
                driver.quit()
                
            except Exception as e:
                logger.warning(f"LinkedIn search with Selenium failed: {e}")
                extracted_data["error"] = str(e)
            
            self._respect_rate_limit()
            return extracted_data
            
        except Exception as e:
            logger.error(f"LinkedIn search failed: {e}")
            return {"error": str(e)}
    
    def search_research_gate(self, alumni_name: str) -> Dict[str, Any]:
        """
        Search ResearchGate for academic profiles
        """
        try:
            if not self._check_daily_limits("researchgate"):
                raise Exception("Daily request limit reached for ResearchGate")
            
            search_url = f"https://www.researchgate.net/search/researcher?q={alumni_name.replace(' ', '%20')}"
            
            extracted_data = {
                "profile_found": False,
                "profile_url": None,
                "institution": None,
                "publications_count": 0,
                "citations_count": 0,
                "research_interests": []
            }
            
            try:
                response = self.session.get(search_url, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Look for researcher profiles
                    profile_divs = soup.find_all('div', class_='nova-legacy-c-card__body')
                    
                    for div in profile_divs:
                        name_element = div.find('h3')
                        if name_element and alumni_name.lower() in name_element.get_text().lower():
                            extracted_data["profile_found"] = True
                            
                            # Extract profile URL
                            link = div.find('a', href=True)
                            if link:
                                extracted_data["profile_url"] = urljoin(search_url, link['href'])
                            
                            # Extract institution
                            institution_element = div.find('div', class_='nova-legacy-v-person-list-item__meta')
                            if institution_element:
                                extracted_data["institution"] = institution_element.get_text().strip()
                            
                            break
                
            except Exception as e:
                logger.warning(f"ResearchGate search failed: {e}")
                extracted_data["error"] = str(e)
            
            self._respect_rate_limit()
            return extracted_data
            
        except Exception as e:
            logger.error(f"ResearchGate search failed: {e}")
            return {"error": str(e)}
    
    def search_company_websites(self, alumni_name: str, company_domain: str) -> Dict[str, Any]:
        """
        Search company websites for alumni information
        """
        try:
            if not self._check_daily_limits("company_website"):
                raise Exception("Daily request limit reached for company websites")
            
            # Common company directory patterns
            search_urls = [
                f"https://{company_domain}/team",
                f"https://{company_domain}/about/team",
                f"https://{company_domain}/leadership",
                f"https://{company_domain}/people",
                f"https://{company_domain}/staff"
            ]
            
            extracted_data = {
                "profile_found": False,
                "position": None,
                "bio": None,
                "profile_url": None
            }
            
            for url in search_urls:
                try:
                    response = self.session.get(url, timeout=10)
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'html.parser')
                        
                        # Search for the alumni name in the page
                        if alumni_name.lower() in soup.get_text().lower():
                            extracted_data["profile_found"] = True
                            extracted_data["profile_url"] = url
                            
                            # Try to extract position/title
                            text_content = soup.get_text()
                            # Look for common title patterns around the name
                            name_index = text_content.lower().find(alumni_name.lower())
                            if name_index != -1:
                                # Extract text around the name
                                start = max(0, name_index - 100)
                                end = min(len(text_content), name_index + 100)
                                context = text_content[start:end]
                                
                                # Look for position indicators
                                position_keywords = ['CEO', 'CTO', 'Manager', 'Director', 'Engineer', 'Developer', 'Lead', 'Head']
                                for keyword in position_keywords:
                                    if keyword.lower() in context.lower():
                                        extracted_data["position"] = keyword
                                        break
                            
                            break
                        
                except Exception as e:
                    logger.warning(f"Error searching company URL {url}: {e}")
                    continue
                
                self._respect_rate_limit()
            
            return extracted_data
            
        except Exception as e:
            logger.error(f"Company website search failed: {e}")
            return {"error": str(e)}
    
    async def comprehensive_alumni_search(self, alumni: Alumni) -> Dict[str, Any]:
        """
        Perform comprehensive search across multiple sources
        """
        full_name = f"{alumni.first_name} {alumni.last_name}".strip()
        
        # Initialize results
        results = {
            "alumni_id": alumni.alumni_id,
            "search_timestamp": datetime.utcnow().isoformat(),
            "sources_searched": [],
            "data_found": {}
        }
        
        try:
            # 1. Google Scholar search
            logger.info(f"Searching Google Scholar for {full_name}")
            results["sources_searched"].append("google_scholar")
            
            scholar_data = await self.search_google_scholar(
                full_name, 
                alumni.faculty if alumni.faculty else None
            )
            results["data_found"]["google_scholar"] = scholar_data
            
            # Log the attempt
            self._log_scraping_attempt(
                alumni.id,  # Use the integer primary key
                f"https://scholar.google.com/citations?q={full_name.replace(' ', '+')}",
                "google_scholar",
                "error" not in scholar_data,
                scholar_data if "error" not in scholar_data else None,
                scholar_data.get("error")
            )
            
            # 2. University directory search (if we have university domain)
            # You can configure this based on your university
            university_domain = "university.edu"  # Replace with actual domain
            
            logger.info(f"Searching university directory for {full_name}")
            results["sources_searched"].append("university_directory")
            
            university_data = self.search_university_directory(full_name, university_domain)
            results["data_found"]["university_directory"] = university_data

            self._log_scraping_attempt(
                alumni.id,  # Use the integer primary key
                f"https://{university_domain}/directory/search?q={full_name.replace(' ', '+')}",
                "university_directory",
                "error" not in university_data,
                university_data if "error" not in university_data else None,
                university_data.get("error")
            )            # 3. ResearchGate search
            logger.info(f"Searching ResearchGate for {full_name}")
            results["sources_searched"].append("researchgate")
            
            rg_data = self.search_research_gate(full_name)
            results["data_found"]["researchgate"] = rg_data
            
            self._log_scraping_attempt(
                alumni.id,  # Use the integer primary key
                f"https://www.researchgate.net/search/researcher?q={full_name.replace(' ', '%20')}",
                "researchgate",
                "error" not in rg_data,
                rg_data if "error" not in rg_data else None,
                rg_data.get("error")
            )
            
            # 4. LinkedIn basic search (respecting rate limits)
            logger.info(f"Searching LinkedIn for {full_name}")
            results["sources_searched"].append("linkedin")
            
            linkedin_data = self.search_linkedin_basic(full_name)
            results["data_found"]["linkedin"] = linkedin_data
            
            self._log_scraping_attempt(
                alumni.id,  # Use the integer primary key
                f"https://www.linkedin.com/pub/dir/{full_name.replace(' ', '%20')}",
                "linkedin",
                "error" not in linkedin_data,
                linkedin_data if "error" not in linkedin_data else None,
                linkedin_data.get("error")
            )
            
            # Add summary
            results["summary"] = {
                "total_sources": len(results["sources_searched"]),
                "successful_searches": len([s for s in results["data_found"].values() if "error" not in s]),
                "profiles_found": sum(1 for data in results["data_found"].values() 
                                   if isinstance(data, dict) and data.get("profile_found", False)),
                "search_duration": "completed"
            }
            
        except Exception as e:
            logger.error(f"Comprehensive search failed for {full_name}: {e}")
            results["error"] = str(e)
        
        return results
    
    def get_scraping_history(self, alumni_id: str = None, days: int = 30) -> List[WebScrapingLog]:
        """Get scraping history for analysis"""
        query = self.db.query(WebScrapingLog)
        
        if alumni_id:
            query = query.filter(WebScrapingLog.alumni_id == alumni_id)
        
        # Filter by date range
        start_date = datetime.utcnow() - timedelta(days=days)
        query = query.filter(WebScrapingLog.scraping_date >= start_date)
        
        return query.order_by(WebScrapingLog.scraping_date.desc()).all()
    
    def get_scraping_statistics(self) -> Dict[str, Any]:
        """Get scraping statistics"""
        today = datetime.utcnow().date()
        
        stats = {
            "total_attempts": self.db.query(WebScrapingLog).count(),
            "successful_attempts": self.db.query(WebScrapingLog).filter(
                WebScrapingLog.success == True
            ).count(),
            "today_attempts": self.db.query(WebScrapingLog).filter(
                WebScrapingLog.scraping_date >= today
            ).count(),
            "sources_breakdown": {}
        }
        
        # Get breakdown by source
        sources = self.db.query(WebScrapingLog.source_type, 
                               WebScrapingLog.success).all()
        
        for source_type, success in sources:
            if source_type not in stats["sources_breakdown"]:
                stats["sources_breakdown"][source_type] = {
                    "total": 0, "successful": 0
                }
            stats["sources_breakdown"][source_type]["total"] += 1
            if success:
                stats["sources_breakdown"][source_type]["successful"] += 1
        
        return stats