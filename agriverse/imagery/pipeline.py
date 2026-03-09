"""
Agriverse Platform - Satellite Image Processing Pipeline
"""
import os
import json
import logging
import time
import uuid
import datetime
from pathlib import Path
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
from PIL import Image

from agriverse.imagery.analysis import SatelliteImageAnalyzer
from agriverse.imagery.visualization import SatelliteImageVisualizer
from agriverse.imagery.storage import get_storage_manager

# Set up logging
logger = logging.getLogger(__name__)

class ProcessingStatus(Enum):
    """Processing status enum"""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class ProcessingStep(Enum):
    """Processing step enum"""
    VALIDATION = "VALIDATION"
    METADATA_EXTRACTION = "METADATA_EXTRACTION"
    GEOREFERENCING = "GEOREFERENCING"
    RADIOMETRIC_CORRECTION = "RADIOMETRIC_CORRECTION"
    ATMOSPHERIC_CORRECTION = "ATMOSPHERIC_CORRECTION"
    CLOUD_MASKING = "CLOUD_MASKING"
    NDVI_CALCULATION = "NDVI_CALCULATION"
    ANALYSIS = "ANALYSIS"
    VISUALIZATION = "VISUALIZATION"
    STORAGE = "STORAGE"
    CLEANUP = "CLEANUP"

