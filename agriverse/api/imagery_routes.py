"""
Agriverse Platform - Satellite Imagery Routes
"""
import os
import json
from datetime import datetime
from flask import Blueprint, jsonify, request, current_app, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from agriverse.models.imagery import SatelliteImage, FileChunk
from agriverse.utils.file_upload import (
    generate_upload_id, 
    save_chunk, 
    get_chunk_status, 
    assemble_file, 
    cleanup_chunks,
    extract_image_metadata
)
from app import db

# Create blueprint
imagery_bp = Blueprint('imagery', __name__)

@imagery_bp.route('/satellite-images', methods=['GET'])
@jwt_required()
def get_satellite_images():
    """Get all satellite images for the current user"""
    user_id = get_jwt_identity()
    
    # Get query parameters
    farm_id = request.args.get('farm_id', type=int)
    field_id = request.args.get('field_id', type=int)
    
    # Base query
    query = SatelliteImage.query.filter_by(owner_id=user_id)
    
    # Apply filters if provided
    if farm_id:
        query = query.filter_by(farm_id=farm_id)
    
    if field_id:
        query = query.filter_by(field_id=field_id)
    
    # Execute query
    images = query.order_by(SatelliteImage.acquisition_date.desc()).all()
    
    return jsonify({
        'satellite_images': [image.to_dict() for image in images],
        'count': len(images)
    })

@imagery_bp.route('/satellite-images/<int:image_id>', methods=['GET'])
@jwt_required()
def get_satellite_image(image_id):
    """Get a specific satellite image by ID"""
    user_id = get_jwt_identity()
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Ensure the image belongs to the current user
    if image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
        
    return jsonify(image.to_dict(include_file_path=True))

