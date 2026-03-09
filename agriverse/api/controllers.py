"""
Agriverse Platform - API Controllers
"""
import json
import uuid
import os
from datetime import datetime
from flask import current_app, jsonify
from sqlalchemy import text
from shapely.geometry import Point, Polygon
from agriverse.models.base import Dataset, Analysis, User, ApiSubscription
from agriverse.models.agriculture import Farm, Field, Crop, SoilData, WeatherData, AgriculturalProduct
from app import db

class DatasetController:
    """Controller for dataset operations"""
    
    @staticmethod
    def list_datasets(public_only=True, owner_id=None):
        """Get a list of datasets"""
        query = Dataset.query
        
        if public_only:
            query = query.filter_by(public=True)
        
        if owner_id:
            query = query.filter_by(owner_id=owner_id)
            
        return query.all()
    
    @staticmethod
    def get_dataset(dataset_id, owner_id=None):
        """Get a dataset by ID"""
        query = Dataset.query.filter_by(id=dataset_id)
        
        if owner_id:
            query = query.filter_by(owner_id=owner_id)
            
        return query.first()
    
    @staticmethod
    def create_dataset(data, owner_id):
        """Create a new dataset"""
        dataset = Dataset(
            name=data['name'],
            description=data.get('description', ''),
            dataset_type=data['dataset_type'],
            source=data.get('source'),
            format=data.get('format'),
            crs=data.get('crs'),
            resolution=data.get('resolution'),
            time_period=data.get('time_period'),
            metadata_json=json.dumps(data.get('metadata', {})),
            storage_path=data.get('storage_path'),
            public=data.get('public', False),
            owner_id=owner_id
        )
        
        db.session.add(dataset)
        db.session.commit()
        
        return dataset
    
    @staticmethod
    def update_dataset(dataset_id, data, owner_id):
        """Update an existing dataset"""
        dataset = Dataset.query.filter_by(id=dataset_id, owner_id=owner_id).first()
        
        if not dataset:
            return None
        
        if 'name' in data:
            dataset.name = data['name']
        if 'description' in data:
            dataset.description = data['description']
        if 'dataset_type' in data:
            dataset.dataset_type = data['dataset_type']
        if 'source' in data:
            dataset.source = data['source']
        if 'format' in data:
            dataset.format = data['format']
        if 'crs' in data:
            dataset.crs = data['crs']
        if 'resolution' in data:
            dataset.resolution = data['resolution']
        if 'time_period' in data:
            dataset.time_period = data['time_period']
        if 'metadata' in data:
            dataset.metadata_json = json.dumps(data['metadata'])
        if 'storage_path' in data:
            dataset.storage_path = data['storage_path']
        if 'public' in data:
            dataset.public = data['public']
        
        dataset.updated_at = datetime.utcnow()
        db.session.commit()
        
        return dataset
    
    @staticmethod
    def delete_dataset(dataset_id, owner_id):
        """Delete a dataset"""
        dataset = Dataset.query.filter_by(id=dataset_id, owner_id=owner_id).first()
        
        if not dataset:
            return False
        
        db.session.delete(dataset)
        db.session.commit()
        
        return True


class FarmController:
    """Controller for farm operations"""
    
    @staticmethod
    def list_farms(owner_id):
        """Get a list of farms for an owner"""
        return Farm.query.filter_by(owner_id=owner_id).all()
    
    @staticmethod
    def get_farm(farm_id, owner_id):
        """Get a farm by ID"""
        return Farm.query.filter_by(id=farm_id, owner_id=owner_id).first()
    
    @staticmethod
    def create_farm(data, owner_id):
        """Create a new farm"""
        farm = Farm(
            name=data['name'],
            description=data.get('description', ''),
            address=data.get('address'),
            country=data.get('country'),
            region=data.get('region'),
            area_hectares=data.get('area_hectares'),
            owner_id=owner_id
        )
        
        # Handle geospatial data if provided
        if 'location' in data and isinstance(data['location'], dict):
            lat = data['location'].get('latitude')
            lon = data['location'].get('longitude')
            if lat is not None and lon is not None:
                point_wkt = f'POINT({lon} {lat})'
                farm.location = point_wkt
        
        if 'boundary' in data and isinstance(data['boundary'], list):
            # Expecting a list of [lon, lat] coordinates
            coords = data['boundary']
            if coords and len(coords) >= 3:
                # Close the polygon if not already closed
                if coords[0] != coords[-1]:
                    coords.append(coords[0])
                
                boundary_wkt = f'POLYGON(({" ".join([f"{c[0]} {c[1]}" for c in coords])}))'
                farm.boundary = boundary_wkt
        
        db.session.add(farm)
        db.session.commit()
        
        return farm
    
    @staticmethod
    def update_farm(farm_id, data, owner_id):
        """Update an existing farm"""
        farm = Farm.query.filter_by(id=farm_id, owner_id=owner_id).first()
        
        if not farm:
            return None
        
        if 'name' in data:
            farm.name = data['name']
        if 'description' in data:
            farm.description = data['description']
        if 'address' in data:
            farm.address = data['address']
        if 'country' in data:
            farm.country = data['country']
        if 'region' in data:
            farm.region = data['region']
        if 'area_hectares' in data:
            farm.area_hectares = data['area_hectares']
        
        # Handle geospatial data if provided
        if 'location' in data and isinstance(data['location'], dict):
            lat = data['location'].get('latitude')
            lon = data['location'].get('longitude')
            if lat is not None and lon is not None:
                point_wkt = f'POINT({lon} {lat})'
                farm.location = point_wkt
        
        if 'boundary' in data and isinstance(data['boundary'], list):
            # Expecting a list of [lon, lat] coordinates
            coords = data['boundary']
            if coords and len(coords) >= 3:
                # Close the polygon if not already closed
                if coords[0] != coords[-1]:
                    coords.append(coords[0])
                
                boundary_wkt = f'POLYGON(({" ".join([f"{c[0]} {c[1]}" for c in coords])}))'
                farm.boundary = boundary_wkt
        
        farm.updated_at = datetime.utcnow()
        db.session.commit()
        
        return farm
    
    @staticmethod
    def delete_farm(farm_id, owner_id):
        """Delete a farm"""
        farm = Farm.query.filter_by(id=farm_id, owner_id=owner_id).first()
        
        if not farm:
            return False
        
        db.session.delete(farm)
        db.session.commit()
        
        return True


