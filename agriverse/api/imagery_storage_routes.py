"""
Agriverse Platform - Satellite Imagery Storage Management Routes
"""
import os
import json
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from agriverse.models.imagery import SatelliteImage
from agriverse.imagery.storage import get_storage_manager
from app import db

# Create blueprint
imagery_storage_bp = Blueprint('imagery_storage', __name__)

@imagery_storage_bp.route('/storage/stats', methods=['GET'])
@jwt_required()
def get_storage_stats():
    """Get storage statistics"""
    # Only admin users can access this
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get storage manager
    storage_manager = get_storage_manager()
    
    # Get stats
    stats = storage_manager.get_storage_stats()
    
    return jsonify(stats)

@imagery_storage_bp.route('/storage/tiers', methods=['GET'])
@jwt_required()
def get_storage_tiers():
    """Get storage tiers"""
    # Only admin users can access this
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get storage manager
    storage_manager = get_storage_manager()
    
    # Get tiers
    tiers = []
    for tier in storage_manager.tiers:
        tiers.append({
            'name': tier.name,
            'path': str(tier.path),
            'max_size_gb': tier.max_size_gb,
            'retention_days': tier.retention_days,
            'is_archive': tier.is_archive,
            'usage_gb': tier.get_usage_gb(),
            'is_full': tier.is_full()
        })
    
    return jsonify(tiers)

@imagery_storage_bp.route('/storage/optimize', methods=['POST'])
@jwt_required()
def optimize_storage():
    """Optimize storage"""
    # Only admin users can access this
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get storage manager
    storage_manager = get_storage_manager()
    
    # Optimize storage
    result = storage_manager.optimize_storage()
    
    return jsonify(result)

@imagery_storage_bp.route('/storage/prune', methods=['POST'])
@jwt_required()
def prune_storage():
    """Prune expired files"""
    # Only admin users can access this
    from agriverse.models.base import User
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user or user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    # Get storage manager
    storage_manager = get_storage_manager()
    
    # Prune expired files
    result = storage_manager.prune_expired_files()
    
    return jsonify(result)

@imagery_storage_bp.route('/satellite-images/<int:image_id>/store', methods=['POST'])
@jwt_required()
def store_satellite_image(image_id):
    """Store a satellite image in the distributed storage system"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership
    if image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'Image file not found'}), 404
        
    try:
        # Get storage parameters
        data = request.json or {}
        access_frequency = data.get('access_frequency', 'medium')
        importance = data.get('importance', 'standard')
        
        # Custom metadata
        metadata = {
            'satellite_image_id': image.id,
            'name': image.name,
            'description': image.description,
            'source': image.source,
            'acquisition_date': image.acquisition_date.isoformat() if image.acquisition_date else None,
            'coordinate_system': image.coordinate_system,
            'resolution': image.resolution,
            'cloud_cover': image.cloud_cover,
            'center_lat': image.center_lat,
            'center_lon': image.center_lon,
            'boundary_coordinates': image.boundary_coordinates,
            'field_id': image.field_id,
            'farm_id': image.farm_id,
            'processing_level': image.processing_level
        }
        
        # Get storage manager
        storage_manager = get_storage_manager()
        
        # Store the file
        result = storage_manager.store_file(
            image.file_path,
            metadata=metadata,
            access_frequency=access_frequency,
            importance=importance
        )
        
        # Update image record with storage information
        image.processing_history = json.dumps({
            'storage': {
                'tier': result['tier_name'],
                'path': result['storage_path'],
                'stored_at': result['stored_at']
            }
        })
        
        db.session.commit()
        
        return jsonify({
            'message': 'Image stored successfully',
            'storage_info': result
        })
    except Exception as e:
        current_app.logger.error(f"Error storing image {image_id}: {str(e)}")
        return jsonify({'error': f'Error storing image: {str(e)}'}), 500

@imagery_storage_bp.route('/satellite-images/<int:image_id>/migrate', methods=['POST'])
@jwt_required()
def migrate_satellite_image(image_id):
    """Migrate a satellite image to a different storage tier"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership
    if image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
        
    try:
        # Get destination tier
        data = request.json or {}
        dest_tier = data.get('tier')
        
        if not dest_tier:
            return jsonify({'error': 'Destination tier not specified'}), 400
            
        # Get current storage path
        if not image.processing_history:
            return jsonify({'error': 'Image not stored in distributed storage'}), 400
            
        storage_info = json.loads(image.processing_history).get('storage', {})
        current_path = storage_info.get('path')
        
        if not current_path:
            return jsonify({'error': 'Image not stored in distributed storage'}), 400
            
        # Get storage manager
        storage_manager = get_storage_manager()
        
        # Migrate the file
        result = storage_manager.migrate_file(current_path, dest_tier)
        
        # Update image record with new storage information
        image.processing_history = json.dumps({
            'storage': {
                'tier': result['tier_name'],
                'path': result['storage_path'],
                'stored_at': result['stored_at'],
                'migrated_at': result['migrated_at'],
                'previous_path': result['previous_storage_path']
            }
        })
        
        db.session.commit()
        
        return jsonify({
            'message': 'Image migrated successfully',
            'storage_info': result
        })
    except Exception as e:
        current_app.logger.error(f"Error migrating image {image_id}: {str(e)}")
        return jsonify({'error': f'Error migrating image: {str(e)}'}), 500

@imagery_storage_bp.route('/satellite-images/storage-stats', methods=['GET'])
@jwt_required()
def get_satellite_images_storage_stats():
    """Get storage statistics for satellite images"""
    user_id = get_jwt_identity()
    
    # Get total counts
    total_images = SatelliteImage.query.filter_by(owner_id=user_id).count()
    
    # Get total size
    total_size_query = db.session.query(db.func.sum(SatelliteImage.file_size))
    total_size_query = total_size_query.filter(SatelliteImage.owner_id == user_id)
    total_size_bytes = total_size_query.scalar() or 0
    
    # Get counts by storage tier
    tier_counts = {
        'hot': 0,
        'warm': 0,
        'cold': 0,
        'not_stored': 0
    }
    
    # Get images with storage information
    images = SatelliteImage.query.filter_by(owner_id=user_id).all()
    
    for image in images:
        if not image.processing_history:
            tier_counts['not_stored'] += 1
            continue
            
        try:
            storage_info = json.loads(image.processing_history).get('storage', {})
            tier = storage_info.get('tier')
            
            if tier in tier_counts:
                tier_counts[tier] += 1
            else:
                tier_counts['not_stored'] += 1
        except:
            tier_counts['not_stored'] += 1
    
    return jsonify({
        'total_images': total_images,
        'total_size_bytes': total_size_bytes,
        'total_size_gb': total_size_bytes / (1024 * 1024 * 1024),
        'tier_counts': tier_counts
    })