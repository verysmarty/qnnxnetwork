"""
Agriverse Platform - Satellite Imagery Monitoring and Metrics Routes
"""
import os
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from agriverse.imagery.metrics import get_metrics_collector, get_alert_manager, AlertLevel
from app import db

# Create blueprint
imagery_monitoring_bp = Blueprint('imagery_monitoring', __name__)

@imagery_monitoring_bp.route('/monitoring/metrics/summary', methods=['GET'])
@jwt_required()
def get_metrics_summary():
    """Get metrics summary"""
    # Only admin users can access detailed metrics
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get metrics collector
    metrics_collector = get_metrics_collector()
    
    # Generate summary
    summary = metrics_collector.generate_metrics_summary()
    
    return jsonify(summary)

@imagery_monitoring_bp.route('/monitoring/metrics/tasks', methods=['GET'])
@jwt_required()
def get_task_metrics():
    """Get task metrics"""
    # Only admin users can access detailed metrics
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get metrics collector
    metrics_collector = get_metrics_collector()
    
    # Get task metrics
    task_id = request.args.get('task_id')
    task_metrics = metrics_collector.get_task_metrics(task_id)
    
    if task_id and not task_metrics:
        return jsonify({'error': 'Task not found'}), 404
        
    return jsonify(task_metrics)

@imagery_monitoring_bp.route('/monitoring/metrics/system', methods=['GET'])
@jwt_required()
def get_system_metrics():
    """Get system metrics"""
    # Only admin users can access detailed metrics
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get metrics collector
    metrics_collector = get_metrics_collector()
    
    # Get system metrics
    count = request.args.get('count', type=int)
    system_metrics = metrics_collector.get_system_metrics(count)
    
    return jsonify(system_metrics)

@imagery_monitoring_bp.route('/monitoring/metrics/aggregates', methods=['GET'])
@jwt_required()
def get_aggregate_metrics():
    """Get aggregate metrics"""
    # Only admin users can access detailed metrics
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get metrics collector
    metrics_collector = get_metrics_collector()
    
    # Get aggregates
    aggregates = metrics_collector.get_aggregates()
    
    return jsonify(aggregates)

@imagery_monitoring_bp.route('/monitoring/alerts', methods=['GET'])
@jwt_required()
def get_alerts():
    """Get alerts"""
    # Only admin users can access alerts
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get alert manager
    alert_manager = get_alert_manager()
    
    # Get alerts
    count = request.args.get('count', type=int)
    level = request.args.get('level')
    
    # Validate level
    if level and not any(level == lvl.value for lvl in AlertLevel):
        return jsonify({'error': 'Invalid alert level'}), 400
        
    # Get alerts
    alerts = alert_manager.get_alerts(count=count, level=level)
    
    # Convert to dictionaries
    alerts_dict = [alert.to_dict() for alert in alerts]
    
    return jsonify({
        'count': len(alerts_dict),
        'alerts': alerts_dict
    })

@imagery_monitoring_bp.route('/monitoring/alerts', methods=['POST'])
@jwt_required()
def add_alert():
    """Add a new alert"""
    # Only admin users can add alerts
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get request data
    data = request.json
    if not data:
        return jsonify({'error': 'No data provided'}), 400
        
    # Validate required fields
    if 'level' not in data or 'message' not in data or 'source' not in data:
        return jsonify({'error': 'Missing required fields'}), 400
        
    # Validate level
    level = data['level']
    if not any(level == lvl.value for lvl in AlertLevel):
        return jsonify({'error': 'Invalid alert level'}), 400
        
    # Get alert manager
    alert_manager = get_alert_manager()
    
    # Add alert
    alert = alert_manager.add_alert(
        level=level,
        message=data['message'],
        source=data['source'],
        data=data.get('data')
    )
    
    return jsonify(alert.to_dict()), 201

@imagery_monitoring_bp.route('/monitoring/alerts/clear', methods=['POST'])
@jwt_required()
def clear_alerts():
    """Clear all alerts"""
    # Only admin users can clear alerts
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get alert manager
    alert_manager = get_alert_manager()
    
    # Clear alerts
    alert_manager.clear_alerts()
    
    return jsonify({'message': 'Alerts cleared successfully'})

@imagery_monitoring_bp.route('/monitoring/dashboard', methods=['GET'])
@jwt_required()
def get_monitoring_dashboard():
    """Get monitoring dashboard data"""
    # Only admin users can access the dashboard
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get metrics collector
    metrics_collector = get_metrics_collector()
    
    # Get alert manager
    alert_manager = get_alert_manager()
    
    # Get metrics summary
    summary = metrics_collector.generate_metrics_summary()
    
    # Get recent system metrics (last 60)
    system_metrics = metrics_collector.get_system_metrics(count=60)
    
    # Get recent alerts (last 10)
    alerts = alert_manager.get_alerts(count=10)
    alerts_dict = [alert.to_dict() for alert in alerts]
    
    # Get storage stats
    from agriverse.imagery.storage import get_storage_manager
    storage_manager = get_storage_manager()
    storage_stats = storage_manager.get_storage_stats()
    
    # Get recent tasks
    task_metrics = metrics_collector.get_task_metrics()
    recent_tasks = sorted(
        task_metrics.values(),
        key=lambda t: t.get('start_time', ''),
        reverse=True
    )[:10]
    
    # Return dashboard data
    return jsonify({
        'summary': summary,
        'system_metrics': system_metrics,
        'alerts': alerts_dict,
        'storage_stats': storage_stats,
        'recent_tasks': recent_tasks
    })