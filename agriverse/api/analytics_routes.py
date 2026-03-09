"""
Agriverse Platform - Analytics Routes
"""
import json
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func
from agriverse.models.base import User, Analysis
from agriverse.models.agriculture import Farm, Field, Crop, SoilData, WeatherData, AgriculturalProduct
from app import db

# Create blueprint
analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route('/farm-summary', methods=['GET'])
@jwt_required()
def get_farm_summary():
    """Get a summary of all farms owned by the current user"""
    user_id = get_jwt_identity()
    
    # Get farm statistics
    farms = Farm.query.filter_by(owner_id=user_id).all()
    farm_count = len(farms)
    total_farm_area = sum(farm.area_hectares for farm in farms if farm.area_hectares)
    
    # Get field statistics
    farm_ids = [farm.id for farm in farms]
    fields = Field.query.filter(Field.farm_id.in_(farm_ids)).all()
    field_count = len(fields)
    field_types = {}
    soil_types = {}
    irrigation_types = {}
    total_field_area = 0
    
    for field in fields:
        if field.area_hectares:
            total_field_area += field.area_hectares
        
        if field.field_type:
            field_types[field.field_type] = field_types.get(field.field_type, 0) + 1
        
        if field.soil_type:
            soil_types[field.soil_type] = soil_types.get(field.soil_type, 0) + 1
        
        if field.irrigation_type:
            irrigation_types[field.irrigation_type] = irrigation_types.get(field.irrigation_type, 0) + 1
    
    # Get crop statistics
    all_crops = []
    for field in fields:
        all_crops.extend(field.crops)
    
    # Remove duplicates
    unique_crops = list({crop.id: crop for crop in all_crops}.values())
    crop_count = len(unique_crops)
    crop_types = {}
    
    for crop in unique_crops:
        if crop.crop_type:
            crop_types[crop.crop_type] = crop_types.get(crop.crop_type, 0) + 1
    
    # Prepare the response
    summary = {
        'farms': {
            'count': farm_count,
            'total_area_hectares': total_farm_area,
            'countries': list(set(farm.country for farm in farms if farm.country)),
            'regions': list(set(farm.region for farm in farms if farm.region))
        },
        'fields': {
            'count': field_count,
            'total_area_hectares': total_field_area,
            'field_types': field_types,
            'soil_types': soil_types,
            'irrigation_types': irrigation_types
        },
        'crops': {
            'count': crop_count,
            'crop_types': crop_types,
            'growth_stages': list(set(crop.growth_stage for crop in unique_crops if crop.growth_stage))
        }
    }
    
    return jsonify(summary)

@analytics_bp.route('/field-analytics/<int:field_id>', methods=['GET'])
@jwt_required()
def get_field_analytics(field_id):
    """Get analytics for a specific field"""
    user_id = get_jwt_identity()
    field = Field.query.get_or_404(field_id)
    
    # Ensure the field belongs to a farm owned by the current user
    if field.farm.owner_id != user_id:
        return jsonify({'error': 'Field not found'}), 404
    
    # Get soil data for the field
    soil_data = SoilData.query.filter_by(field_id=field_id).order_by(SoilData.timestamp).all()
    
    # Process soil data into time series
    soil_time_series = {
        'timestamps': [],
        'ph': [],
        'nitrogen': [],
        'phosphorus': [],
        'potassium': [],
        'organic_matter': []
    }
    
    for data_point in soil_data:
        soil_time_series['timestamps'].append(data_point.timestamp.isoformat())
        soil_time_series['ph'].append(data_point.ph if data_point.ph is not None else None)
        soil_time_series['nitrogen'].append(data_point.nitrogen if data_point.nitrogen is not None else None)
        soil_time_series['phosphorus'].append(data_point.phosphorus if data_point.phosphorus is not None else None)
        soil_time_series['potassium'].append(data_point.potassium if data_point.potassium is not None else None)
        soil_time_series['organic_matter'].append(data_point.organic_matter if data_point.organic_matter is not None else None)
    
    # Get crop data for the field
    crops = field.crops
    crop_summary = []
    
    for crop in crops:
        crop_info = {
            'id': crop.id,
            'name': crop.name,
            'crop_type': crop.crop_type,
            'planting_date': crop.planting_date.isoformat() if crop.planting_date else None,
            'harvest_date': crop.harvest_date.isoformat() if crop.harvest_date else None,
            'growth_stage': crop.growth_stage,
            'expected_yield': crop.expected_yield,
            'actual_yield': crop.actual_yield
        }
        crop_summary.append(crop_info)
    
    # Prepare the response
    analytics = {
        'field': field.to_dict(),
        'soil_data': soil_time_series,
        'crops': crop_summary,
        'last_updated': datetime.utcnow().isoformat()
    }
    
    return jsonify(analytics)

