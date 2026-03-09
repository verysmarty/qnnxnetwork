"""
Agriverse Platform - Satellite Imagery Models
"""
import os
import json
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from app import db

class SatelliteImage(db.Model):
    """
    Metadata for satellite imagery, capturing essential information about 
    satellite images in the system.
    """
    __tablename__ = 'agriverse_satellite_images'

    id = Column(Integer, primary_key=True)
    
    # Basic metadata
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    source = Column(String(100), nullable=False)  # e.g., "Sentinel-2", "Landsat-8"
    acquisition_date = Column(DateTime, nullable=False)
    upload_date = Column(DateTime, default=datetime.utcnow)
    
    # File information
    file_path = Column(String(512), nullable=True)  # Path to the assembled file
    file_size = Column(Integer, nullable=True)  # Size in bytes
    file_format = Column(String(50), nullable=True)  # e.g., "GeoTIFF", "JPEG2000"
    checksum = Column(String(128), nullable=True)  # MD5 hash for file verification
    
    # Upload status
    upload_status = Column(String(50), default="PENDING")  # PENDING, IN_PROGRESS, COMPLETED, FAILED
    upload_progress = Column(Float, default=0.0)  # Progress from 0.0 to 1.0
    total_chunks = Column(Integer, default=0)
    received_chunks = Column(Integer, default=0)
    upload_id = Column(String(128), unique=True, nullable=False)  # Unique ID for tracking uploads
    
    # Geospatial metadata
    coordinate_system = Column(String(100), nullable=True)
    resolution = Column(Float, nullable=True)  # Resolution in meters
    cloud_cover = Column(Float, nullable=True)  # Percentage of cloud cover
    
    # Boundary coordinates stored as JSON
    boundary_coordinates = Column(Text, nullable=True)  # GeoJSON polygon
    center_lat = Column(Float, nullable=True)
    center_lon = Column(Float, nullable=True)
    
    # Relationships
    owner_id = Column(Integer, ForeignKey('agriverse_users.id'), nullable=False)
    owner = relationship("User", back_populates="satellite_images")
    
    # For farm/field association
    farm_id = Column(Integer, ForeignKey('agriverse_farms.id'), nullable=True)
    farm = relationship("Farm", back_populates="satellite_images")
    
    field_id = Column(Integer, ForeignKey('agriverse_fields.id'), nullable=True)
    field = relationship("Field", back_populates="satellite_images")
    
    # Metadata for processing
    bands = Column(Text, nullable=True)  # JSON array of band information
    processing_level = Column(String(50), nullable=True)  # e.g., "RAW", "Surface Reflectance"
    processing_history = Column(Text, nullable=True)  # JSON array of processing steps
    
    # System fields
    public = Column(Boolean, default=False)
    status = Column(String(50), default="ACTIVE")  # ACTIVE, ARCHIVED, DELETED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<SatelliteImage(id={self.id}, name='{self.name}', source='{self.source}')>"
    
    def to_dict(self, include_file_path=False):
        """Convert the model to a dictionary"""
        result = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'source': self.source,
            'acquisition_date': self.acquisition_date.isoformat() if self.acquisition_date else None,
            'upload_date': self.upload_date.isoformat() if self.upload_date else None,
            'file_size': self.file_size,
            'file_format': self.file_format,
            'upload_status': self.upload_status,
            'upload_progress': self.upload_progress,
            'total_chunks': self.total_chunks,
            'received_chunks': self.received_chunks,
            'coordinate_system': self.coordinate_system,
            'resolution': self.resolution,
            'cloud_cover': self.cloud_cover,
            'center_lat': self.center_lat,
            'center_lon': self.center_lon,
            'public': self.public,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        
        # Include file path only for authorized users
        if include_file_path:
            result['file_path'] = self.file_path
            
        # Parse JSON fields
        if self.boundary_coordinates:
            try:
                result['boundary_coordinates'] = json.loads(self.boundary_coordinates)
            except (json.JSONDecodeError, TypeError):
                result['boundary_coordinates'] = None
                
        if self.bands:
            try:
                result['bands'] = json.loads(self.bands)
            except (json.JSONDecodeError, TypeError):
                result['bands'] = None
                
        if self.processing_history:
            try:
                result['processing_history'] = json.loads(self.processing_history)
            except (json.JSONDecodeError, TypeError):
                result['processing_history'] = None
                
        return result
    
    def get_upload_status(self):
        """Get detailed upload status"""
        return {
            'status': self.upload_status,
            'progress': self.upload_progress,
            'total_chunks': self.total_chunks,
            'received_chunks': self.received_chunks,
            'upload_id': self.upload_id
        }
    
    def update_upload_progress(self):
        """Update upload progress based on received chunks"""
        if self.total_chunks > 0:
            self.upload_progress = self.received_chunks / self.total_chunks
            if self.received_chunks == self.total_chunks:
                self.upload_status = "READY_FOR_ASSEMBLY"
        return self.upload_progress
    
    def get_chunk_path(self, chunk_index):
        """Get the file path for a specific chunk"""
        return os.path.join('uploads', 'chunks', f"{self.upload_id}_{chunk_index}")
    
    def get_file_path(self):
        """Get the assembled file path"""
        return os.path.join('uploads', 'completed', f"{self.upload_id}_{self.name}")


class FileChunk(db.Model):
    """
    Information about individual chunks of a file upload
    """
    __tablename__ = 'agriverse_file_chunks'
    
    id = Column(Integer, primary_key=True)
    upload_id = Column(String(128), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    chunk_size = Column(Integer, nullable=False)  # Size in bytes
    chunk_checksum = Column(String(128), nullable=True)  # MD5 hash of the chunk
    status = Column(String(50), default="PENDING")  # PENDING, RECEIVED, VERIFIED, FAILED
    retry_count = Column(Integer, default=0)
    file_path = Column(String(512), nullable=True)  # Path to the chunk file
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Foreign key to the satellite image
    satellite_image_id = Column(Integer, ForeignKey('agriverse_satellite_images.id'), nullable=False)
    satellite_image = relationship("SatelliteImage", backref="chunks")
    
    def __repr__(self):
        return f"<FileChunk(upload_id='{self.upload_id}', chunk_index={self.chunk_index})>"
    
    def to_dict(self):
        """Convert the model to a dictionary"""
        return {
            'id': self.id,
            'upload_id': self.upload_id,
            'chunk_index': self.chunk_index,
            'chunk_size': self.chunk_size,
            'status': self.status,
            'retry_count': self.retry_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

# Add relationships to existing models
from agriverse.models.base import User
from agriverse.models.agriculture import Farm, Field

# Add satellite_images relationship to User model if it doesn't exist
if not hasattr(User, 'satellite_images'):
    User.satellite_images = relationship("SatelliteImage", order_by=SatelliteImage.id, back_populates="owner")

# Add satellite_images relationship to Farm model if it doesn't exist
if not hasattr(Farm, 'satellite_images'):
    Farm.satellite_images = relationship("SatelliteImage", order_by=SatelliteImage.id, back_populates="farm")

# Add satellite_images relationship to Field model if it doesn't exist
if not hasattr(Field, 'satellite_images'):
    Field.satellite_images = relationship("SatelliteImage", order_by=SatelliteImage.id, back_populates="field")