@imagery_bp.route('/satellite-images/initialize-upload', methods=['POST'])
@jwt_required()
def initialize_upload():
    """Initialize a new satellite image upload"""
    user_id = get_jwt_identity()
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Validate required fields
    required_fields = ['name', 'source', 'total_chunks', 'file_size']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    try:
        # Generate a unique upload ID
        upload_id = generate_upload_id()
        
        # Create a new satellite image record
        image = SatelliteImage(
            name=data['name'],
            description=data.get('description', ''),
            source=data['source'],
            acquisition_date=datetime.fromisoformat(data['acquisition_date']) if 'acquisition_date' in data else datetime.utcnow(),
            file_size=data['file_size'],
            file_format=data.get('file_format'),
            upload_id=upload_id,
            total_chunks=data['total_chunks'],
            received_chunks=0,
            upload_status="INITIALIZED",
            coordinate_system=data.get('coordinate_system'),
            resolution=data.get('resolution'),
            cloud_cover=data.get('cloud_cover'),
            center_lat=data.get('center_lat'),
            center_lon=data.get('center_lon'),
            boundary_coordinates=json.dumps(data['boundary_coordinates']) if 'boundary_coordinates' in data else None,
            bands=json.dumps(data['bands']) if 'bands' in data else None,
            processing_level=data.get('processing_level'),
            farm_id=data.get('farm_id'),
            field_id=data.get('field_id'),
            owner_id=user_id
        )
        
        db.session.add(image)
        db.session.commit()
        
        # Create file chunk records
        for i in range(data['total_chunks']):
            chunk = FileChunk(
                upload_id=upload_id,
                chunk_index=i,
                chunk_size=0,  # Will be updated when the chunk is received
                status="PENDING",
                satellite_image_id=image.id
            )
            db.session.add(chunk)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Upload initialized successfully',
            'upload_id': upload_id,
            'satellite_image_id': image.id,
            'total_chunks': data['total_chunks']
        }), 201
        
    except ValueError as e:
        return jsonify({'error': f'Invalid data format: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error initializing upload: {str(e)}")
        return jsonify({'error': 'Failed to initialize upload'}), 500

@imagery_bp.route('/satellite-images/upload-chunk/<upload_id>/<int:chunk_index>', methods=['POST'])
@jwt_required()
def upload_chunk(upload_id, chunk_index):
    """Upload a chunk of a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the satellite image record
    image = SatelliteImage.query.filter_by(upload_id=upload_id).first()
    if not image:
        return jsonify({'error': 'Upload not found'}), 404
    
    # Ensure the image belongs to the current user
    if image.owner_id != user_id:
        return jsonify({'error': 'Upload not found'}), 404
    
    # Get the chunk record
    chunk = FileChunk.query.filter_by(upload_id=upload_id, chunk_index=chunk_index).first()
    if not chunk:
        return jsonify({'error': 'Chunk not found'}), 404
    
    # Check if chunk already received
    if chunk.status == "RECEIVED":
        return jsonify({
            'message': 'Chunk already received',
            'chunk_index': chunk_index,
            'status': chunk.status
        })
    
    # Check if we have the file data
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    try:
        # Save the chunk
        chunk_result = save_chunk(upload_id, chunk_index, file.read())
        
        if chunk_result['status'] == 'success':
            # Update chunk record
            chunk.chunk_size = chunk_result['chunk_size']
            chunk.chunk_checksum = chunk_result['chunk_hash']
            chunk.file_path = chunk_result['saved_path']
            chunk.status = "RECEIVED"
            
            # Update image record
            image.received_chunks += 1
            image.update_upload_progress()
            
            if image.received_chunks == image.total_chunks:
                image.upload_status = "READY_FOR_ASSEMBLY"
            
            db.session.commit()
            
            return jsonify({
                'message': 'Chunk uploaded successfully',
                'chunk_index': chunk_index,
                'upload_progress': image.upload_progress,
                'received_chunks': image.received_chunks,
                'total_chunks': image.total_chunks
            })
        else:
            return jsonify({'error': 'Failed to save chunk'}), 500
            
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error uploading chunk: {str(e)}")
        return jsonify({'error': f'Failed to upload chunk: {str(e)}'}), 500

@imagery_bp.route('/satellite-images/upload-status/<upload_id>', methods=['GET'])
@jwt_required()
def get_upload_status(upload_id):
    """Get the status of a satellite image upload"""
    user_id = get_jwt_identity()
    
    # Get the satellite image record
    image = SatelliteImage.query.filter_by(upload_id=upload_id).first()
    if not image:
        return jsonify({'error': 'Upload not found'}), 404
    
    # Ensure the image belongs to the current user
    if image.owner_id != user_id:
        return jsonify({'error': 'Upload not found'}), 404
    
    # Get the status of all chunks
    chunk_status = get_chunk_status(upload_id, image.total_chunks)
    
    return jsonify({
        'satellite_image_id': image.id,
        'name': image.name,
        'upload_status': image.upload_status,
        'upload_progress': image.upload_progress,
        'received_chunks': image.received_chunks,
        'total_chunks': image.total_chunks,
        'chunks': chunk_status['chunks']
    })

@imagery_bp.route('/satellite-images/complete-upload/<upload_id>', methods=['POST'])
@jwt_required()
def complete_upload(upload_id):
    """Complete a satellite image upload by assembling the chunks"""
    user_id = get_jwt_identity()
    
    # Get the satellite image record
    image = SatelliteImage.query.filter_by(upload_id=upload_id).first()
    if not image:
        return jsonify({'error': 'Upload not found'}), 404
    
    # Ensure the image belongs to the current user
    if image.owner_id != user_id:
        return jsonify({'error': 'Upload not found'}), 404
    
    # Check if all chunks are received
    if image.received_chunks < image.total_chunks:
        return jsonify({
            'error': 'Not all chunks have been received',
            'received_chunks': image.received_chunks,
            'total_chunks': image.total_chunks
        }), 400
    
    try:
        # Assemble the file
        output_filename = f"{upload_id}_{secure_filename(image.name)}"
        assembly_result = assemble_file(upload_id, image.total_chunks, output_filename)
        
        if assembly_result['status'] == 'success':
            # Update image record
            image.file_path = assembly_result['file_path']
            image.checksum = assembly_result['file_hash']
            image.upload_status = "COMPLETED"
            
            # Extract metadata if possible
            metadata_result = extract_image_metadata(assembly_result['file_path'])
            if metadata_result['status'] in ['success', 'partial']:
                # Update with any additional metadata
                metadata = metadata_result.get('metadata', {})
                
                # This would be more comprehensive in a production environment
                if 'width' in metadata and 'height' in metadata:
                    image.bands = json.dumps([{
                        "width": metadata['width'],
                        "height": metadata['height'],
                        "format": metadata.get('format', ''),
                        "mode": metadata.get('mode', '')
                    }])
            
            db.session.commit()
            
            # Optionally clean up chunks to save space
            cleanup_chunks(upload_id, image.total_chunks)
            
            return jsonify({
                'message': 'Upload completed successfully',
                'satellite_image_id': image.id,
                'name': image.name,
                'file_size': assembly_result['file_size'],
                'checksum': assembly_result['file_hash']
            })
        else:
            return jsonify({'error': 'Failed to assemble file', 'details': assembly_result.get('error')}), 500
            
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error completing upload: {str(e)}")
        return jsonify({'error': f'Failed to complete upload: {str(e)}'}), 500

@imagery_bp.route('/satellite-images/cancel-upload/<upload_id>', methods=['POST'])
@jwt_required()
def cancel_upload(upload_id):
    """Cancel a satellite image upload and clean up chunks"""
    user_id = get_jwt_identity()
    
    # Get the satellite image record
    image = SatelliteImage.query.filter_by(upload_id=upload_id).first()
    if not image:
        return jsonify({'error': 'Upload not found'}), 404
    
    # Ensure the image belongs to the current user
    if image.owner_id != user_id:
        return jsonify({'error': 'Upload not found'}), 404
    
    try:
        # Update image record
        image.upload_status = "CANCELLED"
        db.session.commit()
        
        # Clean up chunks
        cleanup_result = cleanup_chunks(upload_id)
        
        return jsonify({
            'message': 'Upload cancelled successfully',
            'satellite_image_id': image.id,
            'cleanup_status': cleanup_result['status']
        })
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error cancelling upload: {str(e)}")
        return jsonify({'error': f'Failed to cancel upload: {str(e)}'}), 500

@imagery_bp.route('/satellite-images/download/<int:image_id>', methods=['GET'])
@jwt_required()
def download_satellite_image(image_id):
    """Download a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the satellite image record
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Ensure the image belongs to the current user or is public
    if not image.public and image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if the file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'File not found'}), 404
    
    # Get file name
    file_name = os.path.basename(image.file_path)
    
    # Send the file
    return send_file(
        image.file_path,
        mimetype='application/octet-stream',
        as_attachment=True,
        download_name=file_name
    )

