"""
Agriverse Platform - Distributed Storage Solution for Satellite Imagery
"""
import os
import shutil
import json
import logging
import hashlib
import time
from datetime import datetime, timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

# Setup logging
logger = logging.getLogger(__name__)

class StorageTier:
    """
    Storage tier configuration
    """
    def __init__(self, name, path, max_size_gb=None, retention_days=None, is_archive=False):
        """
        Initialize a storage tier
        
        Args:
            name (str): Name of the tier
            path (str): Path to the storage location
            max_size_gb (float, optional): Maximum size in GB
            retention_days (int, optional): Retention period in days
            is_archive (bool): Whether this tier is an archive
        """
        self.name = name
        self.path = Path(path)
        self.max_size_gb = max_size_gb
        self.retention_days = retention_days
        self.is_archive = is_archive
        
        # Create directory if it doesn't exist
        self.path.mkdir(parents=True, exist_ok=True)
    
    def get_usage_gb(self):
        """Get current usage in GB"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(self.path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                if os.path.exists(fp):
                    total_size += os.path.getsize(fp)
        
        return total_size / (1024 * 1024 * 1024)  # Convert bytes to GB
    
    def is_full(self):
        """Check if the tier is full"""
        if self.max_size_gb is None:
            return False
        
        return self.get_usage_gb() >= self.max_size_gb
    
    def get_files_to_prune(self):
        """Get files that need to be pruned based on retention policy"""
        if self.retention_days is None:
            return []
            
        cutoff_date = datetime.now() - timedelta(days=self.retention_days)
        files_to_prune = []
        
        for filepath in self.path.glob('**/*'):
            if filepath.is_file():
                # Check modification time
                mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
                if mtime < cutoff_date:
                    files_to_prune.append(filepath)
        
        return files_to_prune


class DistributedStorageManager:
    """
    Manages distributed storage across multiple tiers
    """
    
    def __init__(self, config=None):
        """
        Initialize the storage manager
        
        Args:
            config (dict, optional): Configuration for storage tiers
        """
        self.tiers = []
        
        if config:
            self.configure(config)
        else:
            # Default configuration
            self._configure_default()
    
    def _configure_default(self):
        """Configure default storage tiers"""
        # Hot storage (fast access, limited retention)
        hot_storage = StorageTier(
            name="hot",
            path="uploads/hot_storage",
            max_size_gb=10,
            retention_days=30,
            is_archive=False
        )
        
        # Warm storage (medium access, longer retention)
        warm_storage = StorageTier(
            name="warm",
            path="uploads/warm_storage",
            max_size_gb=50,
            retention_days=180,
            is_archive=False
        )
        
        # Cold storage (slow access, longest retention, archive)
        cold_storage = StorageTier(
            name="cold",
            path="uploads/cold_storage",
            max_size_gb=None,  # No limit
            retention_days=None,  # No automatic pruning
            is_archive=True
        )
        
        self.tiers = [hot_storage, warm_storage, cold_storage]
    
    def configure(self, config):
        """
        Configure storage tiers from a configuration dictionary
        
        Args:
            config (dict): Configuration for storage tiers
        """
        self.tiers = []
        
        for tier_config in config.get('tiers', []):
            tier = StorageTier(
                name=tier_config.get('name'),
                path=tier_config.get('path'),
                max_size_gb=tier_config.get('max_size_gb'),
                retention_days=tier_config.get('retention_days'),
                is_archive=tier_config.get('is_archive', False)
            )
            self.tiers.append(tier)
    
    def get_tier_by_name(self, name):
        """Get a tier by name"""
        for tier in self.tiers:
            if tier.name == name:
                return tier
        return None
    
    def get_appropriate_tier(self, file_size_bytes, access_frequency=None, importance=None):
        """
        Determine the appropriate tier for a file
        
        Args:
            file_size_bytes (int): Size of the file in bytes
            access_frequency (str, optional): 'high', 'medium', or 'low'
            importance (str, optional): 'critical', 'important', or 'standard'
            
        Returns:
            StorageTier: The appropriate storage tier
        """
        # Default to hot storage for small files or high access frequency
        file_size_gb = file_size_bytes / (1024 * 1024 * 1024)
        
        if access_frequency == 'high' or importance == 'critical' or file_size_gb < 0.1:
            # Small files or high importance/access go to hot storage
            tier = self.get_tier_by_name('hot')
        elif access_frequency == 'medium' or importance == 'important' or file_size_gb < 1:
            # Medium size files go to warm storage
            tier = self.get_tier_by_name('warm')
        else:
            # Large files, low access frequency, or standard importance go to cold storage
            tier = self.get_tier_by_name('cold')
            
        # If tier is full, try the next one
        if tier and tier.is_full():
            if tier.name == 'hot':
                tier = self.get_tier_by_name('warm')
            elif tier.name == 'warm':
                tier = self.get_tier_by_name('cold')
        
        # Default to the first non-full tier if no appropriate tier found
        if not tier:
            for t in self.tiers:
                if not t.is_full():
                    tier = t
                    break
        
        # If all tiers are full, use the last one (should be cold storage with no limit)
        if not tier and self.tiers:
            tier = self.tiers[-1]
            
        return tier
    
    def store_file(self, source_path, metadata=None, access_frequency=None, importance=None):
        """
        Store a file in the appropriate tier
        
        Args:
            source_path (str): Path to the source file
            metadata (dict, optional): Metadata for the file
            access_frequency (str, optional): 'high', 'medium', or 'low'
            importance (str, optional): 'critical', 'important', or 'standard'
            
        Returns:
            dict: Storage information including tier and path
        """
        try:
            if not os.path.exists(source_path):
                raise FileNotFoundError(f"Source file not found: {source_path}")
                
            # Get file info
            file_size = os.path.getsize(source_path)
            file_name = os.path.basename(source_path)
            
            # Calculate file hash
            file_hash = self._calculate_file_hash(source_path)
            
            # Get appropriate tier
            tier = self.get_appropriate_tier(file_size, access_frequency, importance)
            
            # Generate storage path
            # Use a directory structure based on date and hash for better distribution
            # e.g., tier_path/2025/04/22/abcdef12345...
            today = datetime.now()
            date_path = f"{today.year}/{today.month:02d}/{today.day:02d}"
            hash_subdir = file_hash[:2]  # First 2 characters of hash
            
            storage_dir = tier.path / date_path / hash_subdir
            storage_dir.mkdir(parents=True, exist_ok=True)
            
            # Final storage path
            storage_path = storage_dir / file_name
            
            # Copy the file
            shutil.copy2(source_path, storage_path)
            
            # Prepare metadata
            if metadata is None:
                metadata = {}
                
            storage_metadata = {
                'filename': file_name,
                'original_path': source_path,
                'storage_path': str(storage_path),
                'tier_name': tier.name,
                'size_bytes': file_size,
                'hash': file_hash,
                'stored_at': datetime.now().isoformat(),
                'access_frequency': access_frequency,
                'importance': importance,
                'custom_metadata': metadata
            }
            
            # Save metadata
            metadata_path = storage_path.with_suffix('.meta.json')
            with open(metadata_path, 'w') as f:
                json.dump(storage_metadata, f, indent=2)
                
            return storage_metadata
            
        except Exception as e:
            logger.error(f"Error storing file: {str(e)}")
            raise
    
    def retrieve_file(self, storage_path, destination_path=None):
        """
        Retrieve a file from storage
        
        Args:
            storage_path (str): Path to the file in storage
            destination_path (str, optional): Destination path to copy the file to
            
        Returns:
            str: Path to the retrieved file
        """
        try:
            storage_path = Path(storage_path)
            
            if not storage_path.exists():
                raise FileNotFoundError(f"File not found in storage: {storage_path}")
                
            # If no destination path, return the original file path
            if not destination_path:
                return str(storage_path)
                
            # Copy the file to the destination
            shutil.copy2(storage_path, destination_path)
            
            return destination_path
            
        except Exception as e:
            logger.error(f"Error retrieving file: {str(e)}")
            raise
    
    def get_file_metadata(self, storage_path):
        """
        Get metadata for a file
        
        Args:
            storage_path (str): Path to the file in storage
            
        Returns:
            dict: File metadata
        """
        try:
            storage_path = Path(storage_path)
            metadata_path = storage_path.with_suffix('.meta.json')
            
            if not metadata_path.exists():
                raise FileNotFoundError(f"Metadata not found: {metadata_path}")
                
            with open(metadata_path, 'r') as f:
                return json.load(f)
                
        except Exception as e:
            logger.error(f"Error getting file metadata: {str(e)}")
            raise
    
    def migrate_file(self, storage_path, dest_tier_name):
        """
        Migrate a file between tiers
        
        Args:
            storage_path (str): Path to the file in storage
            dest_tier_name (str): Name of the destination tier
            
        Returns:
            dict: Updated storage information
        """
        try:
            storage_path = Path(storage_path)
            
            if not storage_path.exists():
                raise FileNotFoundError(f"File not found in storage: {storage_path}")
                
            # Get metadata to preserve it
            metadata = self.get_file_metadata(storage_path)
            
            # Get destination tier
            dest_tier = self.get_tier_by_name(dest_tier_name)
            if not dest_tier:
                raise ValueError(f"Destination tier not found: {dest_tier_name}")
                
            # Generate new storage path in destination tier
            file_name = storage_path.name
            file_hash = metadata.get('hash')
            
            if not file_hash:
                # Recalculate hash if not in metadata
                file_hash = self._calculate_file_hash(storage_path)
                
            # Generate storage path
            stored_at = datetime.fromisoformat(metadata.get('stored_at', datetime.now().isoformat()))
            date_path = f"{stored_at.year}/{stored_at.month:02d}/{stored_at.day:02d}"
            hash_subdir = file_hash[:2]  # First 2 characters of hash
            
            dest_dir = dest_tier.path / date_path / hash_subdir
            dest_dir.mkdir(parents=True, exist_ok=True)
            
            dest_path = dest_dir / file_name
            
            # Copy file to new location
            shutil.copy2(storage_path, dest_path)
            
            # Update metadata
            metadata['storage_path'] = str(dest_path)
            metadata['tier_name'] = dest_tier.name
            metadata['migrated_at'] = datetime.now().isoformat()
            metadata['previous_storage_path'] = str(storage_path)
            
            # Save updated metadata
            metadata_path = dest_path.with_suffix('.meta.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
                
            # Delete old file and metadata
            old_metadata_path = storage_path.with_suffix('.meta.json')
            os.remove(storage_path)
            
            if old_metadata_path.exists():
                os.remove(old_metadata_path)
                
            return metadata
            
        except Exception as e:
            logger.error(f"Error migrating file: {str(e)}")
            raise
    
    def delete_file(self, storage_path):
        """
        Delete a file from storage
        
        Args:
            storage_path (str): Path to the file in storage
            
        Returns:
            bool: True if successful
        """
        try:
            storage_path = Path(storage_path)
            
            if not storage_path.exists():
                raise FileNotFoundError(f"File not found in storage: {storage_path}")
                
            # Delete metadata file
            metadata_path = storage_path.with_suffix('.meta.json')
            
            # Delete files
            os.remove(storage_path)
            
            if metadata_path.exists():
                os.remove(metadata_path)
                
            return True
            
        except Exception as e:
            logger.error(f"Error deleting file: {str(e)}")
            raise
    
    def _calculate_file_hash(self, file_path):
        """
        Calculate MD5 hash of a file
        
        Args:
            file_path (str): Path to the file
            
        Returns:
            str: MD5 hash of the file
        """
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def prune_expired_files(self):
        """
        Prune expired files based on tier retention policies
        
        Returns:
            dict: Summary of pruning operation
        """
        summary = {
            'pruned_files': 0,
            'errors': 0,
            'details': {}
        }
        
        for tier in self.tiers:
            if tier.retention_days is None:
                continue
                
            files_to_prune = tier.get_files_to_prune()
            tier_summary = {
                'tier_name': tier.name,
                'pruned_files': 0,
                'errors': 0
            }
            
            for file_path in files_to_prune:
                try:
                    # Skip metadata files
                    if file_path.name.endswith('.meta.json'):
                        continue
                    
                    # Delete file and metadata
                    self.delete_file(file_path)
                    tier_summary['pruned_files'] += 1
                    summary['pruned_files'] += 1
                except Exception as e:
                    logger.error(f"Error pruning file {file_path}: {str(e)}")
                    tier_summary['errors'] += 1
                    summary['errors'] += 1
            
            summary['details'][tier.name] = tier_summary
            
        return summary
    
    def optimize_storage(self):
        """
        Optimize storage by migrating files between tiers based on access patterns
        
        Returns:
            dict: Summary of optimization operation
        """
        summary = {
            'migrated_files': 0,
            'errors': 0,
            'details': {}
        }
        
        # Check if hot tier is nearly full
        hot_tier = self.get_tier_by_name('hot')
        if hot_tier and hot_tier.max_size_gb:
            hot_usage = hot_tier.get_usage_gb()
            hot_threshold = hot_tier.max_size_gb * 0.9  # 90% full
            
            if hot_usage > hot_threshold:
                # Migrate least accessed files to warm tier
                migrations = self._find_migration_candidates(hot_tier, 'warm', 5)
                
                for file_path in migrations:
                    try:
                        self.migrate_file(file_path, 'warm')
                        summary['migrated_files'] += 1
                    except Exception as e:
                        logger.error(f"Error migrating file {file_path}: {str(e)}")
                        summary['errors'] += 1
                
                summary['details']['hot_to_warm'] = len(migrations)
        
        # Check if warm tier is nearly full
        warm_tier = self.get_tier_by_name('warm')
        if warm_tier and warm_tier.max_size_gb:
            warm_usage = warm_tier.get_usage_gb()
            warm_threshold = warm_tier.max_size_gb * 0.9  # 90% full
            
            if warm_usage > warm_threshold:
                # Migrate least accessed files to cold tier
                migrations = self._find_migration_candidates(warm_tier, 'cold', 10)
                
                for file_path in migrations:
                    try:
                        self.migrate_file(file_path, 'cold')
                        summary['migrated_files'] += 1
                    except Exception as e:
                        logger.error(f"Error migrating file {file_path}: {str(e)}")
                        summary['errors'] += 1
                
                summary['details']['warm_to_cold'] = len(migrations)
                
        return summary
    
    def _find_migration_candidates(self, source_tier, dest_tier_name, num_files=5):
        """Find files that are candidates for migration"""
        candidates = []
        
        # Find all metadata files in the tier
        meta_files = list(source_tier.path.glob('**/*.meta.json'))
        
        # Sort by access time (oldest first)
        meta_files.sort(key=lambda p: os.path.getatime(p))
        
        # Take the oldest files
        for meta_path in meta_files[:num_files]:
            try:
                # Get the corresponding data file
                data_path = meta_path.with_suffix('').with_suffix('')
                if data_path.exists():
                    candidates.append(data_path)
            except Exception as e:
                logger.error(f"Error processing metadata file {meta_path}: {str(e)}")
        
        return candidates
    
    def get_storage_stats(self):
        """
        Get statistics about storage usage
        
        Returns:
            dict: Storage statistics
        """
        stats = {
            'overall': {
                'total_size_gb': 0,
                'total_files': 0
            },
            'tiers': {}
        }
        
        for tier in self.tiers:
            tier_stats = {
                'name': tier.name,
                'path': str(tier.path),
                'max_size_gb': tier.max_size_gb,
                'retention_days': tier.retention_days,
                'is_archive': tier.is_archive,
                'usage_gb': tier.get_usage_gb(),
                'file_count': 0
            }
            
            # Count files
            for dirpath, dirnames, filenames in os.walk(tier.path):
                for f in filenames:
                    # Skip metadata files
                    if f.endswith('.meta.json'):
                        continue
                    tier_stats['file_count'] += 1
            
            # Update overall stats
            stats['overall']['total_size_gb'] += tier_stats['usage_gb']
            stats['overall']['total_files'] += tier_stats['file_count']
            
            # Add tier stats
            stats['tiers'][tier.name] = tier_stats
        
        return stats


# Create a multi-threaded version for performance
class ThreadedStorageManager(DistributedStorageManager):
    """
    Threaded version of the distributed storage manager for improved performance
    """
    
    def __init__(self, config=None, max_workers=4):
        """
        Initialize the threaded storage manager
        
        Args:
            config (dict, optional): Configuration for storage tiers
            max_workers (int): Maximum number of worker threads
        """
        super().__init__(config)
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
    
    def store_file_async(self, source_path, metadata=None, access_frequency=None, importance=None):
        """
        Store a file asynchronously
        
        Args:
            source_path (str): Path to the source file
            metadata (dict, optional): Metadata for the file
            access_frequency (str, optional): 'high', 'medium', or 'low'
            importance (str, optional): 'critical', 'important', or 'standard'
            
        Returns:
            concurrent.futures.Future: Future object for the operation
        """
        return self.executor.submit(
            self.store_file,
            source_path,
            metadata,
            access_frequency,
            importance
        )
    
    def migrate_file_async(self, storage_path, dest_tier_name):
        """
        Migrate a file asynchronously
        
        Args:
            storage_path (str): Path to the file in storage
            dest_tier_name (str): Name of the destination tier
            
        Returns:
            concurrent.futures.Future: Future object for the operation
        """
        return self.executor.submit(
            self.migrate_file,
            storage_path,
            dest_tier_name
        )
    
    def delete_file_async(self, storage_path):
        """
        Delete a file asynchronously
        
        Args:
            storage_path (str): Path to the file in storage
            
        Returns:
            concurrent.futures.Future: Future object for the operation
        """
        return self.executor.submit(
            self.delete_file,
            storage_path
        )
    
    def prune_expired_files_async(self):
        """
        Prune expired files asynchronously
        
        Returns:
            concurrent.futures.Future: Future object for the operation
        """
        return self.executor.submit(
            self.prune_expired_files
        )
    
    def optimize_storage_async(self):
        """
        Optimize storage asynchronously
        
        Returns:
            concurrent.futures.Future: Future object for the operation
        """
        return self.executor.submit(
            self.optimize_storage
        )
    
    def shutdown(self, wait=True):
        """
        Shutdown the executor
        
        Args:
            wait (bool): Whether to wait for pending operations to complete
        """
        self.executor.shutdown(wait=wait)


# Singleton storage manager instance
_storage_manager = None

def get_storage_manager(config=None):
    """
    Get the global storage manager instance
    
    Args:
        config (dict, optional): Configuration for storage tiers
        
    Returns:
        DistributedStorageManager: Storage manager instance
    """
    global _storage_manager
    
    if _storage_manager is None:
        _storage_manager = ThreadedStorageManager(config)
        
    return _storage_manager