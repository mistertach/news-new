"""
enhanced_url_resolver.py
------------------------

Enhanced URL resolution service with intelligent Selenium preloading.
Maintains a singleton WebDriver with health checks and automatic reinitialization.
"""

import os
import json
import time
import logging
import threading
import datetime
from typing import Dict, Optional, List, Tuple, Union
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException, InvalidSessionIdException
from google_news_resolver import resolve_google_news
from urllib.parse import urlparse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cache file for resolved URLs
RESOLVED_URLS_CACHE = 'resolved_urls_cache.json'

# Browser management settings
MAX_IDLE_TIME = 3600  # 1 hour in seconds
HEALTH_CHECK_INTERVAL = 300  # 5 minutes in seconds

class EnhancedURLResolver:
    """
    Enhanced URL resolution service with intelligent Selenium preloading.
    Features:
    - Singleton WebDriver that initializes on first use
    - Health check mechanism to verify browser is responsive
    - Auto-reinitialize after idle time or health check failures
    - Graceful fallbacks for resolution failures
    """
    
    def __init__(self):
        self.driver = None
        self.driver_lock = threading.Lock()
        self.resolved_urls = {}
        self.last_activity_time = None
        self.health_check_thread = None
        self.shutdown_flag = threading.Event()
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
        """Start the Selenium browser instance if not already running."""
        with self.driver_lock:
            if self.driver is not None:
                logger.info("Browser already started")
                return True
                
            try:
                logger.info("Starting new browser instance")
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
                
                self.driver = webdriver.Chrome(options=options)
                self.driver.set_page_load_timeout(30)
                self.last_activity_time = time.time()
                
                # Start health check thread if not already running
                if not self.health_check_thread or not self.health_check_thread.is_alive():
                    self.start_health_check_thread()
                
                logger.info("Selenium browser started successfully")
                return True
                
            except Exception as e:
                logger.error(f"Failed to start browser: {e}")
                self.driver = None
                return False
    
    def stop_browser(self):
        """Stop the browser instance if it's running."""
        with self.driver_lock:
            if self.driver:
                try:
                    self.driver.quit()
                    logger.info("Selenium browser stopped")
                except Exception as e:
                    logger.error(f"Error stopping browser: {e}")
                finally:
                    self.driver = None
                    self.last_activity_time = None
    
    def is_browser_healthy(self) -> bool:
        """Check if the browser is responsive and healthy."""
        if not self.driver:
            return False
            
        try:
            # Try a simple operation to check if browser is responsive
            self.driver.execute_script("return navigator.userAgent")
            return True
        except (WebDriverException, InvalidSessionIdException):
            logger.warning("Browser health check failed")
            return False
    
    def refresh_browser_if_needed(self) -> bool:
        """Check if browser needs refreshing and restart if needed."""
        with self.driver_lock:
            # Check if browser exists
            if not self.driver:
                return self.start_browser()
                
            # Check idle time
            current_time = time.time()
            if self.last_activity_time and (current_time - self.last_activity_time) > MAX_IDLE_TIME:
                logger.info(f"Browser idle for too long ({(current_time - self.last_activity_time):.1f}s > {MAX_IDLE_TIME}s). Restarting...")
                self.stop_browser()
                return self.start_browser()
                
            # Check health
            if not self.is_browser_healthy():
                logger.info("Browser is unhealthy. Restarting...")
                self.stop_browser()
                return self.start_browser()
                
            return True
    
    def start_health_check_thread(self):
        """Start a thread that periodically checks browser health."""
        def health_check_loop():
            while not self.shutdown_flag.is_set():
                # Only perform checks if driver exists
                if self.driver:
                    self.refresh_browser_if_needed()
                # Sleep between checks
                self.shutdown_flag.wait(HEALTH_CHECK_INTERVAL)
                
        self.health_check_thread = threading.Thread(
            target=health_check_loop, 
            name="BrowserHealthCheck",
            daemon=True
        )
        self.health_check_thread.start()
        logger.info("Browser health check thread started")
    
    def resolve_url(self, url: str, force_selenium: bool = False) -> str:
        """
        Resolve a URL using the optimal strategy.
        
        Args:
            url: The URL to resolve
            force_selenium: If True, will use Selenium even for URLs that might be resolved faster
                            with other methods
                            
        Returns:
            The resolved URL, or the original URL if resolution fails
        """
        # Check cache first
        if url in self.resolved_urls:
            logger.info(f"URL found in cache: {url[:50]}...")
            return self.resolved_urls[url]
        
        resolved_url = None
        
        # Try fast resolver first for Google News URLs unless forced to use Selenium
        if 'news.google.com' in url and not force_selenium:
            try:
                resolved_url = resolve_google_news(url)
                if resolved_url and resolved_url != url:
                    logger.info(f"Fast resolver succeeded for: {url[:50]}...")
                else:
                    resolved_url = None
            except Exception as e:
                logger.warning(f"Fast resolver failed for {url[:50]}...: {e}")
                resolved_url = None
        
        # Fallback to Selenium if fast resolver failed or was skipped
        if not resolved_url:
            resolved_url = self.resolve_url_selenium(url)
        
        # If both failed, use original URL
        if not resolved_url:
            resolved_url = url
            logger.warning(f"All resolution methods failed, using original URL: {url[:50]}...")
        
        # Cache the result
        self.resolved_urls[url] = resolved_url
        
        # Periodically save cache (every 10 URLs)
        if len(self.resolved_urls) % 10 == 0:
            self.save_cache()
            
        return resolved_url
    
    def resolve_url_selenium(self, url: str) -> Optional[str]:
        """Resolve a URL using Selenium."""
        # Make sure browser is ready
        if not self.refresh_browser_if_needed():
            logger.error("Failed to start or refresh browser")
            return None
        
        with self.driver_lock:
            # Update last activity time
            self.last_activity_time = time.time()
            
            try:
                # Navigate to the URL
                self.driver.set_page_load_timeout(20)  # Shorter timeout
                self.driver.get(url)
                
                # Wait a moment for redirects to complete
                time.sleep(1.5)
                
                # Get the final URL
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
            except (WebDriverException, InvalidSessionIdException) as e:
                logger.error(f"WebDriver error resolving URL {url[:50]}...: {e}")
                # Don't try to restart here as it's locked - will be restarted on next attempt
                return None
            except Exception as e:
                logger.error(f"Unexpected error resolving URL {url[:50]}...: {e}")
                return None
    
    def get_resolved_url(self, original_url: str) -> str:
        """Get a previously resolved URL from cache, or return the original."""
        return self.resolved_urls.get(original_url, original_url)
    
    def cleanup(self):
        """Clean up resources before shutdown."""
        logger.info("Cleaning up URL resolver resources")
        self.save_cache()
        self.shutdown_flag.set()
        self.stop_browser()

# Global singleton instance
enhanced_resolver = EnhancedURLResolver()

# Register cleanup on module exit
import atexit
atexit.register(enhanced_resolver.cleanup)