class FieldController:
    """Controller for field operations"""
    
    @staticmethod
    def list_fields(farm_id, owner_id=None):
        """Get a list of fields for a farm"""
        query = Field.query.filter_by(farm_id=farm_id)
        
        if owner_id:
            query = query.join(Farm).filter(Farm.owner_id == owner_id)
            
        return query.all()
    
    @staticmethod
    def get_field(field_id, owner_id=None):
        """Get a field by ID"""
        query = Field.query.filter_by(id=field_id)
        
        if owner_id:
            query = query.join(Farm).filter(Farm.owner_id == owner_id)
            
        return query.first()
    
    @staticmethod
    def create_field(data, farm_id, owner_id=None):
        """Create a new field"""
        # Verify farm ownership if owner_id provided
        if owner_id:
            farm = Farm.query.filter_by(id=farm_id, owner_id=owner_id).first()
            if not farm:
                return None
        
        field = Field(
            name=data['name'],
            field_type=data.get('field_type'),
            area_hectares=data.get('area_hectares'),
            soil_type=data.get('soil_type'),
            irrigation_type=data.get('irrigation_type'),
            farm_id=farm_id
        )
        
        # Handle geospatial data if provided
        if 'boundary' in data and isinstance(data['boundary'], list):
            # Expecting a list of [lon, lat] coordinates
            coords = data['boundary']
            if coords and len(coords) >= 3:
                # Close the polygon if not already closed
                if coords[0] != coords[-1]:
                    coords.append(coords[0])
                
                boundary_wkt = f'POLYGON(({" ".join([f"{c[0]} {c[1]}" for c in coords])}))'
                field.boundary = boundary_wkt
        
        db.session.add(field)
        db.session.commit()
        
        return field
    
    @staticmethod
    def add_crop_to_field(field_id, crop_data, owner_id=None):
        """Add a crop to a field"""
        # Get the field
        field = FieldController.get_field(field_id, owner_id)
        
        if not field:
            return None
        
        # Create or find the crop
        crop = None
        if 'id' in crop_data:
            crop = Crop.query.get(crop_data['id'])
        
        if not crop:
            crop = Crop(
                name=crop_data['name'],
                scientific_name=crop_data.get('scientific_name'),
                crop_type=crop_data.get('crop_type'),
                variety=crop_data.get('variety'),
                planting_date=datetime.fromisoformat(crop_data['planting_date']) if 'planting_date' in crop_data else None,
                harvest_date=datetime.fromisoformat(crop_data['harvest_date']) if 'harvest_date' in crop_data else None,
                growth_stage=crop_data.get('growth_stage'),
                expected_yield=crop_data.get('expected_yield'),
                notes=crop_data.get('notes')
            )
            db.session.add(crop)
        
        # Associate crop with field
        field.crops.append(crop)
        db.session.commit()
        
        return crop


class ProductController:
    """Controller for agricultural product operations"""
    
    @staticmethod
    def list_products(available_only=True, seller_id=None, category=None):
        """Get a list of agricultural products"""
        query = AgriculturalProduct.query
        
        if available_only:
            query = query.filter_by(status="AVAILABLE")
        
        if seller_id:
            query = query.filter_by(seller_id=seller_id)
            
        if category:
            query = query.filter_by(category=category)
            
        return query.all()
    
    @staticmethod
    def get_product(product_id):
        """Get a product by ID"""
        return AgriculturalProduct.query.get(product_id)
    
    @staticmethod
    def create_product(data, seller_id, farm_id=None):
        """Create a new agricultural product"""
        product = AgriculturalProduct(
            name=data['name'],
            description=data.get('description', ''),
            category=data.get('category'),
            variety=data.get('variety'),
            quantity_available=data.get('quantity_available'),
            unit=data.get('unit', 'kg'),
            price_per_unit=data.get('price_per_unit'),
            currency=data.get('currency', 'USD'),
            organic=data.get('organic', False),
            certification=data.get('certification'),
            harvest_date=datetime.fromisoformat(data['harvest_date']) if 'harvest_date' in data else None,
            expiry_date=datetime.fromisoformat(data['expiry_date']) if 'expiry_date' in data else None,
            origin_farm_id=farm_id,
            seller_id=seller_id,
            status="AVAILABLE"
        )
        
        db.session.add(product)
        db.session.commit()
        
        return product
    
    @staticmethod
    def update_product(product_id, data, seller_id):
        """Update an existing product"""
        product = AgriculturalProduct.query.filter_by(id=product_id, seller_id=seller_id).first()
        
        if not product:
            return None
        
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
            product.harvest_date = datetime.fromisoformat(data['harvest_date'])
        if 'expiry_date' in data:
            product.expiry_date = datetime.fromisoformat(data['expiry_date'])
        if 'status' in data:
            product.status = data['status']
        
        product.updated_at = datetime.utcnow()
        db.session.commit()
        
        return product