"""
Agriverse Platform - Satellite Image Processing Metrics and Monitoring
"""
import os
import json
import time
import uuid
import logging
import datetime
import threading
from enum import Enum
from collections import defaultdict, deque

from agriverse.imagery.pipeline import get_pipeline, ProcessingStatus

# Set up logging
logger = logging.getLogger(__name__)

class MetricsCollector:
    """
    Collects and manages metrics for satellite image processing
    """
    
    def __init__(self, metrics_dir='uploads/metrics', history_size=1000):
        """
        Initialize the metrics collector
        
        Args:
            metrics_dir (str): Directory to store metrics
            history_size (int): Maximum number of entries to keep in history
        """
        self.metrics_dir = metrics_dir
        self.history_size = history_size
        
        # Ensure metrics directory exists
        os.makedirs(metrics_dir, exist_ok=True)
        
        # Metrics storage
        self.task_metrics = {}
        self.system_metrics = deque(maxlen=history_size)
        
        # Metrics aggregates
        self.aggregates = {
            'total_tasks': 0,
            'completed_tasks': 0,
            'failed_tasks': 0,
            'cancelled_tasks': 0,
            'active_tasks': 0,
            'avg_processing_time': 0,
            'avg_task_size': 0,
            'step_times': defaultdict(float),
            'step_counts': defaultdict(int),
            'step_success_rate': defaultdict(lambda: {'success': 0, 'total': 0})
        }
        
        # Monitoring thread
        self.monitoring_thread = None
        self.monitoring_interval = 60  # seconds
        self.stop_monitoring = threading.Event()
        
        # Load existing metrics
        self._load_metrics()
    
    def start_monitoring(self):
        """Start the monitoring thread"""
        if self.monitoring_thread is None or not self.monitoring_thread.is_alive():
            self.stop_monitoring.clear()
            self.monitoring_thread = threading.Thread(target=self._monitoring_loop)
            self.monitoring_thread.daemon = True
            self.monitoring_thread.start()
    
    def stop_monitoring_thread(self):
        """Stop the monitoring thread"""
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.stop_monitoring.set()
            self.monitoring_thread.join(timeout=5)
    
    def _monitoring_loop(self):
        """Background monitoring loop"""
        while not self.stop_monitoring.is_set():
            try:
                # Collect metrics
                self.collect_metrics()
                
                # Save metrics
                self.save_metrics()
                
                # Wait for next collection
                self.stop_monitoring.wait(self.monitoring_interval)
            except Exception as e:
                logger.error(f"Error in monitoring loop: {str(e)}")
                time.sleep(5)  # Wait a bit before retrying
    
    def collect_metrics(self):
        """Collect metrics from the pipeline"""
        # Get pipeline
        pipeline = get_pipeline()
        
        # System metrics
        system_metrics = self._collect_system_metrics()
        self.system_metrics.append(system_metrics)
        
        # Task metrics
        for task_id, task in pipeline.tasks.items():
            if task_id not in self.task_metrics:
                # New task
                self.task_metrics[task_id] = {
                    'task_id': task_id,
                    'image_path': task.image_path,
                    'status': task.status.value,
                    'start_time': task.start_time.isoformat() if task.start_time else None,
                    'end_time': task.end_time.isoformat() if task.end_time else None,
                    'processing_time': (task.end_time - task.start_time).total_seconds() if task.end_time and task.start_time else None,
                    'step_times': {step.value: time_ms for step, time_ms in task.step_times.items()},
                    'step_statuses': {step.value: status.value for step, status in task.step_statuses.items()},
                    'error': task.error,
                    'image_size': os.path.getsize(task.image_path) if os.path.exists(task.image_path) else None
                }
            else:
                # Update existing task
                self.task_metrics[task_id].update({
                    'status': task.status.value,
                    'end_time': task.end_time.isoformat() if task.end_time else None,
                    'processing_time': (task.end_time - task.start_time).total_seconds() if task.end_time and task.start_time else None,
                    'step_times': {step.value: time_ms for step, time_ms in task.step_times.items()},
                    'step_statuses': {step.value: status.value for step, status in task.step_statuses.items()},
                    'error': task.error
                })
        
        # Update aggregates
        self._update_aggregates()
    
    def _collect_system_metrics(self):
        """Collect system metrics"""
        import psutil
        
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                'timestamp': datetime.datetime.now().isoformat(),
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_used_gb': memory.used / (1024**3),
                'memory_total_gb': memory.total / (1024**3),
                'disk_percent': disk.percent,
                'disk_used_gb': disk.used / (1024**3),
                'disk_total_gb': disk.total / (1024**3)
            }
        except Exception as e:
            logger.error(f"Error collecting system metrics: {str(e)}")
            return {
                'timestamp': datetime.datetime.now().isoformat(),
                'error': str(e)
            }
    
    def _update_aggregates(self):
        """Update aggregated metrics"""
        # Reset counters
        self.aggregates['total_tasks'] = len(self.task_metrics)
        self.aggregates['completed_tasks'] = 0
        self.aggregates['failed_tasks'] = 0
        self.aggregates['cancelled_tasks'] = 0
        self.aggregates['active_tasks'] = 0
        
        # Reset step metrics
        self.aggregates['step_times'] = defaultdict(float)
        self.aggregates['step_counts'] = defaultdict(int)
        self.aggregates['step_success_rate'] = defaultdict(lambda: {'success': 0, 'total': 0})
        
        # Processing times and sizes
        processing_times = []
        task_sizes = []
        
        # Process each task
        for task_id, metrics in self.task_metrics.items():
            # Update status counts
            status = metrics['status']
            if status == ProcessingStatus.COMPLETED.value:
                self.aggregates['completed_tasks'] += 1
            elif status == ProcessingStatus.FAILED.value:
                self.aggregates['failed_tasks'] += 1
            elif status == ProcessingStatus.CANCELLED.value:
                self.aggregates['cancelled_tasks'] += 1
            elif status == ProcessingStatus.PROCESSING.value or status == ProcessingStatus.PENDING.value:
                self.aggregates['active_tasks'] += 1
            
            # Processing time and size
            if metrics['processing_time'] is not None:
                processing_times.append(metrics['processing_time'])
                
            if metrics['image_size'] is not None:
                task_sizes.append(metrics['image_size'])
                
            # Step metrics
            for step, time_ms in metrics.get('step_times', {}).items():
                self.aggregates['step_times'][step] += time_ms
                self.aggregates['step_counts'][step] += 1
                
            for step, status in metrics.get('step_statuses', {}).items():
                if status == ProcessingStatus.COMPLETED.value:
                    self.aggregates['step_success_rate'][step]['success'] += 1
                self.aggregates['step_success_rate'][step]['total'] += 1
        
        # Calculate averages
        if processing_times:
            self.aggregates['avg_processing_time'] = sum(processing_times) / len(processing_times)
        else:
            self.aggregates['avg_processing_time'] = 0
            
        if task_sizes:
            self.aggregates['avg_task_size'] = sum(task_sizes) / len(task_sizes)
        else:
            self.aggregates['avg_task_size'] = 0
            
        # Calculate average step times
        for step, total_time in self.aggregates['step_times'].items():
            count = self.aggregates['step_counts'][step]
            if count > 0:
                self.aggregates['step_times'][step] = total_time / count
    
    def save_metrics(self):
        """Save metrics to disk"""
        try:
            # Save task metrics
            task_metrics_path = os.path.join(self.metrics_dir, 'task_metrics.json')
            with open(task_metrics_path, 'w') as f:
                json.dump(self.task_metrics, f, indent=2)
            
            # Save system metrics
            system_metrics_path = os.path.join(self.metrics_dir, 'system_metrics.json')
            with open(system_metrics_path, 'w') as f:
                json.dump(list(self.system_metrics), f, indent=2)
            
            # Save aggregates
            aggregates_path = os.path.join(self.metrics_dir, 'aggregates.json')
            
            # Convert defaultdicts to regular dicts for serialization
            serializable_aggregates = dict(self.aggregates)
            serializable_aggregates['step_times'] = dict(serializable_aggregates['step_times'])
            serializable_aggregates['step_counts'] = dict(serializable_aggregates['step_counts'])
            serializable_aggregates['step_success_rate'] = {k: dict(v) for k, v in serializable_aggregates['step_success_rate'].items()}
            
            with open(aggregates_path, 'w') as f:
                json.dump(serializable_aggregates, f, indent=2)
                
            logger.debug("Metrics saved successfully")
        except Exception as e:
            logger.error(f"Error saving metrics: {str(e)}")
    
    def _load_metrics(self):
        """Load metrics from disk"""
        try:
            # Load task metrics
            task_metrics_path = os.path.join(self.metrics_dir, 'task_metrics.json')
            if os.path.exists(task_metrics_path):
                with open(task_metrics_path, 'r') as f:
                    self.task_metrics = json.load(f)
            
            # Load system metrics
            system_metrics_path = os.path.join(self.metrics_dir, 'system_metrics.json')
            if os.path.exists(system_metrics_path):
                with open(system_metrics_path, 'r') as f:
                    system_metrics = json.load(f)
                    self.system_metrics = deque(system_metrics, maxlen=self.history_size)
            
            # Load aggregates
            aggregates_path = os.path.join(self.metrics_dir, 'aggregates.json')
            if os.path.exists(aggregates_path):
                with open(aggregates_path, 'r') as f:
                    loaded_aggregates = json.load(f)
                    
                    # Convert regular dicts back to defaultdicts
                    self.aggregates.update(loaded_aggregates)
                    self.aggregates['step_times'] = defaultdict(float, loaded_aggregates.get('step_times', {}))
                    self.aggregates['step_counts'] = defaultdict(int, loaded_aggregates.get('step_counts', {}))
                    
                    # Handle step_success_rate specially
                    step_success_rate = defaultdict(lambda: {'success': 0, 'total': 0})
                    for step, counts in loaded_aggregates.get('step_success_rate', {}).items():
                        step_success_rate[step]['success'] = counts.get('success', 0)
                        step_success_rate[step]['total'] = counts.get('total', 0)
                    self.aggregates['step_success_rate'] = step_success_rate
                    
            logger.debug("Metrics loaded successfully")
        except Exception as e:
            logger.error(f"Error loading metrics: {str(e)}")
    
    def get_task_metrics(self, task_id=None):
        """
        Get task metrics
        
        Args:
            task_id (str, optional): Task ID to get metrics for
            
        Returns:
            dict: Task metrics
        """
        if task_id:
            return self.task_metrics.get(task_id)
        else:
            return self.task_metrics
    
    def get_system_metrics(self, count=None):
        """
        Get system metrics
        
        Args:
            count (int, optional): Number of recent metrics to get
            
        Returns:
            list: System metrics
        """
        if count:
            return list(self.system_metrics)[-count:]
        else:
            return list(self.system_metrics)
    
    def get_aggregates(self):
        """
        Get aggregated metrics
        
        Returns:
            dict: Aggregated metrics
        """
        # Convert defaultdicts to regular dicts for serialization
        serializable_aggregates = dict(self.aggregates)
        serializable_aggregates['step_times'] = dict(serializable_aggregates['step_times'])
        serializable_aggregates['step_counts'] = dict(serializable_aggregates['step_counts'])
        serializable_aggregates['step_success_rate'] = {k: dict(v) for k, v in serializable_aggregates['step_success_rate'].items()}
        
        return serializable_aggregates
    
    def generate_metrics_summary(self):
        """
        Generate a summary of current metrics
        
        Returns:
            dict: Metrics summary
        """
        # Get latest system metrics
        latest_system_metrics = self.system_metrics[-1] if self.system_metrics else {}
        
        # Calculate success rate
        if self.aggregates['total_tasks'] > 0:
            success_rate = self.aggregates['completed_tasks'] / self.aggregates['total_tasks']
        else:
            success_rate = 0
            
        # Calculate step success rates
        step_success_rates = {}
        for step, counts in self.aggregates['step_success_rate'].items():
            if counts['total'] > 0:
                step_success_rates[step] = counts['success'] / counts['total']
            else:
                step_success_rates[step] = 0
        
        return {
            'timestamp': datetime.datetime.now().isoformat(),
            'task_metrics': {
                'total_tasks': self.aggregates['total_tasks'],
                'completed_tasks': self.aggregates['completed_tasks'],
                'failed_tasks': self.aggregates['failed_tasks'],
                'cancelled_tasks': self.aggregates['cancelled_tasks'],
                'active_tasks': self.aggregates['active_tasks'],
                'success_rate': success_rate,
                'avg_processing_time': self.aggregates['avg_processing_time'],
                'avg_task_size': self.aggregates['avg_task_size']
            },
            'step_metrics': {
                'avg_times': dict(self.aggregates['step_times']),
                'success_rates': step_success_rates
            },
            'system_metrics': latest_system_metrics
        }


