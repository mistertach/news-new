"""
url_resolver_service.py
----------------------

Background URL resolution service using Selenium.
Maintains a persistent browser instance and pre-resolves Google News URLs
for faster summarization when users click on articles.
"""

import os
import json
import time
import logging
import threading
from typing import Dict, Optional, List, Tuple
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from google_news_resolver import resolve_google_news

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cache file for resolved URLs
RESOLVED_URLS_CACHE = 'resolved_urls_cache.json'

class URLResolverService:
    """Background service that maintains a Selenium browser instance and resolves URLs."""
    
    def __init__(self):
        self.driver = None
        self.resolved_urls = {}
        self.lock = threading.Lock()
        self.is_running = False
        self.load_cache()
        
    def load_cache(self):
        """Load previously resolved URLs from cache."""
        try:
            if os.path.exists(RESOLVED_URLS_CACHE):
                with open(RESOLVED_URLS_CACHE, 'r') as f:
                    self.resolved_urls = json.load(f)
                logger.info(f"Loaded {len(self.resolved_urls)} resolved URLs from cache")
        except Exception as e:
            logger.error(f"Error loading URL cache: {e}")
            self.resolved_urls = {}
    
    def save_cache(self):
        """Save resolved URLs to cache."""
        try:
            with open(RESOLVED_URLS_CACHE, 'w') as f:
                json.dump(self.resolved_urls, f, indent=2)
            logger.info(f"Saved {len(self.resolved_urls)} resolved URLs to cache")
        except Exception as e:
            logger.error(f"Error saving URL cache: {e}")
    
    def start_browser(self):
        """Start the persistent Selenium browser instance."""
        if self.driver is not None:
            return
            
        try:
            options = Options()
            options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--disable-images')
            options.add_argument('--disable-extensions')
            options.add_argument('--disable-plugins')
            options.add_argument('--disable-java')
            options.add_argument('--disable-flash')
            options.add_argument('--user-agent=Mozilla/5.0 (compatible; NewsBot/1.0)')
            
            # Additional options to reduce resource usage
            options.add_argument('--memory-pressure-off')
            options.add_argument('--max_old_space_size=4096')
            
            self.driver = webdriver.Chrome(options=options)
            self.driver.set_page_load_timeout(30)
            self.is_running = True
            logger.info("Selenium browser started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            self.driver = None
            self.is_running = False
    
    def stop_browser(self):
        """Stop the persistent browser instance."""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Selenium browser stopped")
            except Exception as e:
                logger.error(f"Error stopping browser: {e}")
            finally:
                self.driver = None
                self.is_running = False
    
    def resolve_url_selenium(self, url: str) -> Optional[str]:
        """Resolve a single URL using Selenium."""
        if not self.driver or not self.is_running:
            self.start_browser()
            
        if not self.driver:
            return None
            
        try:
            # Set a shorter timeout for URL resolution
            self.driver.implicitly_wait(10)
            self.driver.get(url)
            
            # Wait a moment for any redirects to complete
            time.sleep(2)
            
            resolved_url = self.driver.current_url
            
            # Validate that we got a real URL and not an error page
            if resolved_url and resolved_url != url and not resolved_url.startswith('data:'):
                logger.info(f"Selenium resolved: {url[:50]}... -> {resolved_url[:50]}...")
                return resolved_url
            else:
                logger.warning(f"Selenium resolution failed for: {url[:50]}...")
                return None
                
        except TimeoutException:
            logger.warning(f"Timeout resolving URL: {url[:50]}...")
            return None
        except WebDriverException as e:
            logger.error(f"WebDriver error resolving URL {url[:50]}...: {e}")
            # Try to restart browser if it crashed
            self.stop_browser()
            return None
        except Exception as e:
            logger.error(f"Unexpected error resolving URL {url[:50]}...: {e}")
            return None
    
    def resolve_url(self, url: str) -> str:
        """Resolve a URL using the best available method."""
        with self.lock:
            # Check cache first
            if url in self.resolved_urls:
                logger.info(f"URL found in cache: {url[:50]}...")
                return self.resolved_urls[url]
            
            resolved_url = None
            
            # Try fast resolver first for Google News URLs
            if 'news.google.com' in url:
                try:
                    resolved_url = resolve_google_news(url)
                    if resolved_url and resolved_url != url:
                        logger.info(f"Fast resolver succeeded for: {url[:50]}...")
                    else:
                        resolved_url = None
                except Exception as e:
                    logger.warning(f"Fast resolver failed for {url[:50]}...: {e}")
                    resolved_url = None
            
            # Fallback to Selenium if fast resolver failed
            if not resolved_url:
                resolved_url = self.resolve_url_selenium(url)
            
            # If both failed, use original URL
            if not resolved_url:
                resolved_url = url
                logger.warning(f"All resolution methods failed, using original URL: {url[:50]}...")
            
            # Cache the result
            self.resolved_urls[url] = resolved_url
            return resolved_url
    
    def resolve_urls_batch(self, urls: List[str]) -> Dict[str, str]:
        """Resolve multiple URLs in batch."""
        logger.info(f"Starting batch resolution of {len(urls)} URLs")
        
        results = {}
        for i, url in enumerate(urls):
            try:
                resolved = self.resolve_url(url)
                results[url] = resolved
                logger.info(f"Progress: {i+1}/{len(urls)} URLs resolved")
                
                # Small delay to be respectful to servers
                time.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Error resolving URL {url[:50]}...: {e}")
                results[url] = url  # Use original URL as fallback
        
        # Save cache after batch processing
        self.save_cache()
        
        logger.info(f"Batch resolution completed: {len(results)} URLs processed")
        return results
    
    def get_resolved_url(self, original_url: str) -> str:
        """Get the resolved URL for a given original URL."""
        with self.lock:
            return self.resolved_urls.get(original_url, original_url)
    
    def pre_resolve_articles(self, articles: List[Tuple]) -> None:
        """Pre-resolve URLs for a list of articles in the background."""
        urls_to_resolve = []
        
        # Extract URLs from articles (assuming articles are tuples with URL at index 1)
        for article in articles:
            if len(article) > 1:
                url = article[1]  # URL is typically at index 1
                if url not in self.resolved_urls:
                    urls_to_resolve.append(url)
        
        if urls_to_resolve:
            logger.info(f"Pre-resolving {len(urls_to_resolve)} new URLs in background")
            
            # Run resolution in a separate thread to avoid blocking
            def resolve_in_background():
                self.resolve_urls_batch(urls_to_resolve)
            
            threading.Thread(target=resolve_in_background, daemon=True).start()
        else:
            logger.info("All URLs already resolved, no background work needed")
    
    def cleanup(self):
        """Cleanup resources."""
        self.save_cache()
        self.stop_browser()

# Global instance
url_resolver_service = URLResolverService()

# Cleanup on module exit
import atexit
atexit.register(url_resolver_service.cleanup)
