"""
Agriverse Platform - Visualization Routes
"""
import json
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from agriverse.models.base import User, Analysis
from agriverse.models.agriculture import Farm, Field, Crop, SoilData, WeatherData, AgriculturalProduct
from agriverse.analytics.visualization import (
    generate_time_series_chart,
    generate_bar_chart,
    generate_pie_chart,
    generate_scatter_plot,
    generate_heatmap,
    generate_soil_radar_chart,
    format_for_d3
)
from app import db

# Create blueprint
viz_bp = Blueprint('viz', __name__)

@viz_bp.route('/field-soil-chart/<int:field_id>', methods=['GET'])
@jwt_required()
def get_field_soil_chart(field_id):
    """Generate a soil data chart for a specific field"""
    user_id = get_jwt_identity()
    field = Field.query.get_or_404(field_id)
    
    # Ensure the field belongs to a farm owned by the current user
    if field.farm.owner_id != user_id:
        return jsonify({'error': 'Field not found'}), 404
    
    # Get soil data for the field
    soil_data = SoilData.query.filter_by(field_id=field_id).order_by(SoilData.timestamp).all()
    
    if not soil_data:
        return jsonify({'error': 'No soil data available for this field'}), 404
    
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
    
    # Get chart type from query parameters
    chart_type = request.args.get('type', 'time_series')
    
    if chart_type == 'time_series':
        # Generate a time series chart for a specific metric or all metrics
        metric = request.args.get('metric')
        
        if metric and metric in soil_time_series:
            # Generate chart for a single metric
            chart_data = {
                'timestamps': soil_time_series['timestamps'],
                metric: soil_time_series[metric]
            }
            
            chart_img = generate_time_series_chart(
                chart_data,
                f'{metric.capitalize()} Over Time for {field.name}',
                metric.capitalize()
            )
        else:
            # Generate chart for all metrics
            chart_img = generate_time_series_chart(
                soil_time_series,
                f'Soil Metrics Over Time for {field.name}',
                'Value'
            )
    
    elif chart_type == 'radar':
        # Generate a radar chart for the latest soil data
        chart_img = generate_soil_radar_chart(soil_time_series, field.name)
    
    elif chart_type == 'd3':
        # Format data for D3.js
        return jsonify({
            'data': format_for_d3(soil_time_series, 'time_series'),
            'field': field.to_dict()
        })
    
    else:
        return jsonify({'error': f'Unsupported chart type: {chart_type}'}), 400
    
    if not chart_img:
        return jsonify({'error': 'Failed to generate chart'}), 500
    
    # Return the chart image
    return jsonify({
        'chart': chart_img,
        'field': field.to_dict(),
        'chart_type': chart_type,
        'generated_at': datetime.utcnow().isoformat()
    })

@viz_bp.route('/farm-weather-chart/<int:farm_id>', methods=['GET'])
@jwt_required()
def get_farm_weather_chart(farm_id):
    """Generate a weather data chart for a specific farm"""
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
    
    if not weather_data:
        return jsonify({'error': 'No weather data available for this farm in the specified time range'}), 404
    
    # Process weather data into time series
    weather_time_series = {
        'timestamps': [],
        'temperature': [],
        'humidity': [],
        'precipitation': [],
        'wind_speed': []
    }
    
    for data_point in weather_data:
        weather_time_series['timestamps'].append(data_point.timestamp.isoformat())
        weather_time_series['temperature'].append(data_point.temperature)
        weather_time_series['humidity'].append(data_point.humidity)
        weather_time_series['precipitation'].append(data_point.precipitation)
        weather_time_series['wind_speed'].append(data_point.wind_speed)
    
    # Get chart type from query parameters
    chart_type = request.args.get('type', 'time_series')
    metric = request.args.get('metric')
    
    if chart_type == 'time_series':
        if metric and metric in weather_time_series:
            # Generate chart for a single metric
            chart_data = {
                'timestamps': weather_time_series['timestamps'],
                metric: weather_time_series[metric]
            }
            
            y_label = metric.capitalize()
            if metric == 'temperature':
                y_label += ' (°C)'
            elif metric == 'humidity':
                y_label += ' (%)'
            elif metric == 'precipitation':
                y_label += ' (mm)'
            elif metric == 'wind_speed':
                y_label += ' (km/h)'
            
            chart_img = generate_time_series_chart(
                chart_data,
                f'{metric.capitalize()} Over Time for {farm.name}',
                y_label
            )
        else:
            # Generate chart for all metrics
            chart_img = generate_time_series_chart(
                weather_time_series,
                f'Weather Metrics Over Time for {farm.name}',
                'Value'
            )
    
    elif chart_type == 'bar' and metric == 'precipitation':
        # Generate a bar chart for precipitation by day
        daily_precip = {}
        
        for data_point in weather_data:
            day = data_point.timestamp.date().isoformat()
            if day not in daily_precip:
                daily_precip[day] = 0
            daily_precip[day] += data_point.precipitation if data_point.precipitation else 0
        
        days = list(daily_precip.keys())
        values = list(daily_precip.values())
        
        chart_img = generate_bar_chart(
            days,
            values,
            f'Daily Precipitation for {farm.name}',
            'Date',
            'Precipitation (mm)'
        )
    
    elif chart_type == 'd3':
        # Format data for D3.js
        return jsonify({
            'data': format_for_d3(weather_time_series, 'time_series'),
            'farm': farm.to_dict(),
            'time_range': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat(),
                'days': days
            }
        })
    
    else:
        return jsonify({'error': f'Unsupported chart type or metric: {chart_type}, {metric}'}), 400
    
    if not chart_img:
        return jsonify({'error': 'Failed to generate chart'}), 500
    
    # Return the chart image
    return jsonify({
        'chart': chart_img,
        'farm': farm.to_dict(),
        'chart_type': chart_type,
        'metric': metric,
        'time_range': {
            'start': start_date.isoformat(),
            'end': end_date.isoformat(),
            'days': days
        },
        'generated_at': datetime.utcnow().isoformat()
    })