# Singleton metrics collector instance
_metrics_collector = None

def get_metrics_collector():
    """
    Get the global metrics collector instance
    
    Returns:
        MetricsCollector: Metrics collector instance
    """
    global _metrics_collector
    
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
        _metrics_collector.start_monitoring()
        
    return _metrics_collector


# Alert definitions
class AlertLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class Alert:
    """Alert class for the monitoring system"""
    def __init__(self, level, message, source, timestamp=None, data=None):
        self.level = level
        self.message = message
        self.source = source
        self.timestamp = timestamp or datetime.datetime.now()
        self.data = data or {}
        self.alert_id = str(uuid.uuid4())
        
    def to_dict(self):
        """Convert alert to dictionary"""
        return {
            'alert_id': self.alert_id,
            'level': self.level,
            'message': self.message,
            'source': self.source,
            'timestamp': self.timestamp.isoformat(),
            'data': self.data
        }

class AlertManager:
    """
    Manages alerts for the monitoring system
    """
    
    def __init__(self, alerts_dir='uploads/alerts', max_alerts=1000):
        """
        Initialize the alert manager
        
        Args:
            alerts_dir (str): Directory to store alerts
            max_alerts (int): Maximum number of alerts to keep
        """
        self.alerts_dir = alerts_dir
        self.max_alerts = max_alerts
        self.alerts = deque(maxlen=max_alerts)
        
        # Ensure alerts directory exists
        os.makedirs(alerts_dir, exist_ok=True)
        
        # Load existing alerts
        self._load_alerts()
    
    def add_alert(self, level, message, source, data=None):
        """
        Add a new alert
        
        Args:
            level (AlertLevel): Alert level
            message (str): Alert message
            source (str): Alert source
            data (dict, optional): Alert data
            
        Returns:
            Alert: Created alert
        """
        alert = Alert(level, message, source, data=data)
        self.alerts.appendleft(alert)
        self._save_alerts()
        return alert
    
    def get_alerts(self, count=None, level=None):
        """
        Get alerts
        
        Args:
            count (int, optional): Number of recent alerts to get
            level (AlertLevel, optional): Filter by alert level
            
        Returns:
            list: Alerts
        """
        if level:
            filtered_alerts = [a for a in self.alerts if a.level == level]
        else:
            filtered_alerts = list(self.alerts)
            
        if count:
            return filtered_alerts[:count]
        else:
            return filtered_alerts
    
    def clear_alerts(self):
        """Clear all alerts"""
        self.alerts.clear()
        self._save_alerts()
    
    def _save_alerts(self):
        """Save alerts to disk"""
        try:
            alerts_path = os.path.join(self.alerts_dir, 'alerts.json')
            
            # Convert alerts to dictionaries
            alerts_dict = [alert.to_dict() for alert in self.alerts]
            
            with open(alerts_path, 'w') as f:
                json.dump(alerts_dict, f, indent=2)
                
            logger.debug("Alerts saved successfully")
        except Exception as e:
            logger.error(f"Error saving alerts: {str(e)}")
    
    def _load_alerts(self):
        """Load alerts from disk"""
        try:
            alerts_path = os.path.join(self.alerts_dir, 'alerts.json')
            
            if os.path.exists(alerts_path):
                with open(alerts_path, 'r') as f:
                    alerts_dict = json.load(f)
                    
                    # Convert dictionaries to alerts
                    for alert_dict in alerts_dict:
                        alert = Alert(
                            level=alert_dict['level'],
                            message=alert_dict['message'],
                            source=alert_dict['source'],
                            timestamp=datetime.datetime.fromisoformat(alert_dict['timestamp']),
                            data=alert_dict.get('data', {})
                        )
                        alert.alert_id = alert_dict.get('alert_id', str(uuid.uuid4()))
                        self.alerts.append(alert)
                        
            logger.debug("Alerts loaded successfully")
        except Exception as e:
            logger.error(f"Error loading alerts: {str(e)}")


# Singleton alert manager instance
_alert_manager = None

def get_alert_manager():
    """
    Get the global alert manager instance
    
    Returns:
        AlertManager: Alert manager instance
    """
    global _alert_manager
    
    if _alert_manager is None:
        _alert_manager = AlertManager()
        
    return _alert_manager