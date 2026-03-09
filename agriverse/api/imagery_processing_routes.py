"""
Agriverse Platform - Satellite Imagery Processing Routes
"""
import os
import json
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from agriverse.models.imagery import SatelliteImage
from agriverse.imagery.pipeline import get_pipeline, ProcessingTask, process_batch
from app import db

# Create blueprint
imagery_processing_bp = Blueprint('imagery_processing', __name__)

@imagery_processing_bp.route('/processing/tasks', methods=['GET'])
@jwt_required()
def get_all_tasks():
    """Get all processing tasks for the current user"""
    user_id = get_jwt_identity()
    
    # Get pipeline
    pipeline = get_pipeline()
    
    # Filter tasks for current user
    user_tasks = []
    for task_id, task in pipeline.tasks.items():
        # Check if task is associated with this user's image
        image_path = task.image_path
        filename = os.path.basename(image_path)
        
        # Check if image exists in database
        image = SatelliteImage.query.filter_by(file_path=image_path, owner_id=user_id).first()
        if image:
            user_tasks.append(task.to_dict())
    
    return jsonify({
        'count': len(user_tasks),
        'tasks': user_tasks
    })

@imagery_processing_bp.route('/processing/tasks/<task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    """Get a specific processing task"""
    user_id = get_jwt_identity()
    
    # Get pipeline
    pipeline = get_pipeline()
    
    # Get task
    task = pipeline.get_task(task_id)
    
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    
    # Check if task is associated with this user's image
    image_path = task.image_path
    
    # Check if image exists in database
    image = SatelliteImage.query.filter_by(file_path=image_path, owner_id=user_id).first()
    if not image:
        return jsonify({'error': 'Task not found'}), 404
    
    return jsonify(task.to_dict())

@imagery_processing_bp.route('/satellite-images/<int:image_id>/process', methods=['POST'])
@jwt_required()
def process_image(image_id):
    """Process a satellite image"""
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
        # Get processing options
        options = request.json or {}
        
        # Create output directory
        output_dir = os.path.join('uploads', 'processed', f"image_{image_id}")
        os.makedirs(output_dir, exist_ok=True)
        
        # Create processing task
        task = ProcessingTask(
            image_path=image.file_path,
            output_dir=output_dir,
            options=options
        )
        
        # Get pipeline
        pipeline = get_pipeline()
        
        # Process asynchronously
        future = pipeline.process_async(task)
        
        # Update image record with task reference
        processing_history = json.loads(image.processing_history or '{}')
        processing_history['latest_task'] = {
            'task_id': task.task_id,
            'created_at': task.start_time.isoformat() if task.start_time else None,
            'status': task.status.value
        }
        
        image.processing_history = json.dumps(processing_history)
        db.session.commit()
        
        return jsonify({
            'message': 'Processing started',
            'task_id': task.task_id,
            'image_id': image_id,
            'status': task.status.value
        })
    except Exception as e:
        current_app.logger.error(f"Error starting processing for image {image_id}: {str(e)}")
        return jsonify({'error': f'Error starting processing: {str(e)}'}), 500

@imagery_processing_bp.route('/processing/tasks/<task_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_task(task_id):
    """Cancel a processing task"""
    user_id = get_jwt_identity()
    
    # Get pipeline
    pipeline = get_pipeline()
    
    # Get task
    task = pipeline.get_task(task_id)
    
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    
    # Check if task is associated with this user's image
    image_path = task.image_path
    
    # Check if image exists in database
    image = SatelliteImage.query.filter_by(file_path=image_path, owner_id=user_id).first()
    if not image:
        return jsonify({'error': 'Task not found'}), 404
    
    # Cancel task
    result = pipeline.cancel_task(task_id)
    
    if result:
        # Update image record with task reference
        processing_history = json.loads(image.processing_history or '{}')
        if 'latest_task' in processing_history and processing_history['latest_task']['task_id'] == task_id:
            processing_history['latest_task']['status'] = 'CANCELLED'
            image.processing_history = json.dumps(processing_history)
            db.session.commit()
            
        return jsonify({
            'message': 'Task cancelled',
            'task_id': task_id
        })
    else:
        return jsonify({
            'message': 'Task could not be cancelled',
            'task_id': task_id
        }), 400

@imagery_processing_bp.route('/satellite-images/batch-process', methods=['POST'])
@jwt_required()
def batch_process_images():
    """Process a batch of satellite images"""
    user_id = get_jwt_identity()
    
    # Get request data
    data = request.json
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Get image IDs
    image_ids = data.get('image_ids', [])
    if not image_ids:
        return jsonify({'error': 'No image IDs provided'}), 400
    
    # Get processing options
    options = data.get('options', {})
    
    try:
        # Get images
        image_paths = []
        images = []
        
        for image_id in image_ids:
            image = SatelliteImage.query.get(image_id)
            
            if not image or image.owner_id != user_id:
                continue
                
            if not image.file_path or not os.path.exists(image.file_path):
                continue
                
            image_paths.append(image.file_path)
            images.append(image)
        
        if not image_paths:
            return jsonify({'error': 'No valid images found'}), 400
            
        # Create output directory
        output_dir = os.path.join('uploads', 'processed', f"batch_{user_id}_{int(datetime.datetime.now().timestamp())}")
        os.makedirs(output_dir, exist_ok=True)
        
        # Start batch processing in a separate thread
        from threading import Thread
        
        def process_images_thread():
            try:
                # Process batch
                result = process_batch(image_paths, output_dir=output_dir, options=options)
                
                # Update image records with task references
                for i, image in enumerate(images):
                    if i < len(result['results']):
                        task_result = result['results'][i]
                        
                        processing_history = json.loads(image.processing_history or '{}')
                        processing_history['latest_batch_task'] = {
                            'task_id': task_result.get('task_id'),
                            'batch_id': result.get('batch_id', str(datetime.datetime.now().timestamp())),
                            'status': task_result.get('status')
                        }
                        
                        image.processing_history = json.dumps(processing_history)
                        
                db.session.commit()
            except Exception as e:
                current_app.logger.error(f"Error in batch processing thread: {str(e)}")
        
        # Start processing thread
        thread = Thread(target=process_images_thread)
        thread.start()
        
        return jsonify({
            'message': 'Batch processing started',
            'image_count': len(image_paths),
            'output_dir': output_dir
        })
    except Exception as e:
        current_app.logger.error(f"Error starting batch processing: {str(e)}")
        return jsonify({'error': f'Error starting batch processing: {str(e)}'}), 500