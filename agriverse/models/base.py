"""
Agriverse - Base database models
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
# Temporarily removed for initial setup: from geoalchemy2 import Geometry
from app import db

class Dataset(db.Model):
    """Geospatial dataset stored in the system"""
    __tablename__ = 'agriverse_datasets'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    dataset_type = Column(String(50), nullable=False)  # raster, vector, timeseries, etc.
    source = Column(String(255))  # source of the data (satellite, drone, sensor, etc.)
    format = Column(String(50))  # GeoTIFF, Shapefile, GeoJSON, etc.
    crs = Column(String(100))  # coordinate reference system
    resolution = Column(Float)  # for raster data
    time_period = Column(String(100))  # temporal coverage
    bbox_coordinates = Column(Text)  # bounding box coordinates as JSON string
    metadata_json = Column(Text)  # additional metadata as JSON
    storage_path = Column(String(512))  # relative path on disk or cloud storage reference
    public = Column(Boolean, default=False)  # whether dataset is publicly accessible
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    owner_id = Column(Integer, ForeignKey('agriverse_users.id'))
    
    owner = relationship("User", back_populates="datasets")
    analyses = relationship("Analysis", back_populates="dataset")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'dataset_type': self.dataset_type,
            'source': self.source,
            'format': self.format,
            'crs': self.crs,
            'resolution': self.resolution,
            'time_period': self.time_period,
            'bbox_coordinates': self.bbox_coordinates,
            'metadata': self.metadata_json,
            'public': self.public,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Analysis(db.Model):
    """Analysis performed on geospatial data"""
    __tablename__ = 'agriverse_analyses'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    analysis_type = Column(String(50), nullable=False)  # classification, regression, segmentation, etc.
    parameters = Column(Text)  # analysis parameters as JSON
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    result_path = Column(String(512))  # path to results
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    dataset_id = Column(Integer, ForeignKey('agriverse_datasets.id'))
    owner_id = Column(Integer, ForeignKey('agriverse_users.id'))
    
    dataset = relationship("Dataset", back_populates="analyses")
    owner = relationship("User", back_populates="analyses")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'analysis_type': self.analysis_type,
            'parameters': self.parameters,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'dataset_id': self.dataset_id,
            'owner_id': self.owner_id
        }


class User(db.Model):
    """Agriverse platform user"""
    __tablename__ = 'agriverse_users'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(256), nullable=False)
    full_name = Column(String(255))
    organization = Column(String(255))
    role = Column(String(50), default='user')  # user, admin, provider
    api_key = Column(String(64), unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)
    active = Column(Boolean, default=True)
    
    datasets = relationship("Dataset", back_populates="owner")
    analyses = relationship("Analysis", back_populates="owner")
    api_subscriptions = relationship("ApiSubscription", back_populates="user")
    
    def to_dict(self, include_private=False):
        """Convert to dictionary"""
        user_dict = {
            'id': self.id,
            'username': self.username,
            'full_name': self.full_name,
            'organization': self.organization,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        
        if include_private:
            user_dict.update({
                'email': self.email,
                'api_key': self.api_key,
                'last_login': self.last_login.isoformat() if self.last_login else None,
                'active': self.active
            })
            
        return user_dict


class ApiSubscription(db.Model):
    """API subscription for data access"""
    __tablename__ = 'agriverse_api_subscriptions'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('agriverse_users.id'))
    plan_name = Column(String(100), nullable=False)  # basic, premium, enterprise
    subscription_type = Column(String(50), nullable=False)  # data, analysis, full
    rate_limit = Column(Integer)  # requests per day
    data_limit = Column(Float)  # GB per month
    active = Column(Boolean, default=True)
    start_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime)
    payment_id = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="api_subscriptions")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'plan_name': self.plan_name,
            'subscription_type': self.subscription_type,
            'rate_limit': self.rate_limit,
            'data_limit': self.data_limit,
            'active': self.active,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class QnnexIntegration(db.Model):
    """Configuration for Qnnex integration"""
    __tablename__ = 'agriverse_qnnex_integration'
    
    id = Column(Integer, primary_key=True)
    qnnex_entity_id = Column(String(128), unique=True, nullable=False)  # Entity ID in Qnnex network
    qnnex_entity_type = Column(String(50), nullable=False, default="QPP")  # QPP by default
    signing_private_key = Column(Text, nullable=False)  # Private key for signing
    signing_public_key = Column(Text, nullable=False)   # Public key for verification
    domain = Column(String(100), default="agriculture")  # Domain in Qnnex network
    callback_url = Column(String(512), nullable=False)  # Callback URL for Qnnex network
    registry_url = Column(String(512), nullable=False)  # Registry URL
    status = Column(String(50), default="ACTIVE")       # ACTIVE, INACTIVE, PENDING
    capabilities = Column(Text)  # Capabilities as JSON
    transaction_count = Column(Integer, default=0)      # Number of transactions
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self, include_private=False):
        """Convert to dictionary"""
        data = {
            'id': self.id,
            'qnnex_entity_id': self.qnnex_entity_id,
            'qnnex_entity_type': self.qnnex_entity_type,
            'domain': self.domain,
            'callback_url': self.callback_url,
            'registry_url': self.registry_url,
            'status': self.status,
            'capabilities': self.capabilities,
            'transaction_count': self.transaction_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_private:
            data['signing_private_key'] = self.signing_private_key
            data['signing_public_key'] = self.signing_public_key
            
        return data