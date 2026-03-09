"""
Database models for the Qnnex platform with Agriverse and Health Tech integration
"""
import enum
from datetime import datetime
import sqlalchemy as sa
from sqlalchemy.orm import relationship
from app import db

class Base(db.Model):
    """Base model class with common fields"""
    __abstract__ = True
    id = sa.Column(sa.Integer, primary_key=True)
    created_at = sa.Column(sa.DateTime, default=datetime.utcnow)
    updated_at = sa.Column(sa.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
# Note: Agriverse models are now defined in agriverse/models/ directory
# We are including this comment as a reference to where the Agriverse models are located.

class HTCaaSUser(Base):
    """User model for Health Tech CaaS authentication and authorization"""
    __tablename__ = 'health_tech_users'
    
    username = sa.Column(sa.String(64), unique=True, nullable=False)
    email = sa.Column(sa.String(120), unique=True, nullable=False)
    password_hash = sa.Column(sa.String(256), nullable=False)
    full_name = sa.Column(sa.String(120))
    role = sa.Column(sa.String(20), default='user')
    active = sa.Column(sa.Boolean, default=True)
    
    # Relationships
    api_keys = relationship('ApiKey', back_populates='user', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<HTCaaSUser {self.username}>'

class ApiKey(Base):
    """API key model for authentication"""
    __tablename__ = 'health_tech_api_keys'
    
    key = sa.Column(sa.String(64), unique=True, nullable=False)
    description = sa.Column(sa.String(200))
    user_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'), nullable=False)
    expires_at = sa.Column(sa.DateTime)
    active = sa.Column(sa.Boolean, default=True)
    
    # Relationships
    user = relationship('HTCaaSUser', back_populates='api_keys')
    
    def __repr__(self):
        return f'<ApiKey {self.key[:8]}...>'

# Qnnex Core Models

class HTQnnexDomain(Base):
    """Qnnex domain model for Health Tech"""
    __tablename__ = 'health_tech_qnnex_domains'
    
    name = sa.Column(sa.String(64), unique=True, nullable=False)
    description = sa.Column(sa.Text)
    logo_url = sa.Column(sa.String(255))
    active = sa.Column(sa.Boolean, default=True)
    
    # Relationships
    capabilities = relationship('HTQnnexCapability', back_populates='domain')
    
    def __repr__(self):
        return f'<HTQnnexDomain {self.name}>'

class HTQnnexCapability(Base):
    """Qnnex capability model for Health Tech"""
    __tablename__ = 'health_tech_qnnex_capabilities'
    
    name = sa.Column(sa.String(64), nullable=False)
    description = sa.Column(sa.Text)
    domain_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_qnnex_domains.id'), nullable=False)
    version = sa.Column(sa.String(20), nullable=False)
    documentation_url = sa.Column(sa.String(255))
    active = sa.Column(sa.Boolean, default=True)
    
    # Relationships
    domain = relationship('HTQnnexDomain', back_populates='capabilities')
    
    def __repr__(self):
        return f'<HTQnnexCapability {self.name} v{self.version}>'

class HTQnnexTransaction(Base):
    """Qnnex transaction model for Health Tech"""
    __tablename__ = 'health_tech_qnnex_transactions'
    
    transaction_id = sa.Column(sa.String(64), unique=True, nullable=False)
    sender_id = sa.Column(sa.String(64), nullable=False)
    receiver_id = sa.Column(sa.String(64), nullable=False)
    capability_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_qnnex_capabilities.id'))
    transaction_type = sa.Column(sa.String(20), nullable=False)
    status = sa.Column(sa.String(20), nullable=False)
    data = sa.Column(sa.JSON)
    
    def __repr__(self):
        return f'<HTQnnexTransaction {self.transaction_id[:8]}...>'

# Agriverse Models

class HTFarm(Base):
    """Farm model for Health Tech agriculture integration"""
    __tablename__ = 'health_tech_farms'
    
    name = sa.Column(sa.String(100), nullable=False)
    location = sa.Column(sa.String(200))
    area_hectares = sa.Column(sa.Float)
    owner_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'), nullable=False)
    
    # Relationships
    owner = relationship('HTCaaSUser')
    fields = relationship('HTField', back_populates='farm', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<HTFarm {self.name}>'

class HTField(Base):
    """Field model for Health Tech agriculture integration"""
    __tablename__ = 'health_tech_fields'
    
    name = sa.Column(sa.String(100), nullable=False)
    farm_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_farms.id'), nullable=False)
    area_hectares = sa.Column(sa.Float)
    soil_type = sa.Column(sa.String(50))
    geolocation = sa.Column(sa.JSON)  # GeoJSON format
    
    # Relationships
    farm = relationship('HTFarm', back_populates='fields')
    crops = relationship('HTCrop', back_populates='field', cascade='all, delete-orphan')
    soil_data = relationship('HTSoilData', back_populates='field', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<HTField {self.name}>'

class HTCrop(Base):
    """Crop model for Health Tech agriculture integration"""
    __tablename__ = 'health_tech_crops'
    
    name = sa.Column(sa.String(100), nullable=False)
    field_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_fields.id'), nullable=False)
    planting_date = sa.Column(sa.Date)
    harvest_date = sa.Column(sa.Date)
    variety = sa.Column(sa.String(100))
    status = sa.Column(sa.String(20))
    
    # Relationships
    field = relationship('HTField', back_populates='crops')
    
    def __repr__(self):
        return f'<HTCrop {self.name}>'

class HTSoilData(Base):
    """Soil data model for Health Tech agriculture integration"""
    __tablename__ = 'health_tech_soil_data'
    
    field_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_fields.id'), nullable=False)
    sample_date = sa.Column(sa.Date, nullable=False)
    ph_level = sa.Column(sa.Float)
    nitrogen_level = sa.Column(sa.Float)
    phosphorus_level = sa.Column(sa.Float)
    potassium_level = sa.Column(sa.Float)
    organic_matter = sa.Column(sa.Float)
    
    # Relationships
    field = relationship('HTField', back_populates='soil_data')
    
    def __repr__(self):
        return f'<HTSoilData {self.sample_date} for field {self.field_id}>'

# Health Tech CaaS Models

class CapabilityCategory(enum.Enum):
    """Capability categories for Health Tech CaaS"""
    AI_VISION = "AI - Computer Vision"
    AI_ML = "AI - Machine Learning"
    AI_NLP = "AI - NLP"
    AI_LLM = "AI - Generative LLM"
    IOT = "IoT Gateway"
    BLOCKCHAIN = "Blockchain"
    BLOCKCHAIN_TOKEN = "Blockchain - Tokenization"
    BLOCKCHAIN_CONTRACT = "Blockchain - Smart Contracts"
    DIGITAL_TWIN = "Digital Twin"
    AR = "Augmented Reality"
    ENERGY = "P2P Energy Transactions"
    SUPPLY_CHAIN = "Supply Chain"

class CapabilityStatus(enum.Enum):
    """Status options for Health Tech capabilities"""
    CERTIFIED = "Certified"
    PROVISIONAL = "Provisional"
    EXPERIMENTAL = "Experimental"

class HealthTechCapability(Base):
    """Health Tech capability model for CaaS"""
    __tablename__ = 'health_tech_capabilities'
    
    name = sa.Column(sa.String(100), nullable=False)
    description = sa.Column(sa.Text)
    version = sa.Column(sa.String(20), nullable=False)
    category = sa.Column(sa.Enum(CapabilityCategory), nullable=False)
    capability_type = sa.Column(sa.String(100))
    provider_id = sa.Column(sa.String(100), nullable=False)
    provider_name = sa.Column(sa.String(100), nullable=False)
    provider_contact = sa.Column(sa.String(200))
    certification_status = sa.Column(sa.Enum(CapabilityStatus), default=CapabilityStatus.PROVISIONAL)
    compliance = sa.Column(sa.JSON)  # Array of compliance certifications
    protocol = sa.Column(sa.String(50))  # REST, GRPC, FHIR, etc.
    input_schema = sa.Column(sa.JSON)
    output_schema = sa.Column(sa.JSON)
    examples = sa.Column(sa.JSON)  # Array of example requests/responses
    average_latency_ms = sa.Column(sa.Integer)
    sla_percentage = sa.Column(sa.Float)
    max_requests_per_minute = sa.Column(sa.Integer)
    pricing_model = sa.Column(sa.String(50))  # PAY_PER_USE, SUBSCRIPTION, TIERED
    pricing_details = sa.Column(sa.JSON)
    active = sa.Column(sa.Boolean, default=True)
    tags = sa.Column(sa.JSON)  # Array of tags
    
    # Relationships
    integrations = relationship('HealthTechIntegration', back_populates='capability', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<HealthTechCapability {self.name} v{self.version}>'

class IntegrationStatus(enum.Enum):
    """Status options for Health Tech integrations"""
    ACTIVE = "Active"
    PENDING = "Pending"
    SUSPENDED = "Suspended"

class HealthTechIntegration(Base):
    """Health Tech integration model for CaaS"""
    __tablename__ = 'health_tech_integrations'
    
    app_id = sa.Column(sa.String(100), nullable=False)
    app_name = sa.Column(sa.String(100), nullable=False)
    app_type = sa.Column(sa.String(100))
    capability_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_capabilities.id'), nullable=False)
    status = sa.Column(sa.Enum(IntegrationStatus), default=IntegrationStatus.PENDING)
    configuration = sa.Column(sa.JSON)  # Integration-specific parameters
    rate_limits = sa.Column(sa.JSON)  # Rate limiting configuration
    security_settings = sa.Column(sa.JSON)  # Security configuration
    last_used = sa.Column(sa.DateTime)
    total_requests = sa.Column(sa.Integer, default=0)
    total_errors = sa.Column(sa.Integer, default=0)
    average_latency_ms = sa.Column(sa.Integer, default=0)
    expires_at = sa.Column(sa.DateTime)
    
    # Relationships
    capability = relationship('HealthTechCapability', back_populates='integrations')
    usage_events = relationship('HealthTechUsage', back_populates='integration', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<HealthTechIntegration {self.app_name} - {self.capability_id}>'

class UsageStatus(enum.Enum):
    """Status options for Health Tech usage events"""
    SUCCESS = "Success"
    ERROR = "Error"
    TIMEOUT = "Timeout"

class HealthTechUsage(Base):
    """Health Tech usage tracking model for CaaS"""
    __tablename__ = 'health_tech_usage'
    
    integration_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_integrations.id'), nullable=False)
    timestamp = sa.Column(sa.DateTime, default=datetime.utcnow, nullable=False)
    operation = sa.Column(sa.String(100), nullable=False)  # Specific operation performed
    status = sa.Column(sa.Enum(UsageStatus), nullable=False)
    latency_ms = sa.Column(sa.Integer)
    request_size_bytes = sa.Column(sa.Integer)
    response_size_bytes = sa.Column(sa.Integer)
    error_code = sa.Column(sa.String(50))
    error_message = sa.Column(sa.Text)
    user_agent = sa.Column(sa.String(200))
    ip_address = sa.Column(sa.String(50))
    request_id = sa.Column(sa.String(100))
    
    # Relationships
    integration = relationship('HealthTechIntegration', back_populates='usage_events')
    
    def __repr__(self):
        return f'<HealthTechUsage {self.timestamp} - {self.operation}>'
        
# IoT Gateway Models

class DeviceStatus(enum.Enum):
    """Status options for IoT devices"""
    ACTIVE = "Active"
    INACTIVE = "Inactive"
    MAINTENANCE = "Maintenance"
    DECOMMISSIONED = "Decommissioned"

class DeviceType(enum.Enum):
    """IoT device types"""
    SENSOR = "Sensor"
    ACTUATOR = "Actuator"
    GATEWAY = "Gateway"
    CONTROLLER = "Controller"
    HYBRID = "Hybrid"

class ConnectionProtocol(enum.Enum):
    """IoT connection protocols"""
    MQTT = "MQTT"
    HTTP = "HTTP"
    COAP = "CoAP"
    WEBSOCKET = "WebSocket"
    AMQP = "AMQP"
    MODBUS = "Modbus"
    BLE = "Bluetooth LE"
    ZIGBEE = "Zigbee"
    LORA = "LoRa"

class IoTDevice(Base):
    """IoT device model"""
    __tablename__ = 'iot_devices'
    
    device_id = sa.Column(sa.String(100), unique=True, nullable=False)
    name = sa.Column(sa.String(100), nullable=False)
    description = sa.Column(sa.Text)
    device_type = sa.Column(sa.Enum(DeviceType), nullable=False)
    manufacturer = sa.Column(sa.String(100))
    model = sa.Column(sa.String(100))
    firmware_version = sa.Column(sa.String(50))
    hardware_version = sa.Column(sa.String(50))
    owner_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'))
    status = sa.Column(sa.Enum(DeviceStatus), default=DeviceStatus.INACTIVE)
    connection_protocol = sa.Column(sa.Enum(ConnectionProtocol))
    connection_info = sa.Column(sa.JSON)  # Contains connection details
    location = sa.Column(sa.JSON)  # GeoJSON format for device location
    tags = sa.Column(sa.JSON)  # Array of tags
    properties = sa.Column(sa.JSON)  # Device-specific properties
    certificate_id = sa.Column(sa.String(100))  # Reference to security certificate
    last_connected = sa.Column(sa.DateTime)
    registered_at = sa.Column(sa.DateTime, default=datetime.utcnow)
    
    # Relationships
    owner = relationship('HTCaaSUser')
    telemetry = relationship('IoTTelemetry', back_populates='device', cascade='all, delete-orphan')
    device_groups = relationship('IoTDeviceGroupAssociation', back_populates='device', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<IoTDevice {self.device_id}>'

class IoTTelemetryType(enum.Enum):
    """Types of IoT telemetry data"""
    TEMPERATURE = "Temperature"
    HUMIDITY = "Humidity"
    PRESSURE = "Pressure"
    PROXIMITY = "Proximity"
    ACCELEROMETER = "Accelerometer"
    GPS = "GPS"
    LIGHT = "Light"
    SOUND = "Sound"
    VOLTAGE = "Voltage"
    CURRENT = "Current"
    POWER = "Power"
    ENERGY = "Energy"
    CUSTOM = "Custom"

class IoTTelemetry(Base):
    """IoT telemetry data model"""
    __tablename__ = 'iot_telemetry'
    
    device_id = sa.Column(sa.Integer, sa.ForeignKey('iot_devices.id'), nullable=False)
    timestamp = sa.Column(sa.DateTime, default=datetime.utcnow, nullable=False)
    data_type = sa.Column(sa.Enum(IoTTelemetryType), nullable=False)
    data_value = sa.Column(sa.Float)
    data_json = sa.Column(sa.JSON)  # For complex telemetry data
    units = sa.Column(sa.String(20))
    sequence_number = sa.Column(sa.Integer)
    quality = sa.Column(sa.Float)  # Data quality indicator (0-1)
    
    # Relationships
    device = relationship('IoTDevice', back_populates='telemetry')
    
    def __repr__(self):
        return f'<IoTTelemetry {self.device_id} {self.timestamp}>'

class IoTDeviceGroup(Base):
    """IoT device group model for organizing devices"""
    __tablename__ = 'iot_device_groups'
    
    name = sa.Column(sa.String(100), nullable=False)
    description = sa.Column(sa.Text)
    owner_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'))
    parent_group_id = sa.Column(sa.Integer, sa.ForeignKey('iot_device_groups.id'))
    
    # Relationships
    owner = relationship('HTCaaSUser')
    parent_group = relationship('IoTDeviceGroup', remote_side="[IoTDeviceGroup.id]")
    device_associations = relationship('IoTDeviceGroupAssociation', back_populates='device_group', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<IoTDeviceGroup {self.name}>'

class IoTDeviceGroupAssociation(Base):
    """Association model for devices and device groups"""
    __tablename__ = 'iot_device_group_associations'
    
    device_id = sa.Column(sa.Integer, sa.ForeignKey('iot_devices.id'), primary_key=True)
    device_group_id = sa.Column(sa.Integer, sa.ForeignKey('iot_device_groups.id'), primary_key=True)
    added_at = sa.Column(sa.DateTime, default=datetime.utcnow)
    
    # Relationships
    device = relationship('IoTDevice', back_populates='device_groups')
    device_group = relationship('IoTDeviceGroup', back_populates='device_associations')
    
    def __repr__(self):
        return f'<IoTDeviceGroupAssociation {self.device_id} - {self.device_group_id}>'

class IoTCommand(Base):
    """IoT command model for device control"""
    __tablename__ = 'iot_commands'
    
    device_id = sa.Column(sa.Integer, sa.ForeignKey('iot_devices.id'), nullable=False)
    command_type = sa.Column(sa.String(50), nullable=False)
    parameters = sa.Column(sa.JSON)  # Command parameters
    status = sa.Column(sa.String(20), default='PENDING')  # PENDING, SENT, DELIVERED, EXECUTED, FAILED
    issued_at = sa.Column(sa.DateTime, default=datetime.utcnow)
    delivered_at = sa.Column(sa.DateTime)
    executed_at = sa.Column(sa.DateTime)
    result = sa.Column(sa.JSON)  # Command execution result
    error_message = sa.Column(sa.Text)
    issuer_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'))
    
    # Relationships
    device = relationship('IoTDevice')
    issuer = relationship('HTCaaSUser')
    
    def __repr__(self):
        return f'<IoTCommand {self.id} for {self.device_id}>'
        
# P2P Energy Transaction Models

class EnergyResourceType(enum.Enum):
    """Types of energy resources"""
    SOLAR = "Solar"
    WIND = "Wind"
    HYDRO = "Hydro"
    BIOMASS = "Biomass"
    GEOTHERMAL = "Geothermal"
    BATTERY = "Battery"
    GRID = "Grid"
    OTHER = "Other"

class EnergyTransactionStatus(enum.Enum):
    """Status options for energy transactions"""
    PROPOSED = "Proposed"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"
    COMPLETED = "Completed"
    FAILED = "Failed"
    CANCELLED = "Cancelled"

class EnergyResource(Base):
    """Energy resource model"""
    __tablename__ = 'energy_resources'
    
    name = sa.Column(sa.String(100), nullable=False)
    description = sa.Column(sa.Text)
    resource_type = sa.Column(sa.Enum(EnergyResourceType), nullable=False)
    owner_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'))
    capacity_kw = sa.Column(sa.Float)  # Installed capacity in kW
    average_generation_kwh = sa.Column(sa.Float)  # Average generation in kWh
    location = sa.Column(sa.JSON)  # GeoJSON format for resource location
    connection_point = sa.Column(sa.String(100))  # Grid connection point identifier
    metering_point_id = sa.Column(sa.String(100))  # Associated metering point
    commission_date = sa.Column(sa.Date)
    active = sa.Column(sa.Boolean, default=True)
    certification = sa.Column(sa.JSON)  # Certification information
    
    # Relationships
    owner = relationship('HTCaaSUser')
    transactions_as_seller = relationship('EnergyTransaction', foreign_keys='EnergyTransaction.seller_resource_id', back_populates='seller_resource')
    transactions_as_buyer = relationship('EnergyTransaction', foreign_keys='EnergyTransaction.buyer_resource_id', back_populates='buyer_resource')
    
    def __repr__(self):
        return f'<EnergyResource {self.name}>'

class EnergyTransaction(Base):
    """Energy transaction model for P2P energy trading"""
    __tablename__ = 'energy_transactions'
    
    transaction_id = sa.Column(sa.String(100), unique=True, nullable=False)
    seller_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'), nullable=False)
    buyer_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'), nullable=False)
    seller_resource_id = sa.Column(sa.Integer, sa.ForeignKey('energy_resources.id'), nullable=False)
    buyer_resource_id = sa.Column(sa.Integer, sa.ForeignKey('energy_resources.id'))
    energy_amount_kwh = sa.Column(sa.Float, nullable=False)  # Amount of energy in kWh
    price_per_kwh = sa.Column(sa.Float, nullable=False)  # Price per kWh in the defined currency
    total_price = sa.Column(sa.Float, nullable=False)  # Total transaction price
    currency = sa.Column(sa.String(3), default='USD')  # Currency code (USD, EUR, etc.)
    start_time = sa.Column(sa.DateTime, nullable=False)  # Start time of energy delivery
    end_time = sa.Column(sa.DateTime, nullable=False)  # End time of energy delivery
    status = sa.Column(sa.Enum(EnergyTransactionStatus), default=EnergyTransactionStatus.PROPOSED)
    proposed_at = sa.Column(sa.DateTime, default=datetime.utcnow)
    accepted_at = sa.Column(sa.DateTime)
    completed_at = sa.Column(sa.DateTime)
    smart_contract_id = sa.Column(sa.String(100))  # Reference to blockchain smart contract
    meter_readings = sa.Column(sa.JSON)  # Meter readings for verification
    settlement_id = sa.Column(sa.String(100))  # Reference to financial settlement
    
    # Relationships
    seller = relationship('HTCaaSUser', foreign_keys=[seller_id])
    buyer = relationship('HTCaaSUser', foreign_keys=[buyer_id])
    seller_resource = relationship('EnergyResource', foreign_keys=[seller_resource_id], back_populates='transactions_as_seller')
    buyer_resource = relationship('EnergyResource', foreign_keys=[buyer_resource_id], back_populates='transactions_as_buyer')
    
    def __repr__(self):
        return f'<EnergyTransaction {self.transaction_id}>'

class EnergyMeterReading(Base):
    """Energy meter reading model"""
    __tablename__ = 'energy_meter_readings'
    
    resource_id = sa.Column(sa.Integer, sa.ForeignKey('energy_resources.id'), nullable=False)
    reading_time = sa.Column(sa.DateTime, nullable=False)
    meter_id = sa.Column(sa.String(100), nullable=False)
    reading_kwh = sa.Column(sa.Float, nullable=False)  # Reading in kWh
    reading_type = sa.Column(sa.String(20))  # PRODUCTION, CONSUMPTION, EXPORT, IMPORT
    quality = sa.Column(sa.Float)  # Data quality indicator (0-1)
    verified = sa.Column(sa.Boolean, default=False)
    verification_method = sa.Column(sa.String(50))  # Method used for verification
    
    # Relationships
    resource = relationship('EnergyResource')
    
    def __repr__(self):
        return f'<EnergyMeterReading {self.resource_id} {self.reading_time}>'

# Blockchain Models for Tokenization and Smart Contracts

class BlockchainNetwork(enum.Enum):
    """Supported blockchain networks"""
    ETHEREUM = "Ethereum"
    POLYGON = "Polygon"
    BINANCE = "Binance Smart Chain"
    SOLANA = "Solana"
    AVALANCHE = "Avalanche"
    TEZOS = "Tezos"
    HYPERLEDGER = "Hyperledger Fabric"
    QUORUM = "Quorum"
    CORDA = "Corda"

class TokenType(enum.Enum):
    """Types of blockchain tokens"""
    FUNGIBLE = "Fungible"
    NON_FUNGIBLE = "Non-Fungible"
    SEMI_FUNGIBLE = "Semi-Fungible"
    SECURITY = "Security"
    UTILITY = "Utility"
    GOVERNANCE = "Governance"
    ASSET_BACKED = "Asset-Backed"

class SmartContractStatus(enum.Enum):
    """Status options for smart contracts"""
    DRAFT = "Draft"
    DEPLOYED = "Deployed"
    ACTIVE = "Active"
    PAUSED = "Paused"
    TERMINATED = "Terminated"
    ARCHIVED = "Archived"

class BlockchainToken(Base):
    """Blockchain token model"""
    __tablename__ = 'blockchain_tokens'
    
    token_id = sa.Column(sa.String(100), unique=True, nullable=False)
    name = sa.Column(sa.String(100), nullable=False)
    symbol = sa.Column(sa.String(20))
    description = sa.Column(sa.Text)
    token_type = sa.Column(sa.Enum(TokenType), nullable=False)
    blockchain = sa.Column(sa.Enum(BlockchainNetwork), nullable=False)
    contract_address = sa.Column(sa.String(100))
    owner_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'))
    creator_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'))
    total_supply = sa.Column(sa.Float)
    decimals = sa.Column(sa.Integer)
    token_metadata = sa.Column(sa.JSON)  # Token metadata
    created_at = sa.Column(sa.DateTime, default=datetime.utcnow)
    asset_backing = sa.Column(sa.JSON)  # Information about backing assets
    
    # Relationships
    owner = relationship('HTCaaSUser', foreign_keys=[owner_id])
    creator = relationship('HTCaaSUser', foreign_keys=[creator_id])
    transactions = relationship('TokenTransaction', back_populates='token', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<BlockchainToken {self.symbol}>'

class TokenTransaction(Base):
    """Token transaction model"""
    __tablename__ = 'token_transactions'
    
    transaction_hash = sa.Column(sa.String(100), unique=True, nullable=False)
    token_id = sa.Column(sa.Integer, sa.ForeignKey('blockchain_tokens.id'), nullable=False)
    from_address = sa.Column(sa.String(100))
    to_address = sa.Column(sa.String(100))
    amount = sa.Column(sa.Float)
    timestamp = sa.Column(sa.DateTime, default=datetime.utcnow)
    block_number = sa.Column(sa.Integer)
    transaction_fee = sa.Column(sa.Float)
    transaction_status = sa.Column(sa.String(20))  # PENDING, CONFIRMED, FAILED
    
    # Relationships
    token = relationship('BlockchainToken', back_populates='transactions')
    
    def __repr__(self):
        return f'<TokenTransaction {self.transaction_hash}>'

class SmartContract(Base):
    """Smart contract model"""
    __tablename__ = 'smart_contracts'
    
    contract_id = sa.Column(sa.String(100), unique=True, nullable=False)
    name = sa.Column(sa.String(100), nullable=False)
    description = sa.Column(sa.Text)
    blockchain = sa.Column(sa.Enum(BlockchainNetwork), nullable=False)
    contract_address = sa.Column(sa.String(100))
    contract_type = sa.Column(sa.String(50))  # ERC20, ERC721, CUSTOM, etc.
    creator_id = sa.Column(sa.Integer, sa.ForeignKey('health_tech_users.id'))
    status = sa.Column(sa.Enum(SmartContractStatus), default=SmartContractStatus.DRAFT)
    source_code = sa.Column(sa.Text)
    abi = sa.Column(sa.JSON)  # Contract ABI (Application Binary Interface)
    bytecode = sa.Column(sa.Text)
    deployment_transaction = sa.Column(sa.String(100))
    deployment_date = sa.Column(sa.DateTime)
    expiration_date = sa.Column(sa.DateTime)
    parameters = sa.Column(sa.JSON)  # Contract parameters
    associated_token_id = sa.Column(sa.Integer, sa.ForeignKey('blockchain_tokens.id'))
    
    # Relationships
    creator = relationship('HTCaaSUser')
    associated_token = relationship('BlockchainToken')
    events = relationship('SmartContractEvent', back_populates='contract', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<SmartContract {self.name}>'

class SmartContractEvent(Base):
    """Smart contract event model"""
    __tablename__ = 'smart_contract_events'
    
    contract_id = sa.Column(sa.Integer, sa.ForeignKey('smart_contracts.id'), nullable=False)
    event_name = sa.Column(sa.String(100), nullable=False)
    transaction_hash = sa.Column(sa.String(100))
    block_number = sa.Column(sa.Integer)
    timestamp = sa.Column(sa.DateTime, default=datetime.utcnow)
    parameters = sa.Column(sa.JSON)  # Event parameters
    
    # Relationships
    contract = relationship('SmartContract', back_populates='events')
    
    def __repr__(self):
        return f'<SmartContractEvent {self.event_name} from {self.contract_id}>'