@viz_bp.route('/crop-yield-chart', methods=['GET'])
@jwt_required()
def get_crop_yield_chart():
    """Generate a chart comparing expected vs. actual crop yields"""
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
    
    # Filter crops that have both expected and actual yield data
    crops_with_yields = [crop for crop in all_crops if crop.expected_yield is not None and crop.actual_yield is not None]
    
    if not crops_with_yields:
        return jsonify({'error': 'No crops with both expected and actual yield data available'}), 404
    
    # Get chart type from query parameters
    chart_type = request.args.get('type', 'bar')
    
    if chart_type == 'bar':
        # Group by crop type
        crop_types = {}
        
        for crop in crops_with_yields:
            if crop.crop_type not in crop_types:
                crop_types[crop.crop_type] = {
                    'expected': [],
                    'actual': []
                }
            
            crop_types[crop.crop_type]['expected'].append(crop.expected_yield)
            crop_types[crop.crop_type]['actual'].append(crop.actual_yield)
        
        # Calculate averages
        categories = []
        expected_values = []
        actual_values = []
        
        for crop_type, yields in crop_types.items():
            categories.append(crop_type)
            expected_values.append(sum(yields['expected']) / len(yields['expected']))
            actual_values.append(sum(yields['actual']) / len(yields['actual']))
        
        # Choose which values to display
        display_type = request.args.get('display', 'both')
        
        if display_type == 'expected':
            chart_img = generate_bar_chart(
                categories,
                expected_values,
                'Average Expected Yield by Crop Type',
                'Crop Type',
                'Expected Yield'
            )
        elif display_type == 'actual':
            chart_img = generate_bar_chart(
                categories,
                actual_values,
                'Average Actual Yield by Crop Type',
                'Crop Type',
                'Actual Yield'
            )
        else:  # both
            # For 'both', we need to create a grouped bar chart
            # This is more complex, so we'll return data for D3.js instead
            yield_data = []
            
            for i, category in enumerate(categories):
                yield_data.append({
                    'category': category,
                    'expected': expected_values[i],
                    'actual': actual_values[i]
                })
            
            return jsonify({
                'data': yield_data,
                'chart_type': 'grouped_bar',
                'generated_at': datetime.utcnow().isoformat()
            })
    
    elif chart_type == 'scatter':
        # Create a scatter plot of expected vs. actual yield
        expected_yields = [crop.expected_yield for crop in crops_with_yields]
        actual_yields = [crop.actual_yield for crop in crops_with_yields]
        labels = [crop.name for crop in crops_with_yields]
        
        chart_img = generate_scatter_plot(
            expected_yields,
            actual_yields,
            'Expected vs. Actual Crop Yields',
            'Expected Yield',
            'Actual Yield',
            labels=labels
        )
    
    elif chart_type == 'pie':
        # Show the distribution of crops by type
        crop_type_counts = {}
        
        for crop in crops_with_yields:
            if crop.crop_type:
                crop_type_counts[crop.crop_type] = crop_type_counts.get(crop.crop_type, 0) + 1
        
        labels = list(crop_type_counts.keys())
        sizes = list(crop_type_counts.values())
        
        chart_img = generate_pie_chart(
            labels,
            sizes,
            'Distribution of Crops by Type'
        )
    
    else:
        return jsonify({'error': f'Unsupported chart type: {chart_type}'}), 400
    
    if not chart_img:
        return jsonify({'error': 'Failed to generate chart'}), 500
    
    # Return the chart image
    return jsonify({
        'chart': chart_img,
        'chart_type': chart_type,
        'generated_at': datetime.utcnow().isoformat()
    })