@imagery_bp.route('/satellite-images/<int:image_id>', methods=['DELETE'])
@jwt_required()
def delete_satellite_image(image_id):
    """Delete a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the satellite image record
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Ensure the image belongs to the current user
    if image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    try:
        # Delete the file if it exists
        if image.file_path and os.path.exists(image.file_path):
            os.remove(image.file_path)
        
        # Delete all associated chunks
        chunks = FileChunk.query.filter_by(satellite_image_id=image.id).all()
        for chunk in chunks:
            db.session.delete(chunk)
        
        # Delete the image record
        db.session.delete(image)
        db.session.commit()
        
        return jsonify({
            'message': 'Satellite image deleted successfully'
        })
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting satellite image: {str(e)}")
        return jsonify({'error': f'Failed to delete satellite image: {str(e)}'}), 500

@imagery_bp.route('/satellite-images/<int:image_id>/link-to-field/<int:field_id>', methods=['POST'])
@jwt_required()
def link_image_to_field(image_id, field_id):
    """Link a satellite image to a field"""
    user_id = get_jwt_identity()
    
    # Get the satellite image record
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Ensure the image belongs to the current user
    if image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Get the field record
    from agriverse.models.agriculture import Field
    field = Field.query.get_or_404(field_id)
    
    # Ensure the field belongs to a farm owned by the current user
    if field.farm.owner_id != user_id:
        return jsonify({'error': 'Field not found'}), 404
    
    try:
        # Link the image to the field
        image.field_id = field_id
        image.farm_id = field.farm_id  # Also link to the farm
        db.session.commit()
        
        return jsonify({
            'message': 'Satellite image linked to field successfully',
            'satellite_image_id': image.id,
            'field_id': field_id,
            'farm_id': field.farm_id
        })
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error linking satellite image to field: {str(e)}")
        return jsonify({'error': f'Failed to link satellite image to field: {str(e)}'}), 500