@analytics_bp.route('/farm-weather/<int:farm_id>', methods=['GET'])
@jwt_required()
def get_farm_weather(farm_id):
    """Get weather data for a specific farm"""
    user_id = get_jwt_identity()
    farm = Farm.query.get_or_404(farm_id)
    
    # Ensure the farm belongs to the current user
    if farm.owner_id != user_id:
        return jsonify({'error': 'Farm not found'}), 404
    
    # Get time range from query parameters or default to last 7 days
    days = request.args.get('days', 7, type=int)
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get weather data for the farm within the time range
    weather_data = WeatherData.query.filter_by(farm_id=farm_id) \
                                    .filter(WeatherData.timestamp >= start_date) \
                                    .filter(WeatherData.timestamp <= end_date) \
                                    .order_by(WeatherData.timestamp).all()
    
    # Process weather data into time series
    weather_time_series = {
        'timestamps': [],
        'temperature': [],
        'humidity': [],
        'precipitation': [],
        'wind_speed': [],
        'wind_direction': []
    }
    
    for data_point in weather_data:
        weather_time_series['timestamps'].append(data_point.timestamp.isoformat())
        weather_time_series['temperature'].append(data_point.temperature)
        weather_time_series['humidity'].append(data_point.humidity)
        weather_time_series['precipitation'].append(data_point.precipitation)
        weather_time_series['wind_speed'].append(data_point.wind_speed)
        weather_time_series['wind_direction'].append(data_point.wind_direction)
    
    # Calculate daily averages
    daily_averages = {}
    
    for data_point in weather_data:
        day = data_point.timestamp.date().isoformat()
        
        if day not in daily_averages:
            daily_averages[day] = {
                'temperature': [],
                'humidity': [],
                'precipitation': 0,  # Sum for precipitation
                'wind_speed': [],
                'count': 0
            }
        
        daily_averages[day]['temperature'].append(data_point.temperature)
        daily_averages[day]['humidity'].append(data_point.humidity)
        daily_averages[day]['precipitation'] += data_point.precipitation if data_point.precipitation else 0
        daily_averages[day]['wind_speed'].append(data_point.wind_speed)
        daily_averages[day]['count'] += 1
    
    # Calculate the averages
    for day, data in daily_averages.items():
        count = data['count']
        if count > 0:
            daily_averages[day]['temperature'] = sum(data['temperature']) / count if data['temperature'] else None
            daily_averages[day]['humidity'] = sum(data['humidity']) / count if data['humidity'] else None
            daily_averages[day]['wind_speed'] = sum(data['wind_speed']) / count if data['wind_speed'] else None
    
    # Prepare the response
    analytics = {
        'farm': farm.to_dict(),
        'weather_data': weather_time_series,
        'daily_averages': daily_averages,
        'time_range': {
            'start': start_date.isoformat(),
            'end': end_date.isoformat(),
            'days': days
        },
        'last_updated': datetime.utcnow().isoformat()
    }
    
    return jsonify(analytics)

@analytics_bp.route('/crop-performance', methods=['GET'])
@jwt_required()
def get_crop_performance():
    """Get performance metrics for crops"""
    user_id = get_jwt_identity()
    
    # Get all farms owned by the user
    farms = Farm.query.filter_by(owner_id=user_id).all()
    farm_ids = [farm.id for farm in farms]
    
    # Get all fields for these farms
    fields = Field.query.filter(Field.farm_id.in_(farm_ids)).all()
    
    # Get all crops associated with these fields
    all_crops = []
    for field in fields:
        all_crops.extend(field.crops)
    
    # Remove duplicates
    unique_crops = list({crop.id: crop for crop in all_crops}.values())
    
    # Group crops by type
    crop_types = {}
    
    for crop in unique_crops:
        if crop.crop_type:
            if crop.crop_type not in crop_types:
                crop_types[crop.crop_type] = []
            crop_types[crop.crop_type].append(crop)
    
    # Calculate performance metrics for each crop type
    performance_metrics = {}
    
    for crop_type, crops in crop_types.items():
        expected_yields = [crop.expected_yield for crop in crops if crop.expected_yield is not None]
        actual_yields = [crop.actual_yield for crop in crops if crop.actual_yield is not None]
        
        avg_expected_yield = sum(expected_yields) / len(expected_yields) if expected_yields else None
        avg_actual_yield = sum(actual_yields) / len(actual_yields) if actual_yields else None
        
        # Calculate yield difference percentage
        yield_difference_pct = None
        if avg_expected_yield and avg_actual_yield:
            yield_difference_pct = ((avg_actual_yield - avg_expected_yield) / avg_expected_yield) * 100
        
        performance_metrics[crop_type] = {
            'count': len(crops),
            'avg_expected_yield': avg_expected_yield,
            'avg_actual_yield': avg_actual_yield,
            'yield_difference_pct': yield_difference_pct,
            'samples': len(actual_yields)  # Number of crops with actual yield data
        }
    
    # Prepare the response
    analytics = {
        'crop_performance': performance_metrics,
        'total_crops': len(unique_crops),
        'crop_types': list(crop_types.keys()),
        'last_updated': datetime.utcnow().isoformat()
    }
    
    return jsonify(analytics)