@viz_bp.route('/market-price-chart', methods=['GET'])
@jwt_required()
def get_market_price_chart():
    """Generate a chart of market prices for agricultural products"""
    user_id = get_jwt_identity()
    
    # Get products listed by the current user
    user_products = AgriculturalProduct.query.filter_by(seller_id=user_id).all()
    
    # Get all available products for market comparison
    all_products = AgriculturalProduct.query.filter_by(status="AVAILABLE").all()
    
    if not all_products:
        return jsonify({'error': 'No products available for market analysis'}), 404
    
    # Group products by category
    categories = {}
    
    for product in all_products:
        if product.category:
            if product.category not in categories:
                categories[product.category] = {
                    'all_prices': [],
                    'user_prices': []
                }
            
            # Add to all prices
            categories[product.category]['all_prices'].append(product.price_per_unit)
            
            # Add to user prices if applicable
            if product.seller_id == user_id:
                categories[product.category]['user_prices'].append(product.price_per_unit)
    
    # Calculate average prices
    category_names = []
    all_avg_prices = []
    user_avg_prices = []
    
    for category, prices in categories.items():
        if len(prices['all_prices']) > 0:
            category_names.append(category)
            all_avg_prices.append(sum(prices['all_prices']) / len(prices['all_prices']))
            
            if len(prices['user_prices']) > 0:
                user_avg_prices.append(sum(prices['user_prices']) / len(prices['user_prices']))
            else:
                user_avg_prices.append(0)
    
    # Get chart type from query parameters
    chart_type = request.args.get('type', 'bar')
    
    if chart_type == 'bar':
        # Choose which values to display
        display_type = request.args.get('display', 'compare')
        
        if display_type == 'market':
            chart_img = generate_bar_chart(
                category_names,
                all_avg_prices,
                'Average Market Prices by Category',
                'Product Category',
                'Average Price'
            )
        elif display_type == 'user':
            # Filter out categories where user doesn't have products
            user_categories = []
            user_prices = []
            
            for i, category in enumerate(category_names):
                if user_avg_prices[i] > 0:
                    user_categories.append(category)
                    user_prices.append(user_avg_prices[i])
            
            if not user_categories:
                return jsonify({'error': 'No products listed by current user'}), 404
            
            chart_img = generate_bar_chart(
                user_categories,
                user_prices,
                'Your Average Prices by Category',
                'Product Category',
                'Average Price'
            )
        else:  # compare
            # For 'compare', we need to create a grouped bar chart
            # This is more complex, so we'll return data for D3.js instead
            price_data = []
            
            for i, category in enumerate(category_names):
                price_data.append({
                    'category': category,
                    'market_avg': all_avg_prices[i],
                    'your_avg': user_avg_prices[i] if user_avg_prices[i] > 0 else None
                })
            
            return jsonify({
                'data': price_data,
                'chart_type': 'grouped_bar',
                'generated_at': datetime.utcnow().isoformat()
            })
    
    elif chart_type == 'scatter':
        # Create a scatter plot showing price vs. quantity
        prices = [product.price_per_unit for product in all_products]
        quantities = [product.quantity_available for product in all_products]
        labels = [product.name for product in all_products]
        # Mark user's products with different color/size
        is_user_product = [product.seller_id == user_id for product in all_products]
        
        # For a scatter plot, we'll return data for D3.js instead
        scatter_data = []
        
        for i, product in enumerate(all_products):
            scatter_data.append({
                'name': product.name,
                'price': product.price_per_unit,
                'quantity': product.quantity_available,
                'category': product.category,
                'is_yours': product.seller_id == user_id
            })
        
        return jsonify({
            'data': scatter_data,
            'chart_type': 'scatter',
            'generated_at': datetime.utcnow().isoformat()
        })
    
    else:
        return jsonify({'error': f'Unsupported chart type: {chart_type}'}), 400
    
    if not chart_img:
        return jsonify({'error': 'Failed to generate chart'}), 500
    
    # Return the chart image
    return jsonify({
        'chart': chart_img,
        'chart_type': chart_type,
        'generated_at': datetime.utcnow().isoformat()
    })