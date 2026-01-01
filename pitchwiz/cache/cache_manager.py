import json
import os
import time
import logging
from pathlib import Path
from collections import deque
import threading
import numpy as np

logger = logging.getLogger('PitchWiz.Cache')

class CacheManager:
    def __init__(self, max_memory_items=1000, max_disk_items=10000, cache_dir=None):
        """Initialize the cache manager.
        
        Args:
            max_memory_items: Maximum number of items to keep in memory
            max_disk_items: Maximum number of items to keep on disk
            cache_dir: Directory to store cache files (defaults to ~/.pitchwiz/cache)
        """
        self.max_memory_items = max_memory_items
        self.max_disk_items = max_disk_items
        
        # Set up cache directory
        if cache_dir is None:
            self.cache_dir = Path.home() / '.pitchwiz' / 'cache'
        else:
            self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize memory cache
        self.memory_cache = deque(maxlen=max_memory_items)
        self.disk_cache = deque(maxlen=max_disk_items)
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Background thread for disk operations
        self.disk_thread = threading.Thread(target=self._disk_worker, daemon=True)
        self.disk_queue = deque()
        self.running = True
        self.disk_thread.start()
        
        logger.info("Cache manager initialized")
        
    def add_data(self, timestamp, pitch_data, color_data):
        """Add new data to the cache.
        
        Args:
            timestamp: Time of the data point
            pitch_data: Dictionary containing pitch information
            color_data: Dictionary containing color information
        """
        with self.lock:
            data = {
                'timestamp': timestamp,
                'pitch': pitch_data,
                'color': color_data
            }
            
            # Add to memory cache
            self.memory_cache.append(data)
            
            # Queue for disk persistence
            self.disk_queue.append(data)
            
    def get_recent_data(self, seconds=5):
        """Get recent data from memory cache.
        
        Args:
            seconds: Number of seconds of data to retrieve
            
        Returns:
            List of data points within the specified time window
        """
        with self.lock:
            current_time = time.time()
            return [data for data in self.memory_cache 
                   if current_time - data['timestamp'] <= seconds]
            
    def get_historical_data(self, start_time, end_time):
        """Get historical data from disk cache.
        
        Args:
            start_time: Start timestamp
            end_time: End timestamp
            
        Returns:
            List of data points within the specified time range
        """
        data = []
        cache_files = sorted(self.cache_dir.glob('*.json'))
        
        for cache_file in cache_files:
            try:
                with open(cache_file, 'r') as f:
                    file_data = json.load(f)
                    data.extend([d for d in file_data 
                               if start_time <= d['timestamp'] <= end_time])
            except Exception as e:
                logger.error(f"Error reading cache file {cache_file}: {e}")
                
        return data
    
    def _disk_worker(self):
        """Background thread for disk operations."""
        while self.running:
            try:
                # Process disk queue
                while self.disk_queue:
                    data = self.disk_queue.popleft()
                    self._persist_to_disk(data)
                    
                # Clean old cache files
                self._clean_old_cache()
                
                # Sleep briefly to prevent CPU overuse
                time.sleep(0.1)
                
            except Exception as e:
                logger.error(f"Error in disk worker: {e}")
                
    def _persist_to_disk(self, data):
        """Persist data to disk cache."""
        try:
            # Create cache file name based on timestamp
            timestamp = int(data['timestamp'])
            cache_file = self.cache_dir / f"pitch_data_{timestamp // 3600}.json"
            
            # Load existing data
            existing_data = []
            if cache_file.exists():
                try:
                    with open(cache_file, 'r') as f:
                        existing_data = json.load(f)
                except json.JSONDecodeError:
                    # If file is corrupted, start fresh
                    existing_data = []
                    logger.warning(f"Corrupted cache file {cache_file}, starting fresh")
                    
            # Add new data
            existing_data.append(data)
            
            # Write back to file with proper formatting
            with open(cache_file, 'w') as f:
                json.dump(existing_data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error persisting data to disk: {e}")
            
    def _clean_old_cache(self):
        """Clean old cache files."""
        try:
            # Keep only the most recent cache files
            cache_files = sorted(self.cache_dir.glob('*.json'))
            if len(cache_files) > self.max_disk_items:
                for old_file in cache_files[:-self.max_disk_items]:
                    try:
                        old_file.unlink()
                    except Exception as e:
                        logger.error(f"Error deleting old cache file {old_file}: {e}")
                    
        except Exception as e:
            logger.error(f"Error cleaning old cache: {e}")
            
    def shutdown(self):
        """Shutdown the cache manager."""
        self.running = False
        if self.disk_thread.is_alive():
            self.disk_thread.join()
        logger.info("Cache manager shut down") 