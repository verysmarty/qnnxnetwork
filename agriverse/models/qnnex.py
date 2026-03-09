"""
Agriverse - Qnnex Integration Models
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app import db

class QnnexTransaction(db.Model):
    """Record of transactions with Qnnex network"""
    __tablename__ = 'agriverse_qnnex_transactions'
    
    id = Column(Integer, primary_key=True)
    transaction_id = Column(String(128), unique=True, nullable=False)
    message_id = Column(String(128), nullable=False)
    qnnex_action = Column(String(50), nullable=False)  # search, on_search, select, on_select, etc.
    status = Column(String(50), default="INITIATED")
    qap_id = Column(String(128))
    context = Column(Text)  # JSON string of Qnnex context object
    message = Column(Text)  # JSON string of message object
    error = Column(Text)  # Error information if any
    response_sent = Column(Boolean, default=False)
    agriverse_entity_id = Column(String(128))  # Reference to Agriverse entity (farm, product, etc.)
    entity_type = Column(String(50))  # Type of Agriverse entity
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'transaction_id': self.transaction_id,
            'message_id': self.message_id,
            'qnnex_action': self.qnnex_action,
            'status': self.status,
            'qap_id': self.qap_id,
            'response_sent': self.response_sent,
            'agriverse_entity_id': self.agriverse_entity_id,
            'entity_type': self.entity_type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class QnnexDataSubscription(db.Model):
    """Subscription for data access through Qnnex"""
    __tablename__ = 'agriverse_qnnex_subscriptions'
    
    id = Column(Integer, primary_key=True)
    subscription_id = Column(String(128), unique=True, nullable=False)
    qap_id = Column(String(128), nullable=False)
    dataset_id = Column(Integer, ForeignKey('agriverse_datasets.id'))
    access_level = Column(String(50), default="READ")  # READ, WRITE, FULL
    subscription_plan = Column(String(50))  # basic, premium, enterprise
    start_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime)
    active = Column(Boolean, default=True)
    usage_count = Column(Integer, default=0)
    last_accessed = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    dataset = relationship("Dataset")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'subscription_id': self.subscription_id,
            'qap_id': self.qap_id,
            'dataset_id': self.dataset_id,
            'access_level': self.access_level,
            'subscription_plan': self.subscription_plan,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'active': self.active,
            'usage_count': self.usage_count,
            'last_accessed': self.last_accessed.isoformat() if self.last_accessed else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class QnnexCapability(db.Model):
    """Capabilities exposed through Qnnex"""
    __tablename__ = 'agriverse_qnnex_capabilities'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))  # data, analysis, report, etc.
    endpoint = Column(String(255))  # API endpoint exposing this capability
    parameters_schema = Column(Text)  # JSON schema for parameters
    response_schema = Column(Text)  # JSON schema for responses
    qnnex_action_mapping = Column(String(50))  # Qnnex action this maps to
    active = Column(Boolean, default=True)
    rate_limited = Column(Boolean, default=True)
    rate_limit = Column(Integer, default=100)  # requests per day
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'endpoint': self.endpoint,
            'parameters_schema': self.parameters_schema,
            'response_schema': self.response_schema,
            'qnnex_action_mapping': self.qnnex_action_mapping,
            'active': self.active,
            'rate_limited': self.rate_limited,
            'rate_limit': self.rate_limit,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class QnnexOrder(db.Model):
    """Orders from Qnnex network"""
    __tablename__ = 'agriverse_qnnex_orders'
    
    id = Column(Integer, primary_key=True)
    order_id = Column(String(128), unique=True, nullable=False)
    qnnex_transaction_id = Column(String(128))
    qap_id = Column(String(128), nullable=False)
    order_type = Column(String(50))  # data, analysis, product
    items = Column(Text)  # JSON string of items in order
    status = Column(String(50), default="RECEIVED")
    payment_status = Column(String(50), default="PENDING")
    fulfillment_status = Column(String(50), default="PENDING")
    total_price = Column(Float)
    currency = Column(String(10), default="USD")
    user_id = Column(Integer, ForeignKey('agriverse_users.id'))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'order_id': self.order_id,
            'qnnex_transaction_id': self.qnnex_transaction_id,
            'qap_id': self.qap_id,
            'order_type': self.order_type,
            'items': self.items,
            'status': self.status,
            'payment_status': self.payment_status,
            'fulfillment_status': self.fulfillment_status,
            'total_price': self.total_price,
            'currency': self.currency,
            'user_id': self.user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }