"""
Agriverse Platform - API Routes
"""
import json
from datetime import datetime
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from agriverse.models.base import Dataset, Analysis, User
from agriverse.models.agriculture import Farm, Field, Crop, SoilData, WeatherData, AgriculturalProduct
from app import db

# Create blueprint
api_bp = Blueprint('api', __name__)

# --- Health Check Routes ---

@api_bp.route('/health', methods=['GET'])
def health_check():
    """API health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0'
    })

# --- Dataset Routes ---

@api_bp.route('/datasets', methods=['GET'])
def get_datasets():
    """Get all publicly available datasets"""
    datasets = Dataset.query.filter_by(public=True).all()
    return jsonify({
        'datasets': [dataset.to_dict() for dataset in datasets],
        'count': len(datasets)
    })

@api_bp.route('/datasets/<int:dataset_id>', methods=['GET'])
def get_dataset(dataset_id):
    """Get a specific dataset by ID"""
    dataset = Dataset.query.get_or_404(dataset_id)
    if not dataset.public:
        return jsonify({'error': 'Dataset not available'}), 403
    return jsonify(dataset.to_dict())

@api_bp.route('/datasets', methods=['POST'])
@jwt_required()
def create_dataset():
    """Create a new dataset"""
    user_id = get_jwt_identity()
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        dataset = Dataset(
            name=data['name'],
            description=data.get('description', ''),
            dataset_type=data['dataset_type'],
            source=data.get('source'),
            format=data.get('format'),
            crs=data.get('crs'),
            resolution=data.get('resolution'),
            time_period=data.get('time_period'),
            metadata=json.dumps(data.get('metadata', {})),
            storage_path=data.get('storage_path'),
            public=data.get('public', False),
            owner_id=user_id
        )
        
        db.session.add(dataset)
        db.session.commit()
        
        return jsonify({
            'message': 'Dataset created successfully',
            'dataset': dataset.to_dict()
        }), 201
    
    except KeyError as e:
        return jsonify({'error': f'Missing required field: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating dataset: {str(e)}")
        return jsonify({'error': 'Failed to create dataset'}), 500

# --- Farm Routes ---

@api_bp.route('/farms', methods=['GET'])
@jwt_required()
def get_farms():
    """Get all farms for the current user"""
    user_id = get_jwt_identity()
    farms = Farm.query.filter_by(owner_id=user_id).all()
    return jsonify({
        'farms': [farm.to_dict() for farm in farms],
        'count': len(farms)
    })

@api_bp.route('/farms/<int:farm_id>', methods=['GET'])
@jwt_required()
def get_farm(farm_id):
    """Get a specific farm by ID"""
    user_id = get_jwt_identity()
    farm = Farm.query.get_or_404(farm_id)
    
    # Ensure the farm belongs to the current user
    if farm.owner_id != user_id:
        return jsonify({'error': 'Farm not found'}), 404
        
    return jsonify(farm.to_dict())

@api_bp.route('/farms', methods=['POST'])
@jwt_required()
def create_farm():
    """Create a new farm"""
    user_id = get_jwt_identity()
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        farm = Farm(
            name=data['name'],
            description=data.get('description', ''),
            address=data.get('address'),
            country=data.get('country'),
            region=data.get('region'),
            area_hectares=data.get('area_hectares'),
            owner_id=user_id
        )
        
        db.session.add(farm)
        db.session.commit()
        
        return jsonify({
            'message': 'Farm created successfully',
            'farm': farm.to_dict()
        }), 201
    
    except KeyError as e:
        return jsonify({'error': f'Missing required field: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating farm: {str(e)}")
        return jsonify({'error': 'Failed to create farm'}), 500

# --- Field Routes ---

@api_bp.route('/farms/<int:farm_id>/fields', methods=['GET'])
@jwt_required()
def get_fields(farm_id):
    """Get all fields for a specific farm"""
    user_id = get_jwt_identity()
    farm = Farm.query.get_or_404(farm_id)
    
    # Ensure the farm belongs to the current user
    if farm.owner_id != user_id:
        return jsonify({'error': 'Farm not found'}), 404
    
    fields = Field.query.filter_by(farm_id=farm_id).all()
    return jsonify({
        'fields': [field.to_dict() for field in fields],
        'count': len(fields)
    })

@api_bp.route('/fields/<int:field_id>', methods=['GET'])
@jwt_required()
def get_field(field_id):
    """Get a specific field by ID"""
    user_id = get_jwt_identity()
    field = Field.query.get_or_404(field_id)
    
    # Ensure the field belongs to a farm owned by the current user
    if field.farm.owner_id != user_id:
        return jsonify({'error': 'Field not found'}), 404
        
    return jsonify(field.to_dict())

@api_bp.route('/farms/<int:farm_id>/fields', methods=['POST'])
@jwt_required()
def create_field(farm_id):
    """Create a new field for a farm"""
    user_id = get_jwt_identity()
    farm = Farm.query.get_or_404(farm_id)
    
    # Ensure the farm belongs to the current user
    if farm.owner_id != user_id:
        return jsonify({'error': 'Farm not found'}), 404
    
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        field = Field(
            name=data['name'],
            field_type=data.get('field_type'),
            boundary_coordinates=data.get('boundary_coordinates'),
            area_hectares=data.get('area_hectares'),
            soil_type=data.get('soil_type'),
            irrigation_type=data.get('irrigation_type'),
            farm_id=farm_id
        )
        
        db.session.add(field)
        db.session.commit()
        
        return jsonify({
            'message': 'Field created successfully',
            'field': field.to_dict()
        }), 201
    
    except KeyError as e:
        return jsonify({'error': f'Missing required field: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating field: {str(e)}")
        return jsonify({'error': 'Failed to create field'}), 500

@api_bp.route('/fields/<int:field_id>', methods=['PUT'])
@jwt_required()
def update_field(field_id):
    """Update a specific field"""
    user_id = get_jwt_identity()
    field = Field.query.get_or_404(field_id)
    
    # Ensure the field belongs to a farm owned by the current user
    if field.farm.owner_id != user_id:
        return jsonify({'error': 'Field not found'}), 404
    
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        # Update the field properties
        if 'name' in data:
            field.name = data['name']
        if 'field_type' in data:
            field.field_type = data['field_type']
        if 'boundary_coordinates' in data:
            field.boundary_coordinates = data['boundary_coordinates']
        if 'area_hectares' in data:
            field.area_hectares = data['area_hectares']
        if 'soil_type' in data:
            field.soil_type = data['soil_type']
        if 'irrigation_type' in data:
            field.irrigation_type = data['irrigation_type']
        
        field.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Field updated successfully',
            'field': field.to_dict()
        })
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error updating field: {str(e)}")
        return jsonify({'error': 'Failed to update field'}), 500

@api_bp.route('/fields/<int:field_id>', methods=['DELETE'])
@jwt_required()
def delete_field(field_id):
    """Delete a specific field"""
    user_id = get_jwt_identity()
    field = Field.query.get_or_404(field_id)
    
    # Ensure the field belongs to a farm owned by the current user
    if field.farm.owner_id != user_id:
        return jsonify({'error': 'Field not found'}), 404
    
    try:
        db.session.delete(field)
        db.session.commit()
        
        return jsonify({
            'message': 'Field deleted successfully'
        })
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting field: {str(e)}")
        return jsonify({'error': 'Failed to delete field'}), 500

# --- Crop Routes ---

@api_bp.route('/crops', methods=['GET'])
@jwt_required()
def get_crops():
    """Get all crops for the current user"""
    user_id = get_jwt_identity()
    # Find all fields for farms owned by the user
    farms = Farm.query.filter_by(owner_id=user_id).all()
    farm_ids = [farm.id for farm in farms]
    fields = Field.query.filter(Field.farm_id.in_(farm_ids)).all()
    
    # Get all crops associated with these fields
    all_crops = []
    for field in fields:
        all_crops.extend(field.crops)
    
    # Remove duplicates
    unique_crops = list({crop.id: crop for crop in all_crops}.values())
    
    return jsonify({
        'crops': [crop.to_dict() for crop in unique_crops],
        'count': len(unique_crops)
    })

@api_bp.route('/crops/<int:crop_id>', methods=['GET'])
@jwt_required()
def get_crop(crop_id):
    """Get a specific crop by ID"""
    user_id = get_jwt_identity()
    crop = Crop.query.get_or_404(crop_id)
    
    # Check if this crop is in any field owned by the user
    user_has_access = False
    for field in crop.fields:
        if field.farm.owner_id == user_id:
            user_has_access = True
            break
    
    if not user_has_access:
        return jsonify({'error': 'Crop not found'}), 404
    
    return jsonify(crop.to_dict())

@api_bp.route('/crops', methods=['POST'])
@jwt_required()
def create_crop():
    """Create a new crop and optionally associate it with fields"""
    user_id = get_jwt_identity()
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Verify field ownership if field_ids are provided
    field_ids = data.get('field_ids', [])
    if field_ids:
        for field_id in field_ids:
            field = Field.query.get(field_id)
            if not field or field.farm.owner_id != user_id:
                return jsonify({'error': f'Field with ID {field_id} not found or not owned by user'}), 404
    
    try:
        crop = Crop(
            name=data['name'],
            scientific_name=data.get('scientific_name'),
            crop_type=data.get('crop_type'),
            variety=data.get('variety'),
            planting_date=datetime.fromisoformat(data['planting_date']) if 'planting_date' in data else None,
            harvest_date=datetime.fromisoformat(data['harvest_date']) if 'harvest_date' in data else None,
            growth_stage=data.get('growth_stage'),
            expected_yield=data.get('expected_yield'),
            actual_yield=data.get('actual_yield'),
            notes=data.get('notes')
        )
        
        db.session.add(crop)
        
        # Associate with fields if field_ids are provided
        if field_ids:
            for field_id in field_ids:
                field = Field.query.get(field_id)
                crop.fields.append(field)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Crop created successfully',
            'crop': crop.to_dict()
        }), 201
    
    except KeyError as e:
        return jsonify({'error': f'Missing required field: {str(e)}'}), 400
    except ValueError as e:
        return jsonify({'error': f'Invalid date format: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating crop: {str(e)}")
        return jsonify({'error': 'Failed to create crop'}), 500

@api_bp.route('/crops/<int:crop_id>', methods=['PUT'])
@jwt_required()
def update_crop(crop_id):
    """Update a specific crop"""
    user_id = get_jwt_identity()
    crop = Crop.query.get_or_404(crop_id)
    
    # Check if this crop is in any field owned by the user
    user_has_access = False
    for field in crop.fields:
        if field.farm.owner_id == user_id:
            user_has_access = True
            break
    
    if not user_has_access:
        return jsonify({'error': 'Crop not found'}), 404
    
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        # Update crop properties
        if 'name' in data:
            crop.name = data['name']
        if 'scientific_name' in data:
            crop.scientific_name = data['scientific_name']
        if 'crop_type' in data:
            crop.crop_type = data['crop_type']
        if 'variety' in data:
            crop.variety = data['variety']
        if 'planting_date' in data:
            crop.planting_date = datetime.fromisoformat(data['planting_date']) if data['planting_date'] else None
        if 'harvest_date' in data:
            crop.harvest_date = datetime.fromisoformat(data['harvest_date']) if data['harvest_date'] else None
        if 'growth_stage' in data:
            crop.growth_stage = data['growth_stage']
        if 'expected_yield' in data:
            crop.expected_yield = data['expected_yield']
        if 'actual_yield' in data:
            crop.actual_yield = data['actual_yield']
        if 'notes' in data:
            crop.notes = data['notes']
        
        # Update field associations if field_ids are provided
        if 'field_ids' in data:
            # Verify field ownership
            field_ids = data['field_ids']
            for field_id in field_ids:
                field = Field.query.get(field_id)
                if not field or field.farm.owner_id != user_id:
                    return jsonify({'error': f'Field with ID {field_id} not found or not owned by user'}), 404
            
            # Clear existing fields and add the new ones
            crop.fields = []
            for field_id in field_ids:
                field = Field.query.get(field_id)
                crop.fields.append(field)
        
        crop.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Crop updated successfully',
            'crop': crop.to_dict()
        })
    
    except ValueError as e:
        return jsonify({'error': f'Invalid date format: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error updating crop: {str(e)}")
        return jsonify({'error': 'Failed to update crop'}), 500

@api_bp.route('/crops/<int:crop_id>', methods=['DELETE'])
@jwt_required()
def delete_crop(crop_id):
    """Delete a specific crop"""
    user_id = get_jwt_identity()
    crop = Crop.query.get_or_404(crop_id)
    
    # Check if this crop is in any field owned by the user
    user_has_access = False
    for field in crop.fields:
        if field.farm.owner_id == user_id:
            user_has_access = True
            break
    
    if not user_has_access:
        return jsonify({'error': 'Crop not found'}), 404
    
    try:
        db.session.delete(crop)
        db.session.commit()
        
        return jsonify({
            'message': 'Crop deleted successfully'
        })
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting crop: {str(e)}")
        return jsonify({'error': 'Failed to delete crop'}), 500

# --- Agricultural Product Routes ---

@api_bp.route('/products', methods=['GET'])
def get_products():
    """Get all available agricultural products"""
    products = AgriculturalProduct.query.filter_by(status="AVAILABLE").all()
    return jsonify({
        'products': [product.to_dict() for product in products],
        'count': len(products)
    })

@api_bp.route('/products/<int:product_id>', methods=['GET'])
def get_product(product_id):
    """Get a specific product by ID"""
    product = AgriculturalProduct.query.get_or_404(product_id)
    if product.status != "AVAILABLE":
        return jsonify({'error': 'Product not available'}), 404
    return jsonify(product.to_dict())

@api_bp.route('/my-products', methods=['GET'])
@jwt_required()
def get_user_products():
    """Get all products listed by the current user"""
    user_id = get_jwt_identity()
    products = AgriculturalProduct.query.filter_by(seller_id=user_id).all()
    return jsonify({
        'products': [product.to_dict() for product in products],
        'count': len(products)
    })

@api_bp.route('/products', methods=['POST'])
@jwt_required()
def create_product():
    """Create a new agricultural product listing"""
    user_id = get_jwt_identity()
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Verify farm ownership if origin_farm_id is provided
    origin_farm_id = data.get('origin_farm_id')
    if origin_farm_id:
        farm = Farm.query.get(origin_farm_id)
        if not farm or farm.owner_id != user_id:
            return jsonify({'error': 'Farm not found or not owned by user'}), 404
    
    try:
        product = AgriculturalProduct(
            name=data['name'],
            description=data.get('description', ''),
            category=data.get('category'),
            variety=data.get('variety'),
            quantity_available=data.get('quantity_available', 0),
            unit=data.get('unit', 'kg'),
            price_per_unit=data.get('price_per_unit'),
            currency=data.get('currency', 'USD'),
            organic=data.get('organic', False),
            certification=data.get('certification'),
            harvest_date=datetime.fromisoformat(data['harvest_date']) if 'harvest_date' in data else None,
            expiry_date=datetime.fromisoformat(data['expiry_date']) if 'expiry_date' in data else None,
            origin_farm_id=origin_farm_id,
            seller_id=user_id,
            status=data.get('status', 'AVAILABLE')
        )
        
        db.session.add(product)
        db.session.commit()
        
        return jsonify({
            'message': 'Product created successfully',
            'product': product.to_dict()
        }), 201
    
    except KeyError as e:
        return jsonify({'error': f'Missing required field: {str(e)}'}), 400
    except ValueError as e:
        return jsonify({'error': f'Invalid date format: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating product: {str(e)}")
        return jsonify({'error': 'Failed to create product'}), 500

@api_bp.route('/products/<int:product_id>', methods=['PUT'])
@jwt_required()
def update_product(product_id):
    """Update a specific product"""
    user_id = get_jwt_identity()
    product = AgriculturalProduct.query.get_or_404(product_id)
    
    # Ensure the product belongs to the current user
    if product.seller_id != user_id:
        return jsonify({'error': 'Product not found'}), 404
    
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Verify farm ownership if origin_farm_id is provided
    if 'origin_farm_id' in data:
        origin_farm_id = data['origin_farm_id']
        if origin_farm_id:
            farm = Farm.query.get(origin_farm_id)
            if not farm or farm.owner_id != user_id:
                return jsonify({'error': 'Farm not found or not owned by user'}), 404
    
    try:
        # Update product properties
        if 'name' in data:
            product.name = data['name']
        if 'description' in data:
            product.description = data['description']
        if 'category' in data:
            product.category = data['category']
        if 'variety' in data:
            product.variety = data['variety']
        if 'quantity_available' in data:
            product.quantity_available = data['quantity_available']
        if 'unit' in data:
            product.unit = data['unit']
        if 'price_per_unit' in data:
            product.price_per_unit = data['price_per_unit']
        if 'currency' in data:
            product.currency = data['currency']
        if 'organic' in data:
            product.organic = data['organic']
        if 'certification' in data:
            product.certification = data['certification']
        if 'harvest_date' in data:
            product.harvest_date = datetime.fromisoformat(data['harvest_date']) if data['harvest_date'] else None
        if 'expiry_date' in data:
            product.expiry_date = datetime.fromisoformat(data['expiry_date']) if data['expiry_date'] else None
        if 'origin_farm_id' in data:
            product.origin_farm_id = data['origin_farm_id']
        if 'status' in data:
            product.status = data['status']
        
        product.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Product updated successfully',
            'product': product.to_dict()
        })
    
    except ValueError as e:
        return jsonify({'error': f'Invalid date format: {str(e)}'}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error updating product: {str(e)}")
        return jsonify({'error': 'Failed to update product'}), 500

@api_bp.route('/products/<int:product_id>', methods=['DELETE'])
@jwt_required()
def delete_product(product_id):
    """Delete a specific product"""
    user_id = get_jwt_identity()
    product = AgriculturalProduct.query.get_or_404(product_id)
    
    # Ensure the product belongs to the current user
    if product.seller_id != user_id:
        return jsonify({'error': 'Product not found'}), 404
    
    try:
        db.session.delete(product)
        db.session.commit()
        
        return jsonify({
            'message': 'Product deleted successfully'
        })
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting product: {str(e)}")
        return jsonify({'error': 'Failed to delete product'}), 500

# --- User Routes ---

@api_bp.route('/user/profile', methods=['GET'])
@jwt_required()
def get_user_profile():
    """Get profile information for the current user"""
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    return jsonify(user.to_dict(include_private=True))

@api_bp.route('/user/profile', methods=['PUT'])
@jwt_required()
def update_user_profile():
    """Update profile information for the current user"""
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        # Update fields that can be changed by the user
        if 'full_name' in data:
            user.full_name = data['full_name']
        if 'organization' in data:
            user.organization = data['organization']
        
        db.session.commit()
        
        return jsonify({
            'message': 'Profile updated successfully',
            'user': user.to_dict(include_private=True)
        })
    
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error updating profile: {str(e)}")
        return jsonify({'error': 'Failed to update profile'}), 500