class ProcessingTask:
    """
    Represents a processing task in the pipeline
    """
    def __init__(self, image_path, output_dir=None, options=None, task_id=None):
        """
        Initialize a processing task
        
        Args:
            image_path (str): Path to the image file
            output_dir (str, optional): Directory to store results
            options (dict, optional): Processing options
            task_id (str, optional): Task ID
        """
        self.image_path = image_path
        self.output_dir = output_dir or os.path.join('uploads', 'processed', str(uuid.uuid4()))
        self.options = options or {}
        self.task_id = task_id or str(uuid.uuid4())
        self.status = ProcessingStatus.PENDING
        self.start_time = None
        self.end_time = None
        self.current_step = None
        self.completed_steps = []
        self.results = {}
        self.error = None
        
        # Metrics
        self.step_times = {}
        self.step_statuses = {}
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
    
    def to_dict(self):
        """Convert task to dictionary"""
        return {
            'task_id': self.task_id,
            'image_path': self.image_path,
            'output_dir': self.output_dir,
            'options': self.options,
            'status': self.status.value,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'current_step': self.current_step.value if self.current_step else None,
            'completed_steps': [step.value for step in self.completed_steps],
            'step_times': {step.value: time_ms for step, time_ms in self.step_times.items()},
            'step_statuses': {step.value: status.value for step, status in self.step_statuses.items()},
            'error': self.error
        }
    
    def save_state(self):
        """Save task state to file"""
        state_file = os.path.join(self.output_dir, 'task_state.json')
        with open(state_file, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load_state(cls, state_file):
        """Load task state from file"""
        with open(state_file, 'r') as f:
            state = json.load(f)
            
        task = cls(
            image_path=state['image_path'],
            output_dir=state['output_dir'],
            options=state['options'],
            task_id=state['task_id']
        )
        
        task.status = ProcessingStatus(state['status'])
        
        if state['start_time']:
            task.start_time = datetime.datetime.fromisoformat(state['start_time'])
            
        if state['end_time']:
            task.end_time = datetime.datetime.fromisoformat(state['end_time'])
            
        if state['current_step']:
            task.current_step = ProcessingStep(state['current_step'])
            
        task.completed_steps = [ProcessingStep(step) for step in state['completed_steps']]
        task.step_times = {ProcessingStep(step): time_ms for step, time_ms in state['step_times'].items()}
        task.step_statuses = {ProcessingStep(step): ProcessingStatus(status) for step, status in state['step_statuses'].items()}
        task.error = state['error']
        
        return task


class ProcessingPipeline:
    """
    Image processing pipeline for satellite imagery
    """
    
    def __init__(self, max_workers=4):
        """
        Initialize the pipeline
        
        Args:
            max_workers (int): Maximum number of worker threads
        """
        self.max_workers = max_workers
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.tasks = {}
        self.processing_steps = self._define_pipeline_steps()
    
    def _define_pipeline_steps(self):
        """Define the steps in the processing pipeline"""
        return {
            ProcessingStep.VALIDATION: self._validate_image,
            ProcessingStep.METADATA_EXTRACTION: self._extract_metadata,
            ProcessingStep.GEOREFERENCING: self._perform_georeferencing,
            ProcessingStep.RADIOMETRIC_CORRECTION: self._apply_radiometric_correction,
            ProcessingStep.ATMOSPHERIC_CORRECTION: self._apply_atmospheric_correction,
            ProcessingStep.CLOUD_MASKING: self._apply_cloud_masking,
            ProcessingStep.NDVI_CALCULATION: self._calculate_ndvi,
            ProcessingStep.ANALYSIS: self._perform_analysis,
            ProcessingStep.VISUALIZATION: self._create_visualizations,
            ProcessingStep.STORAGE: self._store_results,
            ProcessingStep.CLEANUP: self._perform_cleanup
        }
    
    def _get_enabled_steps(self, task):
        """Get enabled processing steps for a task"""
        # Get steps configuration from options
        steps_config = task.options.get('steps', {})
        
        # Default pipeline includes all steps
        default_pipeline = [
            ProcessingStep.VALIDATION,
            ProcessingStep.METADATA_EXTRACTION,
            ProcessingStep.NDVI_CALCULATION,
            ProcessingStep.ANALYSIS,
            ProcessingStep.VISUALIZATION,
            ProcessingStep.STORAGE,
            ProcessingStep.CLEANUP
        ]
        
        # Add optional steps if enabled in options
        if steps_config.get('georeferencing', False):
            default_pipeline.insert(2, ProcessingStep.GEOREFERENCING)
            
        if steps_config.get('radiometric_correction', False):
            default_pipeline.insert(3, ProcessingStep.RADIOMETRIC_CORRECTION)
            
        if steps_config.get('atmospheric_correction', False):
            default_pipeline.insert(4, ProcessingStep.ATMOSPHERIC_CORRECTION)
            
        if steps_config.get('cloud_masking', False):
            default_pipeline.insert(5, ProcessingStep.CLOUD_MASKING)
            
        return default_pipeline
    
    def process(self, task):
        """
        Process a satellite image
        
        Args:
            task (ProcessingTask): Processing task
            
        Returns:
            dict: Processing results
        """
        try:
            # Initialize task
            task.start_time = datetime.datetime.now()
            task.status = ProcessingStatus.PROCESSING
            task.save_state()
            
            # Get enabled steps
            enabled_steps = self._get_enabled_steps(task)
            
            # Process each step
            for step in enabled_steps:
                # Update task state
                task.current_step = step
                task.save_state()
                
                # Process step
                step_start_time = time.time()
                
                try:
                    # Execute the step
                    step_func = self.processing_steps[step]
                    step_result = step_func(task)
                    
                    # Update task with results
                    task.results[step] = step_result
                    task.completed_steps.append(step)
                    task.step_statuses[step] = ProcessingStatus.COMPLETED
                    
                except Exception as e:
                    # Handle step failure
                    logger.error(f"Error in processing step {step.value}: {str(e)}")
                    task.error = f"Error in step {step.value}: {str(e)}"
                    task.step_statuses[step] = ProcessingStatus.FAILED
                    task.status = ProcessingStatus.FAILED
                    task.save_state()
                    return task.to_dict()
                    
                finally:
                    # Record step time
                    step_end_time = time.time()
                    step_time_ms = int((step_end_time - step_start_time) * 1000)
                    task.step_times[step] = step_time_ms
                    task.save_state()
            
            # Update task state
            task.status = ProcessingStatus.COMPLETED
            task.end_time = datetime.datetime.now()
            task.save_state()
            
            return task.to_dict()
            
        except Exception as e:
            # Handle overall failure
            logger.error(f"Error processing task {task.task_id}: {str(e)}")
            task.error = str(e)
            task.status = ProcessingStatus.FAILED
            task.end_time = datetime.datetime.now()
            task.save_state()
            return task.to_dict()
    
    def process_async(self, task):
        """
        Process a satellite image asynchronously
        
        Args:
            task (ProcessingTask): Processing task
            
        Returns:
            concurrent.futures.Future: Future object for the operation
        """
        # Store task
        self.tasks[task.task_id] = task
        
        # Submit task to executor
        return self.executor.submit(self.process, task)
    
    def get_task(self, task_id):
        """
        Get a task by ID
        
        Args:
            task_id (str): Task ID
            
        Returns:
            ProcessingTask: Processing task
        """
        return self.tasks.get(task_id)
    
    def cancel_task(self, task_id):
        """
        Cancel a task
        
        Args:
            task_id (str): Task ID
            
        Returns:
            bool: True if task was cancelled
        """
        task = self.tasks.get(task_id)
        if not task:
            return False
            
        if task.status == ProcessingStatus.PENDING or task.status == ProcessingStatus.PROCESSING:
            task.status = ProcessingStatus.CANCELLED
            task.end_time = datetime.datetime.now()
            task.error = "Task cancelled by user"
            task.save_state()
            return True
            
        return False
    
    def shutdown(self, wait=True):
        """
        Shutdown the executor
        
        Args:
            wait (bool): Whether to wait for pending operations to complete
        """
        self.executor.shutdown(wait=wait)
    
    # Pipeline step implementations
    def _validate_image(self, task):
        """Validate the image"""
        # Check if file exists
        if not os.path.exists(task.image_path):
            raise FileNotFoundError(f"Image file not found: {task.image_path}")
            
        # Try to open the image
        try:
            with Image.open(task.image_path) as img:
                # Get basic properties
                width, height = img.size
                format_name = img.format
                mode = img.mode
                
                return {
                    'valid': True,
                    'width': width,
                    'height': height,
                    'format': format_name,
                    'mode': mode
                }
        except Exception as e:
            raise ValueError(f"Invalid image file: {str(e)}")
    
    def _extract_metadata(self, task):
        """Extract metadata from the image"""
        try:
            analyzer = SatelliteImageAnalyzer(image_path=task.image_path)
            basic_info = analyzer.get_basic_info()
            statistics = analyzer.calculate_statistics()
            
            # Save results
            metadata_path = os.path.join(task.output_dir, 'metadata.json')
            
            metadata = {
                'basic_info': basic_info,
                'statistics': {k: v for k, v in statistics.items()},  # Convert statistics to serializable dict
                'extraction_time': datetime.datetime.now().isoformat()
            }
            
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
                
            return {
                'path': metadata_path,
                'basic_info': basic_info
            }
            
        except Exception as e:
            raise ValueError(f"Error extracting metadata: {str(e)}")
    
    def _perform_georeferencing(self, task):
        """Perform georeferencing on the image"""
        # This would be a complex operation in a real system
        # For now, let's assume the image is already georeferenced
        logger.info(f"Skipping georeferencing for task {task.task_id}: Not implemented")
        
        return {
            'status': 'skipped',
            'message': 'Georeferencing not implemented'
        }
    
    def _apply_radiometric_correction(self, task):
        """Apply radiometric correction to the image"""
        # This would be a complex operation in a real system
        logger.info(f"Skipping radiometric correction for task {task.task_id}: Not implemented")
        
        return {
            'status': 'skipped',
            'message': 'Radiometric correction not implemented'
        }
    
    def _apply_atmospheric_correction(self, task):
        """Apply atmospheric correction to the image"""
        # This would be a complex operation in a real system
        logger.info(f"Skipping atmospheric correction for task {task.task_id}: Not implemented")
        
        return {
            'status': 'skipped',
            'message': 'Atmospheric correction not implemented'
        }
    
    def _apply_cloud_masking(self, task):
        """Apply cloud masking to the image"""
        # This would be a complex operation in a real system
        logger.info(f"Skipping cloud masking for task {task.task_id}: Not implemented")
        
        return {
            'status': 'skipped',
            'message': 'Cloud masking not implemented'
        }
    
    def _calculate_ndvi(self, task):
        """Calculate NDVI for the image"""
        try:
            # Get band indices from options
            options = task.options.get('ndvi', {})
            red_band = options.get('red_band', 0)
            nir_band = options.get('nir_band', 3)
            
            # Check if we have enough bands
            metadata = task.results.get(ProcessingStep.METADATA_EXTRACTION, {}).get('basic_info', {})
            bands = metadata.get('bands', [])
            
            if len(bands) <= max(red_band, nir_band):
                logger.warning(f"Not enough bands for NDVI calculation in task {task.task_id}")
                return {
                    'status': 'skipped',
                    'message': 'Not enough bands for NDVI calculation'
                }
            
            # Calculate NDVI
            analyzer = SatelliteImageAnalyzer(image_path=task.image_path)
            ndvi_array, _ = analyzer.calculate_ndvi(red_band=red_band, nir_band=nir_band)
            
            # Save NDVI array
            ndvi_path = os.path.join(task.output_dir, 'ndvi.npy')
            np.save(ndvi_path, ndvi_array)
            
            # Create visualization
            visualizer = SatelliteImageVisualizer(image_path=task.image_path)
            viz_path = os.path.join(task.output_dir, 'ndvi.png')
            visualizer.create_ndvi_visualization(red_band=red_band, nir_band=nir_band, output_path=viz_path)
            
            # Calculate NDVI statistics
            ndvi_stats = {
                'min': float(ndvi_array.min()),
                'max': float(ndvi_array.max()),
                'mean': float(ndvi_array.mean()),
                'median': float(np.median(ndvi_array)),
                'std': float(ndvi_array.std())
            }
            
            # Save statistics
            stats_path = os.path.join(task.output_dir, 'ndvi_stats.json')
            with open(stats_path, 'w') as f:
                json.dump(ndvi_stats, f, indent=2)
                
            return {
                'ndvi_path': ndvi_path,
                'visualization_path': viz_path,
                'statistics_path': stats_path,
                'statistics': ndvi_stats
            }
            
        except Exception as e:
            logger.error(f"Error calculating NDVI for task {task.task_id}: {str(e)}")
            return {
                'status': 'error',
                'message': f'Error calculating NDVI: {str(e)}'
            }
    
    def _perform_analysis(self, task):
        """Perform comprehensive analysis on the image"""
        try:
            # Create analyzer
            analyzer = SatelliteImageAnalyzer(image_path=task.image_path)
            
            # Generate histogram
            histogram_path = os.path.join(task.output_dir, 'histogram.png')
            analyzer.generate_histogram(output_path=histogram_path)
            
            # Generate thumbnail
            thumbnail_path = os.path.join(task.output_dir, 'thumbnail.png')
            analyzer.generate_thumbnail(output_path=thumbnail_path)
            
            return {
                'histogram_path': histogram_path,
                'thumbnail_path': thumbnail_path
            }
            
        except Exception as e:
            logger.error(f"Error performing analysis for task {task.task_id}: {str(e)}")
            return {
                'status': 'error',
                'message': f'Error performing analysis: {str(e)}'
            }
    
    def _create_visualizations(self, task):
        """Create visualizations for the image"""
        try:
            # Create visualizer
            visualizer = SatelliteImageVisualizer(image_path=task.image_path)
            
            # Create enhanced visualization
            enhanced_path = os.path.join(task.output_dir, 'enhanced.png')
            visualizer.create_enhanced_visualization(output_path=enhanced_path)
            
            # Create false color composite
            composite_path = os.path.join(task.output_dir, 'false_color.png')
            
            # Use NIR, R, G bands if available
            metadata = task.results.get(ProcessingStep.METADATA_EXTRACTION, {}).get('basic_info', {})
            bands = metadata.get('bands', [])
            
            if len(bands) >= 4:
                band_indices = (3, 0, 1)  # NIR, R, G
            else:
                band_indices = (0, 1, 2)  # R, G, B
                
            visualizer.create_band_composite(band_indices=band_indices, output_path=composite_path)
            
            # Create dashboard
            dashboard_path = os.path.join(task.output_dir, 'dashboard.png')
            visualizer.create_visualization_dashboard(output_path=dashboard_path)
            
            return {
                'enhanced_path': enhanced_path,
                'composite_path': composite_path,
                'dashboard_path': dashboard_path
            }
            
        except Exception as e:
            logger.error(f"Error creating visualizations for task {task.task_id}: {str(e)}")
            return {
                'status': 'error',
                'message': f'Error creating visualizations: {str(e)}'
            }
    
    def _store_results(self, task):
        """Store results in the storage system"""
        try:
            # Get options
            storage_options = task.options.get('storage', {})
            importance = storage_options.get('importance', 'standard')
            access_frequency = storage_options.get('access_frequency', 'medium')
            tier = storage_options.get('tier')
            
            # Create results archive
            import tarfile
            
            archive_path = os.path.join(task.output_dir, 'results.tar.gz')
            
            with tarfile.open(archive_path, 'w:gz') as tar:
                # Add all files in output directory except the archive itself
                for file_path in Path(task.output_dir).glob('*'):
                    if file_path.name != 'results.tar.gz':
                        tar.add(file_path, arcname=file_path.name)
            
            # Store archive in distributed storage
            storage_manager = get_storage_manager()
            
            # Prepare metadata
            metadata = {
                'task_id': task.task_id,
                'image_path': task.image_path,
                'processing_time': (task.end_time - task.start_time).total_seconds() if task.end_time and task.start_time else None,
                'processing_steps': [step.value for step in task.completed_steps],
                'processing_options': task.options
            }
            
            # Store in specific tier if specified
            if tier:
                # First store in any tier
                result = storage_manager.store_file(
                    archive_path,
                    metadata=metadata,
                    access_frequency=access_frequency,
                    importance=importance
                )
                
                # Then migrate to the specified tier
                result = storage_manager.migrate_file(result['storage_path'], tier)
            else:
                # Let the storage manager choose the appropriate tier
                result = storage_manager.store_file(
                    archive_path,
                    metadata=metadata,
                    access_frequency=access_frequency,
                    importance=importance
                )
                
            return {
                'archive_path': archive_path,
                'storage_path': result['storage_path'],
                'storage_tier': result['tier_name'],
                'stored_at': result['stored_at']
            }
            
        except Exception as e:
            logger.error(f"Error storing results for task {task.task_id}: {str(e)}")
            return {
                'status': 'error',
                'message': f'Error storing results: {str(e)}'
            }
    
    def _perform_cleanup(self, task):
        """Clean up temporary files"""
        # Get cleanup options
        cleanup_options = task.options.get('cleanup', {})
        keep_output_dir = cleanup_options.get('keep_output_dir', True)
        keep_intermediate_files = cleanup_options.get('keep_intermediate_files', True)
        
        if not keep_intermediate_files:
            # Delete intermediate files
            for file_path in Path(task.output_dir).glob('*'):
                # Keep only the final results
                if file_path.name not in ['results.tar.gz', 'task_state.json']:
                    try:
                        os.remove(file_path)
                    except Exception as e:
                        logger.warning(f"Error deleting file {file_path}: {str(e)}")
        
        if not keep_output_dir:
            # Delete output directory in a separate function that will run after task completion
            def delayed_cleanup():
                try:
                    import shutil
                    shutil.rmtree(task.output_dir)
                except Exception as e:
                    logger.warning(f"Error deleting output directory {task.output_dir}: {str(e)}")
            
            # Schedule cleanup for later
            self.executor.submit(delayed_cleanup)
            
        return {
            'cleaned_intermediate_files': not keep_intermediate_files,
            'scheduled_directory_cleanup': not keep_output_dir
        }


# Singleton pipeline instance
_pipeline = None

def get_pipeline(max_workers=4):
    """
    Get the global pipeline instance
    
    Args:
        max_workers (int): Maximum number of worker threads
        
    Returns:
        ProcessingPipeline: Pipeline instance
    """
    global _pipeline
    
    if _pipeline is None:
        _pipeline = ProcessingPipeline(max_workers=max_workers)
        
    return _pipeline


# Batch processing functions
def process_batch(image_paths, output_dir=None, options=None):
    """
    Process a batch of satellite images
    
    Args:
        image_paths (list): List of image paths
        output_dir (str, optional): Directory to store results
        options (dict, optional): Processing options
        
    Returns:
        dict: Processing results
    """
    pipeline = get_pipeline()
    
    # Create tasks
    tasks = []
    for image_path in image_paths:
        task_output_dir = os.path.join(output_dir, os.path.basename(image_path)) if output_dir else None
        task = ProcessingTask(image_path, output_dir=task_output_dir, options=options)
        tasks.append(task)
    
    # Process tasks
    futures = []
    for task in tasks:
        future = pipeline.process_async(task)
        futures.append((task, future))
    
    # Wait for all tasks to complete
    results = []
    for task, future in futures:
        try:
            result = future.result()
            results.append(result)
        except Exception as e:
            logger.error(f"Error processing task {task.task_id}: {str(e)}")
            results.append({
                'task_id': task.task_id,
                'status': 'error',
                'error': str(e)
            })
    
    return {
        'batch_size': len(image_paths),
        'completed': len([r for r in results if r.get('status') == ProcessingStatus.COMPLETED.value]),
        'failed': len([r for r in results if r.get('status') == ProcessingStatus.FAILED.value]),
        'results': results
    }