@analytics_bp.route('/market-analytics', methods=['GET'])
@jwt_required()
def get_market_analytics():
    """Get market analytics for agricultural products"""
    user_id = get_jwt_identity()
    
    # Get products listed by the current user
    user_products = AgriculturalProduct.query.filter_by(seller_id=user_id).all()
    
    # Get all available products for market comparison
    all_products = AgriculturalProduct.query.filter_by(status="AVAILABLE").all()
    
    # Group products by category
    categories = {}
    
    for product in all_products:
        if product.category:
            if product.category not in categories:
                categories[product.category] = {
                    'count': 0,
                    'avg_price': 0,
                    'min_price': float('inf'),
                    'max_price': 0,
                    'your_products': 0,
                    'your_avg_price': 0
                }
            
            # Update category stats
            categories[product.category]['count'] += 1
            categories[product.category]['avg_price'] += product.price_per_unit
            categories[product.category]['min_price'] = min(categories[product.category]['min_price'], product.price_per_unit)
            categories[product.category]['max_price'] = max(categories[product.category]['max_price'], product.price_per_unit)
    
    # Calculate averages
    for category, stats in categories.items():
        if stats['count'] > 0:
            stats['avg_price'] = stats['avg_price'] / stats['count']
    
    # Add user's product info to categories
    for product in user_products:
        if product.category and product.category in categories:
            categories[product.category]['your_products'] += 1
            categories[product.category]['your_avg_price'] += product.price_per_unit
    
    # Calculate user's average prices
    for category, stats in categories.items():
        if stats['your_products'] > 0:
            stats['your_avg_price'] = stats['your_avg_price'] / stats['your_products']
    
    # Get price trend data (simplified - in a real app, this would use historical data)
    # This is just a placeholder for demonstration
    price_trends = {
        'weekly_change': {
            'up': [],
            'down': [],
            'stable': list(categories.keys())
        },
        'monthly_change': {
            'up': [],
            'down': [],
            'stable': list(categories.keys())
        }
    }
    
    # Prepare the response
    analytics = {
        'market_overview': {
            'total_products': len(all_products),
            'your_products': len(user_products),
            'categories': list(categories.keys())
        },
        'category_analysis': categories,
        'price_trends': price_trends,
        'last_updated': datetime.utcnow().isoformat()
    }
    
    return jsonify(analytics)

@analytics_bp.route('/save-analysis', methods=['POST'])
@jwt_required()
def save_analysis():
    """Save an analysis result"""
    user_id = get_jwt_identity()
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        # Create a new analysis record
        analysis = Analysis(
            name=data.get('name', 'Untitled Analysis'),
            description=data.get('description', ''),
            analysis_type=data.get('analysis_type', 'custom'),
            parameters=json.dumps(data.get('parameters', {})),
            results=json.dumps(data.get('results', {})),
            entity_type=data.get('entity_type'),
            entity_id=data.get('entity_id'),
            created_by=user_id
        )
        
        db.session.add(analysis)
        db.session.commit()
        
        return jsonify({
            'message': 'Analysis saved successfully',
            'analysis_id': analysis.id
        }), 201
    
    except Exception as e:
        db.session.rollback()
        print(f"Error saving analysis: {str(e)}")
        return jsonify({'error': 'Failed to save analysis'}), 500

@analytics_bp.route('/analyses', methods=['GET'])
@jwt_required()
def get_analyses():
    """Get all analyses for the current user"""
    user_id = get_jwt_identity()
    
    analyses = Analysis.query.filter_by(created_by=user_id).order_by(Analysis.created_at.desc()).all()
    
    return jsonify({
        'analyses': [
            {
                'id': analysis.id,
                'name': analysis.name,
                'description': analysis.description,
                'analysis_type': analysis.analysis_type,
                'entity_type': analysis.entity_type,
                'entity_id': analysis.entity_id,
                'created_at': analysis.created_at.isoformat()
            }
            for analysis in analyses
        ],
        'count': len(analyses)
    })

@analytics_bp.route('/analyses/<int:analysis_id>', methods=['GET'])
@jwt_required()
def get_analysis(analysis_id):
    """Get a specific analysis by ID"""
    user_id = get_jwt_identity()
    
    analysis = Analysis.query.get_or_404(analysis_id)
    
    # Ensure the analysis belongs to the current user
    if analysis.created_by != user_id:
        return jsonify({'error': 'Analysis not found'}), 404
    
    return jsonify({
        'id': analysis.id,
        'name': analysis.name,
        'description': analysis.description,
        'analysis_type': analysis.analysis_type,
        'parameters': json.loads(analysis.parameters) if analysis.parameters else {},
        'results': json.loads(analysis.results) if analysis.results else {},
        'entity_type': analysis.entity_type,
        'entity_id': analysis.entity_id,
        'created_at': analysis.created_at.isoformat(),
        'updated_at': analysis.updated_at.isoformat()
    })