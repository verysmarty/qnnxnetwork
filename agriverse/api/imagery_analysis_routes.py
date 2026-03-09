"""
Agriverse Platform - Satellite Imagery Analysis Routes
"""
import os
import json
import uuid
from flask import Blueprint, jsonify, request, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename

from agriverse.models.imagery import SatelliteImage
from agriverse.imagery.analysis import SatelliteImageAnalyzer
from agriverse.imagery.visualization import SatelliteImageVisualizer
from io import BytesIO

# Create blueprint
imagery_analysis_bp = Blueprint('imagery_analysis', __name__)

@imagery_analysis_bp.route('/satellite-images/<int:image_id>/analyze', methods=['GET'])
@jwt_required()
def analyze_satellite_image(image_id):
    """Analyze a satellite image and return basic data"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership or public status
    if not image.public and image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'Image file not found'}), 404
        
    try:
        # Create analyzer
        analyzer = SatelliteImageAnalyzer(image_path=image.file_path)
        
        # Get basic info
        basic_info = analyzer.get_basic_info()
        
        # Calculate statistics
        statistics = analyzer.calculate_statistics()
        
        return jsonify({
            'image_id': image_id,
            'name': image.name,
            'basic_info': basic_info,
            'statistics': statistics
        })
    except Exception as e:
        current_app.logger.error(f"Error analyzing image {image_id}: {str(e)}")
        return jsonify({'error': f'Error analyzing image: {str(e)}'}), 500

@imagery_analysis_bp.route('/satellite-images/<int:image_id>/histogram', methods=['GET'])
@jwt_required()
def get_image_histogram(image_id):
    """Get histogram data and visualization for a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership or public status
    if not image.public and image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'Image file not found'}), 404
        
    # Get query parameters
    band = request.args.get('band', type=int)
    format_type = request.args.get('format', 'data')  # 'data' or 'image'
    
    try:
        # Create analyzer
        analyzer = SatelliteImageAnalyzer(image_path=image.file_path)
        
        if format_type == 'data':
            # Return histogram data
            histogram_data = analyzer.get_histogram_data(band=band)
            return jsonify({
                'image_id': image_id,
                'name': image.name,
                'histogram': histogram_data
            })
        else:
            # Return histogram visualization
            histogram_image = analyzer.generate_histogram(band=band)
            return send_file(
                histogram_image, 
                mimetype='image/png',
                as_attachment=False,
                download_name=f"histogram_{image_id}.png"
            )
    except Exception as e:
        current_app.logger.error(f"Error generating histogram for image {image_id}: {str(e)}")
        return jsonify({'error': f'Error generating histogram: {str(e)}'}), 500

@imagery_analysis_bp.route('/satellite-images/<int:image_id>/ndvi', methods=['GET'])
@jwt_required()
def get_ndvi_visualization(image_id):
    """Get NDVI visualization for a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership or public status
    if not image.public and image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'Image file not found'}), 404
        
    # Get query parameters
    red_band = request.args.get('red_band', default=0, type=int)
    nir_band = request.args.get('nir_band', default=3, type=int)
    format_type = request.args.get('format', 'image')  # 'data' or 'image'
    
    try:
        # Create visualizer
        visualizer = SatelliteImageVisualizer(image_path=image.file_path)
        
        if format_type == 'data':
            # Return NDVI data
            analyzer = SatelliteImageAnalyzer(image_path=image.file_path)
            ndvi_array, _ = analyzer.calculate_ndvi(red_band=red_band, nir_band=nir_band)
            
            # Convert ndvi_array to a list for JSON serialization
            ndvi_data = {
                'min': float(ndvi_array.min()),
                'max': float(ndvi_array.max()),
                'mean': float(ndvi_array.mean()),
                'shape': ndvi_array.shape
            }
            
            return jsonify({
                'image_id': image_id,
                'name': image.name,
                'ndvi_stats': ndvi_data
            })
        else:
            # Return NDVI visualization
            ndvi_image = visualizer.create_ndvi_visualization(red_band=red_band, nir_band=nir_band)
            return send_file(
                ndvi_image, 
                mimetype='image/png',
                as_attachment=False,
                download_name=f"ndvi_{image_id}.png"
            )
    except Exception as e:
        current_app.logger.error(f"Error generating NDVI for image {image_id}: {str(e)}")
        return jsonify({'error': f'Error generating NDVI: {str(e)}'}), 500

@imagery_analysis_bp.route('/satellite-images/<int:image_id>/thumbnail', methods=['GET'])
@jwt_required()
def get_image_thumbnail(image_id):
    """Get a thumbnail for a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership or public status
    if not image.public and image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'Image file not found'}), 404
        
    # Get query parameters
    width = request.args.get('width', default=256, type=int)
    height = request.args.get('height', default=256, type=int)
    
    try:
        # Create analyzer
        analyzer = SatelliteImageAnalyzer(image_path=image.file_path)
        
        # Generate thumbnail
        thumbnail = analyzer.generate_thumbnail(size=(width, height))
        
        return send_file(
            thumbnail, 
            mimetype='image/png',
            as_attachment=False,
            download_name=f"thumbnail_{image_id}.png"
        )
    except Exception as e:
        current_app.logger.error(f"Error generating thumbnail for image {image_id}: {str(e)}")
        return jsonify({'error': f'Error generating thumbnail: {str(e)}'}), 500

