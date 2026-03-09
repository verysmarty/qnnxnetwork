"""
Agriverse - Agriculture-specific models
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, Table
from sqlalchemy.orm import relationship
# Temporarily removed for initial setup: from geoalchemy2 import Geometry
from app import db

# Association table for crops and fields
crop_field_association = Table(
    'agriverse_crop_field_association',
    db.Model.metadata,
    Column('crop_id', Integer, ForeignKey('agriverse_crops.id')),
    Column('field_id', Integer, ForeignKey('agriverse_fields.id'))
)


class Farm(db.Model):
    """Agricultural farm entity"""
    __tablename__ = 'agriverse_farms'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    address = Column(String(512))
    country = Column(String(100))
    region = Column(String(100))
    location_coordinates = Column(Text)  # central point coordinates as JSON string
    boundary_coordinates = Column(Text)  # boundary coordinates as JSON string
    area_hectares = Column(Float)
    owner_id = Column(Integer, ForeignKey('agriverse_users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    owner = relationship("User")
    fields = relationship("Field", back_populates="farm")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'address': self.address,
            'country': self.country,
            'region': self.region,
            'location_coordinates': self.location_coordinates,
            'boundary_coordinates': self.boundary_coordinates,
            'area_hectares': self.area_hectares,
            'owner_id': self.owner_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Field(db.Model):
    """Agricultural field within a farm"""
    __tablename__ = 'agriverse_fields'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    field_type = Column(String(100))  # arable, pasture, orchard, etc.
    boundary_coordinates = Column(Text)  # field boundary coordinates as JSON string
    area_hectares = Column(Float)
    soil_type = Column(String(100))
    irrigation_type = Column(String(100))
    farm_id = Column(Integer, ForeignKey('agriverse_farms.id'))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    farm = relationship("Farm", back_populates="fields")
    crops = relationship("Crop", secondary=crop_field_association, back_populates="fields")
    soil_data = relationship("SoilData", back_populates="field")
    weather_data = relationship("WeatherData", back_populates="field")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'field_type': self.field_type,
            'boundary_coordinates': self.boundary_coordinates,
            'area_hectares': self.area_hectares,
            'soil_type': self.soil_type,
            'irrigation_type': self.irrigation_type,
            'farm_id': self.farm_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Crop(db.Model):
    """Crop information"""
    __tablename__ = 'agriverse_crops'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    scientific_name = Column(String(255))
    crop_type = Column(String(100))  # grain, vegetable, fruit, etc.
    variety = Column(String(255))
    planting_date = Column(DateTime)
    harvest_date = Column(DateTime)
    growth_stage = Column(String(100))
    expected_yield = Column(Float)
    actual_yield = Column(Float)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    fields = relationship("Field", secondary=crop_field_association, back_populates="crops")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'scientific_name': self.scientific_name,
            'crop_type': self.crop_type,
            'variety': self.variety,
            'planting_date': self.planting_date.isoformat() if self.planting_date else None,
            'harvest_date': self.harvest_date.isoformat() if self.harvest_date else None,
            'growth_stage': self.growth_stage,
            'expected_yield': self.expected_yield,
            'actual_yield': self.actual_yield,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class SoilData(db.Model):
    """Soil measurements for a field"""
    __tablename__ = 'agriverse_soil_data'
    
    id = Column(Integer, primary_key=True)
    field_id = Column(Integer, ForeignKey('agriverse_fields.id'))
    sample_date = Column(DateTime, nullable=False)
    sample_location_coordinates = Column(Text)  # coordinates as JSON string
    depth_cm = Column(Float)
    ph_value = Column(Float)
    organic_matter_percent = Column(Float)
    nitrogen_kgha = Column(Float)  # kg/ha
    phosphorus_kgha = Column(Float)  # kg/ha
    potassium_kgha = Column(Float)  # kg/ha
    texture = Column(String(100))  # sandy, loamy, clay, etc.
    moisture_percent = Column(Float)
    temperature_c = Column(Float)  # Celsius
    electrical_conductivity = Column(Float)  # dS/m
    cation_exchange_capacity = Column(Float)  # cmol/kg
    additional_properties = Column(Text)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    
    field = relationship("Field", back_populates="soil_data")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'field_id': self.field_id,
            'sample_date': self.sample_date.isoformat() if self.sample_date else None,
            'depth_cm': self.depth_cm,
            'ph_value': self.ph_value,
            'organic_matter_percent': self.organic_matter_percent,
            'nitrogen_kgha': self.nitrogen_kgha,
            'phosphorus_kgha': self.phosphorus_kgha,
            'potassium_kgha': self.potassium_kgha,
            'texture': self.texture,
            'moisture_percent': self.moisture_percent,
            'temperature_c': self.temperature_c,
            'electrical_conductivity': self.electrical_conductivity,
            'cation_exchange_capacity': self.cation_exchange_capacity,
            'additional_properties': self.additional_properties,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class WeatherData(db.Model):
    """Weather data for a field"""
    __tablename__ = 'agriverse_weather_data'
    
    id = Column(Integer, primary_key=True)
    field_id = Column(Integer, ForeignKey('agriverse_fields.id'))
    timestamp = Column(DateTime, nullable=False)
    temperature_c = Column(Float)  # Celsius
    humidity_percent = Column(Float)
    wind_speed_ms = Column(Float)  # m/s
    wind_direction_degrees = Column(Float)
    precipitation_mm = Column(Float)  # mm
    solar_radiation = Column(Float)  # W/m2
    atmospheric_pressure_hpa = Column(Float)  # hPa
    cloud_cover_percent = Column(Float)
    source = Column(String(100))  # station, satellite, forecast, etc.
    forecast = Column(Boolean, default=False)  # Is this a forecast or actual measurement
    created_at = Column(DateTime, default=datetime.utcnow)
    
    field = relationship("Field", back_populates="weather_data")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'field_id': self.field_id,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'temperature_c': self.temperature_c,
            'humidity_percent': self.humidity_percent,
            'wind_speed_ms': self.wind_speed_ms,
            'wind_direction_degrees': self.wind_direction_degrees,
            'precipitation_mm': self.precipitation_mm,
            'solar_radiation': self.solar_radiation,
            'atmospheric_pressure_hpa': self.atmospheric_pressure_hpa,
            'cloud_cover_percent': self.cloud_cover_percent,
            'source': self.source,
            'forecast': self.forecast,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AgriculturalProduct(db.Model):
    """Agricultural product for commerce"""
    __tablename__ = 'agriverse_products'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))  # grain, fruit, vegetable, processed, etc.
    variety = Column(String(255))
    quantity_available = Column(Float)
    unit = Column(String(50))  # kg, ton, piece, etc.
    price_per_unit = Column(Float)
    currency = Column(String(10), default="USD")
    organic = Column(Boolean, default=False)
    certification = Column(String(255))  # organic, fair trade, etc.
    harvest_date = Column(DateTime)
    expiry_date = Column(DateTime)
    origin_farm_id = Column(Integer, ForeignKey('agriverse_farms.id'))
    seller_id = Column(Integer, ForeignKey('agriverse_users.id'))
    status = Column(String(50), default="AVAILABLE")  # AVAILABLE, SOLD, RESERVED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    origin_farm = relationship("Farm")
    seller = relationship("User")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'variety': self.variety,
            'quantity_available': self.quantity_available,
            'unit': self.unit,
            'price_per_unit': self.price_per_unit,
            'currency': self.currency,
            'organic': self.organic,
            'certification': self.certification,
            'harvest_date': self.harvest_date.isoformat() if self.harvest_date else None,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'origin_farm_id': self.origin_farm_id,
            'seller_id': self.seller_id,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }