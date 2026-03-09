"""
Agriverse Platform - Qnnex Integration Utilities
"""
import json
import uuid
import base64
import hashlib
import hmac
import logging
from datetime import datetime
from flask import current_app, request

logger = logging.getLogger(__name__)

def verify_qnnex_signature(request, signing_key=None):
    """
    Verify the signature of incoming Qnnex requests
    
    In production, you would:
    1. Extract the signature from request headers
    2. Get the signing key for the sender from your database
    3. Verify the signature against the request body
    
    For development, we're simplifying this verification process
    """
    # For development, just log the verification request
    logger.info("Signature verification requested for incoming Qnnex message")
    
    # In a production environment, do proper signature verification
    # signature = request.headers.get('X-Qnnex-Signature')
    # if not signature:
    #     return False
    
    # # Get raw request body
    # request_body = request.get_data().decode('utf-8')
    
    # # Verify signature
    # expected_signature = hmac.new(
    #     signing_key.encode('utf-8'),
    #     request_body.encode('utf-8'),
    #     hashlib.sha256
    # ).hexdigest()
    
    # return hmac.compare_digest(signature, expected_signature)
    
    return True  # For development purposes

def sign_response(response_data, private_key=None):
    """
    Sign outgoing Qnnex responses
    
    In production, you would:
    1. Convert the response to a string
    2. Sign it with your private key
    3. Attach the signature to the response
    
    For development, we're simplifying this signing process
    """
    # For development, just log the signing request
    logger.info("Signing requested for outgoing Qnnex message")
    
    # In a production environment, do proper response signing
    # response_json = json.dumps(response_data, separators=(',', ':'))
    # signature = hmac.new(
    #     private_key.encode('utf-8'),
    #     response_json.encode('utf-8'),
    #     hashlib.sha256
    # ).hexdigest()
    
    # return signature
    
    return "sample_signature"  # For development purposes

def transform_to_qnnex_format(data, entity_type):
    """
    Transform Agriverse data to Qnnex protocol format
    
    Args:
        data: The Agriverse data to transform
        entity_type: The type of entity (farm, field, crop, product, etc.)
        
    Returns:
        The transformed data in Qnnex format
    """
    if entity_type == 'farm':
        return {
            "id": str(data.id),
            "descriptor": {
                "name": data.name,
                "short_desc": data.description[:100] if data.description else ""
            },
            "location": {
                "address": data.address,
                "country": data.country,
                "region": data.region
            },
            "tags": [
                {"descriptor": {"name": "area_hectares", "value": str(data.area_hectares)}}
            ]
        }
    
    elif entity_type == 'field':
        return {
            "id": str(data.id),
            "descriptor": {
                "name": data.name
            },
            "farm_id": str(data.farm_id),
            "tags": [
                {"descriptor": {"name": "area_hectares", "value": str(data.area_hectares)}},
                {"descriptor": {"name": "field_type", "value": data.field_type}},
                {"descriptor": {"name": "soil_type", "value": data.soil_type}},
                {"descriptor": {"name": "irrigation_type", "value": data.irrigation_type}}
            ],
            "boundary": data.boundary_coordinates
        }
    
    elif entity_type == 'crop':
        return {
            "id": str(data.id),
            "descriptor": {
                "name": data.name,
                "short_desc": f"{data.scientific_name} - {data.variety}" if data.scientific_name and data.variety else data.name
            },
            "tags": [
                {"descriptor": {"name": "crop_type", "value": data.crop_type}},
                {"descriptor": {"name": "variety", "value": data.variety}},
                {"descriptor": {"name": "planting_date", "value": data.planting_date.isoformat() if data.planting_date else ""}},
                {"descriptor": {"name": "harvest_date", "value": data.harvest_date.isoformat() if data.harvest_date else ""}},
                {"descriptor": {"name": "growth_stage", "value": data.growth_stage}}
            ]
        }
    
    elif entity_type == 'product':
        return {
            "id": str(data.id),
            "descriptor": {
                "name": data.name,
                "short_desc": data.description[:100] if data.description else ""
            },
            "quantity": {
                "available": {
                    "count": str(data.quantity_available)
                },
                "unit": data.unit
            },
            "price": {
                "currency": data.currency,
                "value": str(data.price_per_unit)
            },
            "category_id": data.category,
            "tags": [
                {"descriptor": {"name": "organic", "value": "true" if data.organic else "false"}},
                {"descriptor": {"name": "certification", "value": data.certification if data.certification else ""}},
                {"descriptor": {"name": "harvest_date", "value": data.harvest_date.isoformat() if data.harvest_date else ""}}
            ]
        }
    
    elif entity_type == 'soil_data':
        return {
            "id": str(data.id),
            "field_id": str(data.field_id),
            "timestamp": data.timestamp.isoformat(),
            "measurements": [
                {"name": "ph", "value": str(data.ph), "unit": "pH"},
                {"name": "nitrogen", "value": str(data.nitrogen), "unit": "ppm"},
                {"name": "phosphorus", "value": str(data.phosphorus), "unit": "ppm"},
                {"name": "potassium", "value": str(data.potassium), "unit": "ppm"},
                {"name": "organic_matter", "value": str(data.organic_matter), "unit": "%"}
            ]
        }
    
    elif entity_type == 'weather_data':
        return {
            "id": str(data.id),
            "farm_id": str(data.farm_id),
            "timestamp": data.timestamp.isoformat(),
            "measurements": [
                {"name": "temperature", "value": str(data.temperature), "unit": "°C"},
                {"name": "humidity", "value": str(data.humidity), "unit": "%"},
                {"name": "precipitation", "value": str(data.precipitation), "unit": "mm"},
                {"name": "wind_speed", "value": str(data.wind_speed), "unit": "km/h"},
                {"name": "wind_direction", "value": str(data.wind_direction), "unit": "degrees"}
            ]
        }
    
    # Default: return the original data
    return data