@imagery_analysis_bp.route('/satellite-images/<int:image_id>/enhanced', methods=['GET'])
@jwt_required()
def get_enhanced_visualization(image_id):
    """Get enhanced visualization for a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership or public status
    if not image.public and image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'Image file not found'}), 404
        
    # Get query parameters
    factor = request.args.get('factor', default=1.5, type=float)
    
    try:
        # Create visualizer
        visualizer = SatelliteImageVisualizer(image_path=image.file_path)
        
        # Generate enhanced visualization
        enhanced = visualizer.create_enhanced_visualization(enhancement_factor=factor)
        
        return send_file(
            enhanced, 
            mimetype='image/png',
            as_attachment=False,
            download_name=f"enhanced_{image_id}.png"
        )
    except Exception as e:
        current_app.logger.error(f"Error generating enhanced visualization for image {image_id}: {str(e)}")
        return jsonify({'error': f'Error generating enhanced visualization: {str(e)}'}), 500

@imagery_analysis_bp.route('/satellite-images/<int:image_id>/composite', methods=['GET'])
@jwt_required()
def get_band_composite(image_id):
    """Get band composite for a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership or public status
    if not image.public and image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'Image file not found'}), 404
        
    # Get query parameters
    bands_str = request.args.get('bands', default='0,1,2')
    
    try:
        # Parse bands
        band_indices = tuple(int(b) for b in bands_str.split(','))
        
        # Create visualizer
        visualizer = SatelliteImageVisualizer(image_path=image.file_path)
        
        # Generate band composite
        composite = visualizer.create_band_composite(band_indices=band_indices)
        
        return send_file(
            composite, 
            mimetype='image/png',
            as_attachment=False,
            download_name=f"composite_{image_id}.png"
        )
    except Exception as e:
        current_app.logger.error(f"Error generating band composite for image {image_id}: {str(e)}")
        return jsonify({'error': f'Error generating band composite: {str(e)}'}), 500

@imagery_analysis_bp.route('/satellite-images/<int:image_id>/dashboard', methods=['GET'])
@jwt_required()
def get_visualization_dashboard(image_id):
    """Get a comprehensive visualization dashboard for a satellite image"""
    user_id = get_jwt_identity()
    
    # Get the image
    image = SatelliteImage.query.get_or_404(image_id)
    
    # Check ownership or public status
    if not image.public and image.owner_id != user_id:
        return jsonify({'error': 'Satellite image not found'}), 404
    
    # Check if file exists
    if not image.file_path or not os.path.exists(image.file_path):
        return jsonify({'error': 'Image file not found'}), 404
        
    # Get query parameters
    include_ndvi = request.args.get('ndvi', default='true').lower() == 'true'
    include_enhanced = request.args.get('enhanced', default='true').lower() == 'true'
    
    try:
        # Create visualizer
        visualizer = SatelliteImageVisualizer(image_path=image.file_path)
        
        # Generate dashboard
        dashboard = visualizer.create_visualization_dashboard(
            include_ndvi=include_ndvi,
            include_enhanced=include_enhanced
        )
        
        return send_file(
            dashboard, 
            mimetype='image/png',
            as_attachment=False,
            download_name=f"dashboard_{image_id}.png"
        )
    except Exception as e:
        current_app.logger.error(f"Error generating visualization dashboard for image {image_id}: {str(e)}")
        return jsonify({'error': f'Error generating visualization dashboard: {str(e)}'}), 500

@imagery_analysis_bp.route('/satellite-images/<int:image_id>/analysis', methods=['POST'])
@jwt_required()
def run_comprehensive_analysis(image_id):
    """Run a comprehensive analysis on a satellite image and save results"""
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
        # Create output directory
        output_dir = os.path.join('uploads', 'analysis', str(uuid.uuid4()))
        os.makedirs(output_dir, exist_ok=True)
        
        # Run analysis
        from agriverse.imagery.analysis import analyze_image
        analysis_results = analyze_image(image.file_path, output_dir=output_dir)
        
        # Create visualizations
        from agriverse.imagery.visualization import visualize_image
        visualization_results = visualize_image(image.file_path, output_dir=output_dir)
        
        # Save results reference to image
        image.processing_history = json.dumps({
            'analysis_time': analysis_results['analysis_time'],
            'analysis_dir': output_dir,
            'visualization_index': visualization_results.get('index_path')
        })
        
        from app import db
        db.session.commit()
        
        # Return results
        return jsonify({
            'image_id': image_id,
            'name': image.name,
            'analysis_results': analysis_results,
            'visualization_results': visualization_results
        })
    except Exception as e:
        current_app.logger.error(f"Error running comprehensive analysis on image {image_id}: {str(e)}")
        return jsonify({'error': f'Error running analysis: {str(e)}'}), 500