def transform_from_qnnex_format(data, entity_type):
    """
    Transform Qnnex protocol format to Agriverse data
    
    Args:
        data: The Qnnex data to transform
        entity_type: The type of entity (farm, field, crop, product, etc.)
        
    Returns:
        The transformed data in Agriverse format
    """
    if entity_type == 'farm':
        farm_data = {
            'name': data.get('descriptor', {}).get('name', ''),
            'description': data.get('descriptor', {}).get('short_desc', ''),
            'address': data.get('location', {}).get('address', ''),
            'country': data.get('location', {}).get('country', ''),
            'region': data.get('location', {}).get('region', '')
        }
        
        # Extract tags
        tags = data.get('tags', [])
        for tag in tags:
            if tag.get('descriptor', {}).get('name') == 'area_hectares':
                farm_data['area_hectares'] = float(tag.get('descriptor', {}).get('value', 0))
        
        return farm_data
    
    elif entity_type == 'field':
        field_data = {
            'name': data.get('descriptor', {}).get('name', ''),
            'farm_id': int(data.get('farm_id')) if data.get('farm_id') else None,
            'boundary_coordinates': data.get('boundary', '')
        }
        
        # Extract tags
        tags = data.get('tags', [])
        for tag in tags:
            descriptor = tag.get('descriptor', {})
            if descriptor.get('name') == 'area_hectares':
                field_data['area_hectares'] = float(descriptor.get('value', 0))
            elif descriptor.get('name') == 'field_type':
                field_data['field_type'] = descriptor.get('value', '')
            elif descriptor.get('name') == 'soil_type':
                field_data['soil_type'] = descriptor.get('value', '')
            elif descriptor.get('name') == 'irrigation_type':
                field_data['irrigation_type'] = descriptor.get('value', '')
        
        return field_data
    
    elif entity_type == 'product':
        product_data = {
            'name': data.get('descriptor', {}).get('name', ''),
            'description': data.get('descriptor', {}).get('short_desc', ''),
            'quantity_available': float(data.get('quantity', {}).get('available', {}).get('count', 0)),
            'unit': data.get('quantity', {}).get('unit', 'kg'),
            'price_per_unit': float(data.get('price', {}).get('value', 0)),
            'currency': data.get('price', {}).get('currency', 'USD'),
            'category': data.get('category_id', '')
        }
        
        # Extract tags
        tags = data.get('tags', [])
        for tag in tags:
            descriptor = tag.get('descriptor', {})
            if descriptor.get('name') == 'organic':
                product_data['organic'] = (descriptor.get('value').lower() == 'true')
            elif descriptor.get('name') == 'certification':
                product_data['certification'] = descriptor.get('value', '')
            elif descriptor.get('name') == 'harvest_date':
                if descriptor.get('value'):
                    try:
                        product_data['harvest_date'] = datetime.fromisoformat(descriptor.get('value'))
                    except ValueError:
                        pass
        
        return product_data
    
    # Default: return the original data
    return data

def generate_qnnex_message_id():
    """Generate a unique message ID for Qnnex network interactions"""
    return str(uuid.uuid4())