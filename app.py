"""
Agriverse Platform
A precision agriculture platform with Qnnex integration for secure data exchange
"""
import os
import logging
import markdown
from datetime import datetime, timedelta
from flask import Flask, jsonify, render_template, request, url_for, send_file, redirect, send_from_directory, abort, Response
from markupsafe import Markup
from weasyprint import HTML
import json
import io
from jinja2.exceptions import TemplateNotFound
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from sqlalchemy.orm import DeclarativeBase
from dotenv import load_dotenv
from utils.route_debugger import RouteDebugger, RouteDebuggerMiddleware

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define base class for SQLAlchemy models
class Base(DeclarativeBase):
    pass

# Initialize extensions
db = SQLAlchemy(model_class=Base)
migrate = Migrate()
jwt = JWTManager()

def create_app(test_config=None):
    """Create and configure the Flask application"""
    app = Flask(__name__)
    app.secret_key = os.environ.get("SESSION_SECRET", "dev_secret_key")
    
    # Configure database
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    # Configure JWT
    app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY", app.secret_key)
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=30)
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app)
    jwt.init_app(app)
    
    # Register blueprints
    from agriverse.api.routes import api_bp
    from agriverse.api.auth_routes import auth_bp
    from agriverse.api.analytics_routes import analytics_bp
    from agriverse.api.visualization_routes import viz_bp
    from agriverse.api.imagery_routes import imagery_bp
    from agriverse.api.imagery_analysis_routes import imagery_analysis_bp
    from agriverse.api.imagery_storage_routes import imagery_storage_bp
    from agriverse.api.imagery_processing_routes import imagery_processing_bp
    from agriverse.api.imagery_monitoring_routes import imagery_monitoring_bp
    from agriverse.qnnex_integration.routes import qnnex_bp
    
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(analytics_bp, url_prefix='/analytics')
    app.register_blueprint(viz_bp, url_prefix='/viz')
    app.register_blueprint(imagery_bp, url_prefix='/imagery')
    app.register_blueprint(imagery_analysis_bp, url_prefix='/imagery-analysis')
    app.register_blueprint(imagery_storage_bp, url_prefix='/imagery-storage')
    app.register_blueprint(imagery_processing_bp, url_prefix='/imagery-processing')
    app.register_blueprint(imagery_monitoring_bp, url_prefix='/imagery-monitoring')
    app.register_blueprint(qnnex_bp, url_prefix='/qnnex')
    
    # Health Tech CaaS API
    from health_tech_api import health_tech_bp
    app.register_blueprint(health_tech_bp)
    
    # IoT Gateway API
    from integrations.iot.api import iot_bp
    app.register_blueprint(iot_bp)
    
    # P2P Energy Transactions API
    from integrations.energy.api import energy_bp
    app.register_blueprint(energy_bp)
    
    # Blockchain Tokenization and Smart Contracts API
    from integrations.blockchain.api import token_bp, contract_bp
    app.register_blueprint(token_bp)
    app.register_blueprint(contract_bp)
    
    # Enhanced E-commerce API - Temporarily commenting out until models are properly set up
    # from integrations.ecommerce.api import (
    #     products_bp, channels_bp, subscriptions_bp, orders_bp,
    #     inventory_bp, recommendations_bp, social_bp, voice_bp, analytics_bp
    # )
    # app.register_blueprint(products_bp)
    # app.register_blueprint(channels_bp)
    # app.register_blueprint(subscriptions_bp)
    # app.register_blueprint(orders_bp)
    # app.register_blueprint(inventory_bp)
    # app.register_blueprint(recommendations_bp)
    # app.register_blueprint(social_bp)
    # app.register_blueprint(voice_bp)
    # app.register_blueprint(analytics_bp)
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith('/api/'):
            return jsonify({"error": "Not found"}), 404
        return render_template('404.html'), 404
    
    @app.errorhandler(500)
    def server_error(error):
        if request.path.startswith('/api/'):
            return jsonify({"error": "Internal server error"}), 500
        return render_template('404.html'), 500
    
    # Initialize Route Debugger
    route_debugger = RouteDebugger(app)
    # Wrap the app with the Route Debugger middleware to track route usage
    app.wsgi_app = RouteDebuggerMiddleware(app.wsgi_app, route_debugger)
    
    # Create database tables with retry logic
    with app.app_context():
        # Import models to ensure they're registered with SQLAlchemy
        from agriverse.models.base import Dataset, Analysis, User, ApiSubscription, QnnexIntegration
        from agriverse.models.agriculture import Farm, Field, Crop, SoilData, WeatherData, AgriculturalProduct
        from agriverse.models.qnnex import QnnexTransaction, QnnexDataSubscription, QnnexCapability, QnnexOrder
        from agriverse.models.imagery import SatelliteImage, FileChunk
        
        # Import new capability models
        # Defer import of models.ecommerce until the database is properly set up
        
        # Try to create tables with minimal retry to avoid blocking health checks
        try:
            db.create_all()
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.warning(f"Database initialization deferred - app will start but database operations may need retry. Error: {str(e)}")
        
        # Create admin user if not exists (with error handling)
        try:
            from werkzeug.security import generate_password_hash
            admin_user = User.query.filter_by(username='admin').first()
            if not admin_user:
                admin_user = User(
                    username='admin',
                    email='admin@agriverse.local',
                    password_hash=generate_password_hash('admin123'),
                    full_name='Admin User',
                    role='admin',
                    active=True
                )
                db.session.add(admin_user)
                db.session.commit()
                logger.info("Created admin user")
        except Exception as e:
            logger.warning(f"Could not create admin user: {str(e)}")
            
        logger.info("Application initialized successfully")
        
    # Add route debugger routes
    @app.route('/debug/routes', methods=['GET'])
    def route_debugger_page():
        """AI-powered route debugger with visual path mapping"""
        debug_route = request.args.get('debug_route')
        debug_info = None
        
        if debug_route:
            debug_info = route_debugger.debug_route(debug_route)
            
        # Generate comprehensive report
        report = route_debugger.generate_report()
        
        try:
            # Try to use the new, improved template
            return render_template('debug_routes.html')
        except:
            # Fallback to the old template if the new one isn't found
            return render_template('route_debugger.html', 
                                  total_routes=report['total_routes'],
                                  error_routes=report['error_routes'],
                                  route_map=report['route_map'],
                                  graph_image=report['graph_image'],
                                  missing_routes=report['missing_routes'],
                                  patterns=report['patterns'],
                                  debug_info=debug_info)
    
    @app.route('/debug/routes/api', methods=['GET'])
    def route_debugger_api():
        """API endpoint for route debugger data"""
        report = route_debugger.generate_report()
        # Remove graph image to reduce response size
        report.pop('graph_image', None)
        return jsonify(report)
    
    return app

# Create app instance
app = create_app()

# Add Markdown filter
@app.template_filter('markdown')
def markdown_filter(text):
    return Markup(markdown.markdown(text, extensions=['tables', 'fenced_code']))

# Health check endpoint - responds quickly without database access
@app.route('/health')
def health_check():
    """Quick health check endpoint for deployment"""
    return 'OK', 200

# Root route
@app.route('/')
def index():
    """Landing page for Agriverse"""
    # Handle health checks from any source (Replit, Cloud Run, etc.)
    user_agent = request.headers.get('User-Agent', '')
    accept_header = request.headers.get('Accept', '')
    
    # Quick response for health check probes
    if 'HealthCheck' in user_agent or 'kube-probe' in user_agent or 'Google-Cloud-Run' in user_agent:
        return 'OK', 200
    
    # Quick response for simple GET checks (no browser)
    if accept_header and 'text/html' not in accept_header and 'application/json' not in accept_header:
        return 'OK', 200
        
    return render_template('index.html')
    
# API status route
@app.route('/api/status')
def api_status():
    """API status endpoint"""
    return jsonify({
        "name": "Agriverse Platform",
        "version": "1.0.0",
        "status": "online",
        "timestamp": datetime.utcnow().isoformat()
    })

@app.route('/api/network/topology')
def network_topology_data():
    """API endpoint for network topology data with Pakistani city locations"""
    nodes = [
        { "id": "registry", "name": "Registry", "type": "registry", "url": "/registry", "active": True, 
         "city": "Islamabad", "country": "Pakistan" },
        { "id": "qap1", "name": "QAP 1", "type": "qap", "url": "/qap", "parent": "registry", "active": True, 
         "domain": "mobility", "city": "Karachi", "country": "Pakistan" },
        { "id": "qap2", "name": "QAP 2", "type": "qap", "url": "/qap", "parent": "registry", "active": True, 
         "domain": "food", "city": "Lahore", "country": "Pakistan" },
        { "id": "qap3", "name": "QAP 3", "type": "qap", "url": "/qap", "parent": "registry", "active": True, 
         "domain": "retail", "city": "Peshawar", "country": "Pakistan" },
        { "id": "qpp1", "name": "QPP 1", "type": "qpp", "url": "/qpp", "parent": "registry", "active": True, 
         "domain": "mobility", "city": "Faisalabad", "country": "Pakistan" },
        { "id": "qpp2", "name": "QPP 2", "type": "qpp", "url": "/qpp", "parent": "registry", "active": True, 
         "domain": "food", "city": "Rawalpindi", "country": "Pakistan" },
        { "id": "qpp3", "name": "QPP 3", "type": "qpp", "url": "/qpp", "parent": "registry", "active": True, 
         "domain": "retail", "city": "Multan", "country": "Pakistan" },
        { "id": "qpp4", "name": "QPP 4", "type": "qpp", "url": "/qpp", "parent": "registry", "active": True, 
         "domain": "healthcare", "city": "Quetta", "country": "Pakistan" },
        { "id": "qpp5", "name": "QPP 5", "type": "qpp", "url": "/qpp", "parent": "registry", "active": True, 
         "domain": "mobility", "city": "Sialkot", "country": "Pakistan" },
        { "id": "qpp6", "name": "QPP 6", "type": "qpp", "url": "/qpp", "parent": "registry", "active": True, 
         "domain": "finance", "city": "Hyderabad", "country": "Pakistan" }
    ]
    
    links = [
        { "source": "registry", "target": "qap1", "value": 1 },
        { "source": "registry", "target": "qap2", "value": 1 },
        { "source": "registry", "target": "qap3", "value": 1 },
        { "source": "registry", "target": "qpp1", "value": 1 },
        { "source": "registry", "target": "qpp2", "value": 1 },
        { "source": "registry", "target": "qpp3", "value": 1 },
        { "source": "registry", "target": "qpp4", "value": 1 },
        { "source": "registry", "target": "qpp5", "value": 1 },
        { "source": "registry", "target": "qpp6", "value": 1 },
        { "source": "qap1", "target": "qpp1", "value": 1 },
        { "source": "qap1", "target": "qpp5", "value": 1 },
        { "source": "qap2", "target": "qpp2", "value": 1 },
        { "source": "qap2", "target": "qpp4", "value": 1 },
        { "source": "qap3", "target": "qpp3", "value": 1 },
        { "source": "qap3", "target": "qpp6", "value": 1 }
    ]
    
    return jsonify({
        "nodes": nodes,
        "links": links
    })

@app.route('/imagery-upload')
def imagery_upload():
    """Satellite imagery upload interface"""
    return render_template('imagery_upload.html')

@app.route('/imagery-api')
def imagery_api_info():
    """Satellite imagery API documentation"""
    return render_template('imagery_api_info.html')

@app.route('/imagery-analysis')
def imagery_analysis():
    """Satellite imagery analysis interface"""
    return render_template('imagery_analysis.html')

@app.route('/imagery-monitoring')
def imagery_monitoring():
    """Satellite imagery monitoring dashboard"""
    return render_template('imagery_monitoring.html')

@app.route('/imagery-monitoring/metrics/summary')
def imagery_monitoring_metrics_summary():
    """Get summary metrics for imagery monitoring"""
    # In a real implementation, this would fetch data from a database
    data = {
        'total_tasks': 124,
        'completed_tasks': 98,
        'processing_tasks': 15,
        'failed_tasks': 11,
        'success_rate': 88.6,
        'average_processing_time': 372.5  # seconds
    }
    return jsonify(data)

@app.route('/imagery-monitoring/monitoring/dashboard')
def imagery_monitoring_dashboard_data():
    """Get dashboard data for imagery monitoring"""
    # In a real implementation, this would fetch data from a database
    data = {
        'recent_tasks': [
            {'id': 'task-1234', 'name': 'NDVI Analysis - Farm 12', 'status': 'completed', 'timestamp': '2025-05-05T08:30:45Z'},
            {'id': 'task-1235', 'name': 'Soil Moisture - Farm 8', 'status': 'processing', 'timestamp': '2025-05-05T09:15:22Z'},
            {'id': 'task-1236', 'name': 'Crop Health - Farm 23', 'status': 'completed', 'timestamp': '2025-05-05T07:45:10Z'},
            {'id': 'task-1237', 'name': 'Field Boundary - Farm 5', 'status': 'failed', 'timestamp': '2025-05-05T06:30:18Z'},
            {'id': 'task-1238', 'name': 'Weed Detection - Farm 17', 'status': 'completed', 'timestamp': '2025-05-05T08:55:33Z'}
        ],
        'alerts': [
            {'id': 'alert-876', 'type': 'system', 'message': 'Processing node 3 is experiencing high load', 'severity': 'warning'},
            {'id': 'alert-877', 'type': 'data', 'message': 'Cloud coverage exceeds threshold for Farm 14 imagery', 'severity': 'info'},
            {'id': 'alert-878', 'type': 'system', 'message': 'API rate limit approaching threshold', 'severity': 'info'},
            {'id': 'alert-879', 'type': 'data', 'message': 'Failed to process Farm 5 imagery due to format error', 'severity': 'error'}
        ]
    }
    return jsonify(data)

@app.route('/imagery-monitoring/metrics/tasks')
def imagery_monitoring_task_metrics():
    """Get detailed metrics for a specific task"""
    task_id = request.args.get('task_id', '')
    
    # In a real implementation, this would fetch data from a database based on task_id
    data = {
        'id': task_id,
        'name': 'NDVI Analysis - Farm 12',
        'status': 'completed',
        'started_at': '2025-05-05T08:15:22Z',
        'completed_at': '2025-05-05T08:30:45Z',
        'processing_time': 925,  # seconds
        'source_images': 8,
        'output_layers': 3,
        'resolution': '10m',
        'cloud_coverage': 12.4,  # percent
        'area_processed': 157.8,  # hectares
        'logs': [
            {'timestamp': '2025-05-05T08:15:22Z', 'level': 'INFO', 'message': 'Task started'},
            {'timestamp': '2025-05-05T08:16:05Z', 'level': 'INFO', 'message': 'Downloading source imagery'},
            {'timestamp': '2025-05-05T08:19:47Z', 'level': 'INFO', 'message': 'Running cloud mask algorithm'},
            {'timestamp': '2025-05-05T08:22:18Z', 'level': 'WARNING', 'message': 'Minor cloud coverage in NE quadrant'},
            {'timestamp': '2025-05-05T08:25:33Z', 'level': 'INFO', 'message': 'Computing NDVI indices'},
            {'timestamp': '2025-05-05T08:29:51Z', 'level': 'INFO', 'message': 'Generating output layers'},
            {'timestamp': '2025-05-05T08:30:45Z', 'level': 'INFO', 'message': 'Task completed successfully'}
        ]
    }
    return jsonify(data)

@app.route('/imagery-monitoring/alerts/clear')
def imagery_monitoring_clear_alerts():
    """Clear all alerts from the monitoring dashboard"""
    # In a real implementation, this would update a database
    return jsonify({'status': 'success', 'message': 'All alerts cleared successfully'})

@app.route('/qnnex-capabilities')
def qnnex_capabilities():
    """Qnnex Capabilities Whitepaper"""
    return render_template('qnnex_capabilities.html')

@app.route('/test-page')
def test_page():
    """Test page to verify template rendering"""
    return render_template('test_page.html')

@app.route('/qap-ui')
def qap_ui():
    """QAP user interface"""
    return render_template('qap.html')

@app.route('/qap')
def qap():
    """QAP simplified route"""
    return render_template('qap.html')
    
@app.route('/qpp-ui')
def qpp_ui():
    """QPP user interface"""
    return render_template('qpp.html')

@app.route('/qpp')
def qpp():
    """QPP simplified route"""
    return render_template('qpp.html')
    
@app.route('/registry-ui')
def registry_ui():
    """Registry user interface"""
    return render_template('registry.html')

@app.route('/registry')
def registry():
    """Registry simplified route"""
    return render_template('registry.html')
    
@app.route('/domain-management')
def domain_management():
    """Domain management interface"""
    return render_template('domain_management.html')
    
@app.route('/network-topology')
def network_topology():
    """Network topology visualization"""
    return render_template('network_topology.html')
    
@app.route('/integration')
def integration():
    """Integration documentation"""
    return render_template('integration.html')

@app.route('/integration/bi/dashboard')
def bi_dashboard():
    """Business Intelligence dashboard"""
    return render_template('dashboard_templates/bi_dashboard.html')

@app.route('/integration/ml/predict')
def ml_dashboard():
    """Machine Learning dashboard"""
    return render_template('dashboard_templates/ml_dashboard.html')

@app.route('/integration/nlp/analyze')
def nlp_dashboard():
    """NLP Engine dashboard"""
    return render_template('dashboard_templates/nlp_dashboard.html')

@app.route('/integration/blockchain/chain')
def blockchain_dashboard():
    """Blockchain dashboard"""
    return render_template('dashboard_templates/blockchain_dashboard.html')

@app.route('/integration/blockchain/tokens')
def blockchain_tokens_dashboard():
    """Blockchain tokenization dashboard"""
    return render_template('dashboard_templates/blockchain_tokens_dashboard.html')
    
@app.route('/integration/blockchain/contracts')
def blockchain_contracts_dashboard():
    """Smart contracts dashboard"""
    return render_template('dashboard_templates/blockchain_contracts_dashboard.html')

@app.route('/integration/security')
def security_dashboard():
    """Security dashboard"""
    return render_template('dashboard_templates/security_dashboard.html')

@app.route('/integration/api-gateway')
def api_gateway_dashboard():
    """API Gateway dashboard"""
    return render_template('dashboard_templates/api_gateway_dashboard.html')

@app.route('/integration/ecommerce')
def ecommerce_dashboard():
    """E-commerce Store Builder dashboard"""
    return render_template('dashboard_templates/ecommerce_dashboard.html')

@app.route('/integration/payments/dashboard')
def payments_dashboard():
    """Payments dashboard"""
    return render_template('dashboard_templates/payments_dashboard.html')

@app.route('/integration/payments/integration')
def payments_integration():
    """Payments integration"""
    return render_template('dashboard_templates/payments_integration.html')
    
@app.route('/integration/payments/methods')
def payment_methods():
    """Payment Methods"""
    return render_template('dashboard_templates/payment_methods.html')
    
@app.route('/integration/payments/payment_integration.html')
@app.route('/integration/payments/')
@app.route('/integration/payments')
def payment_integration_html():
    """Payment Integration HTML"""
    return render_template('payment_integration.html')
    
@app.route('/integration/payments/stripe-checkout')
def integration_stripe_checkout():
    """Stripe Checkout Integration"""
    product_name = request.args.get('product_name', 'Qnnex Service')
    amount = request.args.get('amount', '100.00')
    currency = request.args.get('currency', 'USD')
    return render_template('stripe_checkout.html', 
                          product_name=product_name, 
                          amount=amount, 
                          currency=currency)

@app.route('/integration/credit')
def credit_dashboard():
    """Credit Scoring dashboard"""
    return render_template('dashboard_templates/credit_dashboard.html')

@app.route('/integration/lending')
def lending_dashboard():
    """Lending Platform dashboard"""
    return render_template('dashboard_templates/lending_dashboard.html')

@app.route('/integration/insurance')
def insurance_dashboard():
    """Shipment Insurance dashboard"""
    return render_template('dashboard_templates/insurance_dashboard.html')

@app.route('/health-tech')
def health_tech_main():
    """Health Tech main page"""
    return render_template('health_tech/dashboard.html', now=datetime.utcnow())

@app.route('/integration/health-tech')
def health_tech_dashboard():
    """Health Tech Capability as a Service dashboard"""
    return render_template('health_tech/dashboard.html', now=datetime.utcnow())

@app.route('/integration/health-tech/gateway')
def health_tech_gateway():
    """Health Tech Integration Gateway"""
    return render_template('health_tech/gateway.html')

@app.route('/health-tech/integrations')
def health_tech_integrations_direct():
    """Health Tech Integrations (direct path)"""
    return redirect(url_for('health_tech_dashboard'))

@app.route('/health-tech/capabilities')
def health_tech_capabilities_direct():
    """Health Tech Capabilities (direct path)"""
    return redirect(url_for('health_tech_dashboard'))

@app.route('/health-tech/documentation')
def health_tech_documentation():
    """Health Tech Documentation"""
    return redirect(url_for('docs_health_tech_integration'))

@app.route('/health-tech/api-keys')
def health_tech_api_keys():
    """Health Tech API Keys"""
    return render_template('health_tech/api_keys.html')

@app.route('/health-tech/capabilities/create')
def health_tech_capabilities_create():
    """Health Tech Capabilities Create"""
    return render_template('health_tech/capabilities_create.html')

@app.route('/health-tech/support')
def health_tech_support():
    """Health Tech Support"""
    return render_template('health_tech/support.html')

@app.route('/health-tech/community')
def health_tech_community():
    """Health Tech Community"""
    return render_template('health_tech/community.html')

@app.route('/health-tech/status')
def health_tech_status():
    """Health Tech Status"""
    return render_template('health_tech/status.html')

@app.route('/health-tech/analytics')
def health_tech_analytics():
    """Health Tech Analytics"""
    return render_template('health_tech/analytics.html', 
                          title="Health Tech Analytics",
                          now=datetime.now())

@app.route('/health-tech/tutorials')
def health_tech_tutorials():
    """Health Tech Tutorials"""
    return render_template('health_tech/tutorials.html',
                          title="Health Tech Tutorials",
                          now=datetime.now())

@app.route('/health-tech/case-studies')
def health_tech_case_studies():
    """Health Tech Case Studies"""
    return render_template('health_tech/case_studies.html',
                          title="Health Tech Case Studies",
                          now=datetime.now())

@app.route('/health-tech/api-reference')
def health_tech_api_reference():
    """Health Tech API Reference"""
    return render_template('health_tech/api_reference.html',
                          title="Health Tech API Reference",
                          now=datetime.now())
                          
@app.route('/health-tech/documentation/api')
def health_tech_documentation_api():
    """Health Tech API Documentation"""
    return render_template('health_tech/documentation/api.html')
    
# Health Tech API endpoints
@app.route('/health-tech/api/patient-data')
def health_tech_api_patient_data():
    """Health Tech Patient Data API"""
    return render_template('health_tech/api/patient_data.html')
    
@app.route('/health-tech/api/appointments')
def health_tech_api_appointments():
    """Health Tech Appointments API"""
    return render_template('health_tech/api/appointments.html')
    
@app.route('/health-tech/api/clinical-data')
def health_tech_api_clinical_data():
    """Health Tech Clinical Data API"""
    return render_template('health_tech/api/clinical_data.html')
    
@app.route('/health-tech/api/claims-billing')
def health_tech_api_claims_billing():
    """Health Tech Claims & Billing API"""
    return render_template('health_tech/api/claims_billing.html')
    
@app.route('/health-tech/api/provider-directory')
def health_tech_api_provider_directory():
    """Health Tech Provider Directory API"""
    return render_template('health_tech/api/provider_directory.html')
    
@app.route('/health-tech/api/compliance')
def health_tech_api_compliance():
    """Health Tech Compliance API"""
    return render_template('health_tech/api/compliance.html')
    
@app.route('/health-tech/documentation/security')
def health_tech_documentation_security():
    """Health Tech Security Documentation"""
    return render_template('health_tech/documentation/security.html')
    
@app.route('/health-tech/documentation/sdk')
def health_tech_documentation_sdk():
    """Health Tech SDK Documentation"""
    return render_template('health_tech/documentation/sdk.html')
    
@app.route('/health-tech/documentation/compliance')
def health_tech_documentation_compliance():
    """Health Tech Compliance Documentation"""
    return render_template('health_tech/documentation/compliance.html')
    
# Health Tech Capabilities Routes
@app.route('/health-tech/capabilities/telemedicine')
def health_tech_capabilities_telemedicine():
    """Health Tech Telemedicine Capability"""
    return render_template('health_tech/capabilities/telemedicine.html')
    
@app.route('/health-tech/documentation/capabilities/telemedicine')
def health_tech_documentation_capabilities_telemedicine():
    """Health Tech Telemedicine Capability Documentation"""
    return render_template('health_tech/documentation/capabilities/telemedicine.html')
    
@app.route('/health-tech/capabilities/patient-management')
def health_tech_capabilities_patient_management():
    """Health Tech Patient Management Capability"""
    return render_template('health_tech/capabilities/patient_management.html')
    
@app.route('/health-tech/documentation/capabilities/patient-management')
def health_tech_documentation_capabilities_patient_management():
    """Health Tech Patient Management Capability Documentation"""
    return render_template('health_tech/documentation/capabilities/patient_management.html')
    
@app.route('/health-tech/capabilities/health-data')
def health_tech_capabilities_health_data():
    """Health Tech Health Data Capability"""
    return render_template('health_tech/capabilities/health_data.html')
    
@app.route('/health-tech/documentation/capabilities/health-data')
def health_tech_documentation_capabilities_health_data():
    """Health Tech Health Data Capability Documentation"""
    return render_template('health_tech/documentation/capabilities/health_data.html')
    
@app.route('/health-tech/capabilities/health-analytics')
def health_tech_capabilities_health_analytics():
    """Health Tech Health Analytics Capability"""
    return render_template('health_tech/capabilities/health_analytics.html')
    
@app.route('/health-tech/documentation/capabilities/health-analytics')
def health_tech_documentation_capabilities_health_analytics():
    """Health Tech Health Analytics Capability Documentation"""
    return render_template('health_tech/documentation/capabilities/health_analytics.html')
    
@app.route('/health-tech/capabilities/health-payments')
def health_tech_capabilities_health_payments():
    """Health Tech Health Payments Capability"""
    return render_template('health_tech/capabilities/health_payments.html')
    
@app.route('/health-tech/documentation/capabilities/health-payments')
def health_tech_documentation_capabilities_health_payments():
    """Health Tech Health Payments Capability Documentation"""
    return render_template('health_tech/documentation/capabilities/health_payments.html')

@app.route('/health-tech/events')
def health_tech_events():
    """Health Tech Events"""
    return render_template('health_tech/events.html',
                          title="Health Tech Events",
                          now=datetime.now())

@app.route('/api/docs')
def api_docs():
    """API Documentation"""
    return render_template('api_docs.html',
                          title="API Documentation",
                          now=datetime.now())

@app.route('/api-gateway')
def api_gateway():
    """API Gateway Information"""
    return render_template('api_gateway.html')

# Business Digitization Routes
@app.route('/integration/business-digitization')
def business_digitization_dashboard():
    """Business Digitization Capability as a Service dashboard"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())
    
# Business Digitization Documentation API Routes
@app.route('/business-digitization/documentation/api')
def business_digitization_documentation_api():
    """Business Digitization API Documentation"""
    return render_template('business_digitization/documentation/api.html')
    
@app.route('/business-digitization/documentation/api/rest')
def business_digitization_documentation_api_rest():
    """Business Digitization REST API Documentation"""
    return render_template('business_digitization/documentation/api_rest.html')
    
@app.route('/business-digitization/documentation/api/graphql')
def business_digitization_documentation_api_graphql():
    """Business Digitization GraphQL API Documentation"""
    return render_template('business_digitization/documentation/api_graphql.html')
    
@app.route('/business-digitization/documentation/api/webhooks')
def business_digitization_documentation_api_webhooks():
    """Business Digitization Webhooks Documentation"""
    return render_template('business_digitization/documentation/api_webhooks.html')
    
@app.route('/business-digitization/documentation/sdk')
def business_digitization_documentation_sdk():
    """Business Digitization SDK Documentation"""
    return render_template('business_digitization/documentation/sdk.html')
    
@app.route('/business-digitization/documentation/api-reference')
def business_digitization_documentation_api_reference():
    """Business Digitization API Reference"""
    return render_template('business_digitization/documentation/api_reference.html')
    
@app.route('/business-digitization/documentation/case-studies')
def business_digitization_documentation_case_studies():
    """Business Digitization Case Studies"""
    return render_template('business_digitization/documentation/case_studies.html')
    
@app.route('/business-digitization/documentation/presentations')
def business_digitization_documentation_presentations():
    """Business Digitization Presentations"""
    return render_template('business_digitization/documentation/presentations.html')
    
@app.route('/business-digitization/documentation/authentication')
def business_digitization_documentation_authentication():
    """Business Digitization Authentication Documentation"""
    return render_template('business_digitization/documentation/authentication.html')

@app.route('/integration/business-digitization/gateway')
def business_digitization_gateway():
    """Business Digitization Integration Gateway"""
    return render_template('business_digitization/gateway.html', now=datetime.utcnow())

@app.route('/integration/business-digitization/payments')
def business_digitization_payments():
    """Business Digitization Payments Integration"""
    return render_template('business_digitization/payments.html', now=datetime.utcnow())

@app.route('/business-digitization/integrations')
def business_digitization_integrations_direct():
    """Business Digitization Integrations (direct path)"""
    return redirect(url_for('business_digitization_dashboard'))

@app.route('/business-digitization/capabilities')
def business_digitization_capabilities_direct():
    """Business Digitization Capabilities (direct path)"""
    return redirect(url_for('business_digitization_dashboard'))

@app.route('/business-digitization/documentation')
def business_digitization_documentation():
    """Business Digitization Documentation"""
    return redirect(url_for('docs_business_digitization_integration'))
    
@app.route('/business-digitization/documentation/gateway')
def business_digitization_documentation_gateway():
    """Business Digitization Gateway Documentation"""
    return redirect(url_for('business_digitization_gateway'))
    
@app.route('/business-digitization/documentation/gateway/getting-started')
def business_digitization_documentation_gateway_getting_started():
    """Business Digitization Gateway Getting Started Guide"""
    return redirect(url_for('business_digitization_gateway'))
    
@app.route('/business-digitization/documentation/gateway/capabilities')
def business_digitization_documentation_gateway_capabilities():
    """Business Digitization Gateway Capabilities"""
    return redirect(url_for('business_digitization_gateway'))
    
@app.route('/business-digitization/documentation/gateway/integrations')
def business_digitization_documentation_gateway_integrations():
    """Business Digitization Gateway Integrations"""
    return redirect(url_for('business_digitization_gateway'))
    
@app.route('/business-digitization/documentation/gateway/auth')
def business_digitization_documentation_gateway_auth():
    """Business Digitization Gateway Authentication"""
    return redirect(url_for('business_digitization_gateway'))
    
@app.route('/business-digitization/documentation/gateway/analytics')
def business_digitization_documentation_gateway_analytics():
    """Business Digitization Gateway Analytics"""
    return redirect(url_for('business_digitization_gateway'))
    
@app.route('/business-digitization/documentation/gateway/config')
def business_digitization_documentation_gateway_config():
    """Business Digitization Gateway Configuration"""
    return redirect(url_for('business_digitization_gateway'))
    
@app.route('/business-digitization/documentation/gateway/monitoring')
def business_digitization_documentation_gateway_monitoring():
    """Business Digitization Gateway Monitoring"""
    return redirect(url_for('business_digitization_gateway'))

@app.route('/business-digitization/api-keys')
def business_digitization_api_keys():
    """Business Digitization API Keys"""
    return render_template('business_digitization/api_keys.html')

@app.route('/business-digitization/capabilities/create')
def business_digitization_capabilities_create():
    """Business Digitization Capabilities Create"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())

@app.route('/business-digitization/support')
def business_digitization_support():
    """Business Digitization Support"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())

@app.route('/business-digitization/community')
def business_digitization_community():
    """Business Digitization Community"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())

@app.route('/business-digitization/contact')
def business_digitization_contact():
    """Business Digitization Contact"""
    return render_template('business_digitization/contact.html', now=datetime.utcnow())

@app.route('/business-digitization/status')
def business_digitization_status():
    """Business Digitization Status"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())
    
@app.route('/business-digitization/subscription')
def business_digitization_subscription():
    """Business Digitization Subscription"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())
    
@app.route('/business-digitization/training')
def business_digitization_training():
    """Business Digitization Training"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())
    
@app.route('/business-digitization/events')
def business_digitization_events():
    """Business Digitization Events"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())
    
@app.route('/business-digitization/news')
def business_digitization_news():
    """Business Digitization News"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())
    
@app.route('/business-digitization/register')
def business_digitization_register():
    """Business Digitization Registration"""
    return render_template('business_digitization/dashboard.html', now=datetime.utcnow())
    
# Route already defined elsewhere
# @app.route('/business-digitization/integrations')
# def business_digitization_integrations():
#     """Business Digitization Integrations"""
#     return render_template('business_digitization/dashboard.html', now=datetime.utcnow())

@app.route('/business-digitization/documentation/guides/user-guide')
def business_digitization_user_guide():
    """Business Digitization User Guide"""
    return render_template('business_digitization/user_guide.html')

@app.route('/business-digitization/documentation/guides/developer-guide')
def business_digitization_developer_guide():
    """Business Digitization Developer Guide"""
    return render_template('business_digitization/documentation/guides/developer_guide.html')
    
# Business Digitization Capabilities Routes
@app.route('/business-digitization/capabilities/business-intelligence')
def business_digitization_capabilities_bi():
    """Business Digitization Business Intelligence Capability"""
    return render_template('business_digitization/capabilities/business_intelligence.html')
    
@app.route('/business-digitization/documentation/capabilities/business-intelligence')
def business_digitization_documentation_capabilities_bi():
    """Business Digitization Business Intelligence Capability Documentation"""
    return render_template('business_digitization/documentation/capabilities/business_intelligence.html')
    
@app.route('/business-digitization/capabilities/process-automation')
def business_digitization_capabilities_process_automation():
    """Business Digitization Process Automation Capability"""
    return render_template('business_digitization/capabilities/process_automation.html')
    
@app.route('/business-digitization/documentation/capabilities/process-automation')
def business_digitization_documentation_capabilities_process_automation():
    """Business Digitization Process Automation Capability Documentation"""
    return render_template('business_digitization/documentation/capabilities/process_automation.html')
    
@app.route('/business-digitization/capabilities/ecommerce-solutions')
def business_digitization_capabilities_ecommerce():
    """Business Digitization E-commerce Solutions Capability"""
    return render_template('business_digitization/capabilities/ecommerce_solutions.html')
    
@app.route('/business-digitization/documentation/capabilities/ecommerce-solutions')
def business_digitization_documentation_capabilities_ecommerce():
    """Business Digitization E-commerce Solutions Capability Documentation"""
    return render_template('business_digitization/documentation/capabilities/ecommerce_solutions.html')
    
@app.route('/business-digitization/capabilities/crm-integration')
def business_digitization_capabilities_crm():
    """Business Digitization CRM Integration Capability"""
    return render_template('business_digitization/capabilities/crm_integration.html')
    
@app.route('/business-digitization/documentation/capabilities/crm-integration')
def business_digitization_documentation_capabilities_crm():
    """Business Digitization CRM Integration Capability Documentation"""
    return render_template('business_digitization/documentation/capabilities/crm_integration.html')
    
@app.route('/business-digitization/capabilities/digital-marketing')
def business_digitization_capabilities_digital_marketing():
    """Business Digitization Digital Marketing Capability"""
    return render_template('business_digitization/capabilities/digital_marketing.html')
    
@app.route('/business-digitization/documentation/capabilities/digital-marketing')
def business_digitization_documentation_capabilities_digital_marketing():
    """Business Digitization Digital Marketing Capability Documentation"""
    return render_template('business_digitization/documentation/capabilities/digital_marketing.html')
    
@app.route('/business-digitization/capabilities/cybersecurity')
def business_digitization_capabilities_cybersecurity():
    """Business Digitization Cybersecurity Capability"""
    return render_template('business_digitization/capabilities/cybersecurity.html')
    
@app.route('/business-digitization/documentation/capabilities/cybersecurity')
def business_digitization_documentation_capabilities_cybersecurity():
    """Business Digitization Cybersecurity Capability Documentation"""
    return render_template('business_digitization/documentation/capabilities/cybersecurity.html')

# Urban & Cleantech Routes
@app.route('/integration/urban-cleantech')
def urban_cleantech_dashboard():
    """Urban & Cleantech Capability as a Service dashboard"""
    return render_template('urban_cleantech/dashboard.html', now=datetime.utcnow())

@app.route('/integration/urban-cleantech/gateway')
def urban_cleantech_gateway():
    """Urban & Cleantech Integration Gateway"""
    return render_template('urban_cleantech/gateway.html', now=datetime.utcnow())
    
@app.route('/integration/urban-cleantech/gateway/sensors')
def urban_cleantech_gateway_sensors():
    """Urban & Cleantech Sensors Gateway"""
    return render_template('urban_cleantech/gateway_sensors.html', now=datetime.utcnow())

@app.route('/urban-cleantech/integrations')
def urban_cleantech_integrations_direct():
    """Urban & Cleantech Integrations (direct path)"""
    return redirect(url_for('urban_cleantech_dashboard'))

@app.route('/urban-cleantech/capabilities')
def urban_cleantech_capabilities_direct():
    """Urban & Cleantech Capabilities (direct path)"""
    return redirect(url_for('urban_cleantech_dashboard'))

@app.route('/urban-cleantech/documentation')
def urban_cleantech_documentation():
    """Urban & Cleantech Documentation"""
    return render_template('urban_cleantech/documentation.html')
    
# Urban & Cleantech Documentation API Routes
@app.route('/urban-cleantech/documentation/api')
def urban_cleantech_documentation_api():
    """Urban & Cleantech API Documentation"""
    return render_template('urban_cleantech/documentation/api.html')
    
@app.route('/urban-cleantech/documentation/api/rest')
def urban_cleantech_documentation_api_rest():
    """Urban & Cleantech REST API Documentation"""
    return render_template('urban_cleantech/documentation/api_rest.html')
    
@app.route('/urban-cleantech/documentation/api/graphql')
def urban_cleantech_documentation_api_graphql():
    """Urban & Cleantech GraphQL API Documentation"""
    return render_template('urban_cleantech/documentation/api_graphql.html')
    
@app.route('/urban-cleantech/documentation/api/webhooks')
def urban_cleantech_documentation_api_webhooks():
    """Urban & Cleantech Webhooks Documentation"""
    return render_template('urban_cleantech/documentation/api_webhooks.html')
    
# This route is redefined with more functionality below
# @app.route('/urban-cleantech/documentation/sdk')
# def urban_cleantech_documentation_sdk_original():
#     """Urban & Cleantech SDK Documentation"""
#     return render_template('urban_cleantech/documentation/sdk.html')
    
# This route is redefined with more functionality below
# @app.route('/urban-cleantech/documentation/api-reference')
# def urban_cleantech_documentation_api_reference_original():
#     """Urban & Cleantech API Reference"""
#     return render_template('urban_cleantech/documentation/api_reference.html')
    
@app.route('/urban-cleantech/documentation/gateway')
def urban_cleantech_documentation_gateway():
    """Urban & Cleantech Gateway Documentation"""
    return redirect(url_for('urban_cleantech_gateway'))

@app.route('/urban-cleantech/documentation/gateway/smart-city')
def urban_cleantech_documentation_gateway_smart_city():
    """Urban & Cleantech Smart City Documentation"""
    return redirect(url_for('urban_cleantech_gateway'))
    
@app.route('/urban-cleantech/documentation/gateway/cleantech')
def urban_cleantech_documentation_gateway_cleantech():
    """Urban & Cleantech Cleantech Documentation"""
    return redirect(url_for('urban_cleantech_gateway'))
    
@app.route('/urban-cleantech/documentation/gateway/auth')
def urban_cleantech_documentation_gateway_auth():
    """Urban & Cleantech Auth Documentation"""
    return redirect(url_for('urban_cleantech_gateway'))
    
@app.route('/urban-cleantech/documentation/gateway/energy')
def urban_cleantech_documentation_gateway_energy():
    """Urban & Cleantech Energy Documentation"""
    return redirect(url_for('urban_cleantech_gateway'))
    
@app.route('/urban-cleantech/documentation/gateway/analytics')
def urban_cleantech_documentation_gateway_analytics():
    """Urban & Cleantech Analytics Documentation"""
    return redirect(url_for('urban_cleantech_gateway'))
    
@app.route('/urban-cleantech/documentation/gateway/blockchain')
def urban_cleantech_documentation_gateway_blockchain():
    """Urban & Cleantech Blockchain Documentation"""
    return redirect(url_for('urban_cleantech_gateway'))

@app.route('/urban-cleantech/api-keys')
def urban_cleantech_api_keys():
    """Urban & Cleantech API Keys"""
    return render_template('urban_cleantech/api_keys.html')

@app.route('/urban-cleantech/capabilities/create')
def urban_cleantech_capabilities_create():
    """Urban & Cleantech Capabilities Create"""
    return render_template('urban_cleantech/capabilities_create.html')

@app.route('/urban-cleantech/support')
def urban_cleantech_support():
    """Urban & Cleantech Support"""
    return render_template('urban_cleantech/support.html')

@app.route('/urban-cleantech/community')
def urban_cleantech_community():
    """Urban & Cleantech Community"""
    return render_template('urban_cleantech/community.html')

@app.route('/urban-cleantech/status')
def urban_cleantech_status():
    """Urban & Cleantech Status"""
    return render_template('urban_cleantech/status.html')

@app.route('/urban-cleantech/user-guide')
def urban_cleantech_user_guide():
    """Urban & Cleantech User Guide"""
    return render_template('urban_cleantech/user_guide.html')

@app.route('/urban-cleantech/developer-guide')
def urban_cleantech_developer_guide():
    """Urban & Cleantech Developer Guide"""
    return render_template('urban_cleantech/developer_guide.html')
    
# Urban & Cleantech Capabilities Routes
@app.route('/urban-cleantech/capabilities/smart-city')
def urban_cleantech_capabilities_smart_city():
    """Urban & Cleantech Smart City Capability"""
    return render_template('urban_cleantech/capabilities/smart_city.html')
    
@app.route('/urban-cleantech/documentation/capabilities/smart-city')
def urban_cleantech_documentation_capabilities_smart_city():
    """Urban & Cleantech Smart City Capability Documentation"""
    return render_template('urban_cleantech/documentation/capabilities/smart_city.html')
    
@app.route('/urban-cleantech/capabilities/cleantech')
def urban_cleantech_capabilities_cleantech():
    """Urban & Cleantech Cleantech Capability"""
    return render_template('urban_cleantech/capabilities/cleantech.html')
    
@app.route('/urban-cleantech/documentation/capabilities/cleantech')
def urban_cleantech_documentation_capabilities_cleantech():
    """Urban & Cleantech Cleantech Capability Documentation"""
    return render_template('urban_cleantech/documentation/capabilities/cleantech.html')
    
@app.route('/urban-cleantech/capabilities/energy')
def urban_cleantech_capabilities_energy():
    """Urban & Cleantech Energy Capability"""
    return render_template('urban_cleantech/capabilities/energy.html')
    
@app.route('/urban-cleantech/documentation/capabilities/energy')
def urban_cleantech_documentation_capabilities_energy():
    """Urban & Cleantech Energy Capability Documentation"""
    return render_template('urban_cleantech/documentation/capabilities/energy.html')

@app.route('/integration/supply-chain')
def supply_chain_dashboard():
    """Supply Chain Management dashboard"""
    return render_template('dashboard_templates/supply_chain_dashboard.html')
    
@app.route('/integration/iot-gateway')
def iot_gateway_dashboard():
    """IoT Gateway dashboard"""
    return render_template('dashboard_templates/iot_gateway_dashboard.html')
    
@app.route('/integration/energy')
def energy_dashboard():
    """P2P Energy Transactions dashboard"""
    return render_template('dashboard_templates/energy_dashboard.html')
    
@app.route('/blogs')
def blogs():
    """Blogs and articles"""
    # Get blog category filter if provided
    category = request.args.get('category', None)
    
    # Sample blog data 
    all_blogs = [
        {
            'id': 1,
            'title': 'Introducing Qnnex: The Future of Digital Commerce Networks',
            'slug': 'introducing-qnnex-platform',
            'summary': 'Qnnex is revolutionizing digital commerce by enabling seamless transactions across platforms. This article introduces the core concepts and architecture behind the Qnnex platform.',
            'author': 'Qnnex Team',
            'category': 'Qnnex',
            'cover_image': 'images/blogs/qnnex-intro.jpg',
            'created_at': datetime.utcnow() - timedelta(days=5),
            'views': 423,
            'featured': True,
        },
        {
            'id': 2,
            'title': 'Quest Program: Building Pakistan\'s Digital Future',
            'slug': 'quest-program-digital-future',
            'summary': 'The Quest Program is creating standardized frameworks across seven innovation domains to accelerate Pakistan\'s digital transformation. Learn how these frameworks will shape the future.',
            'author': 'Quest Program Team',
            'category': 'Quest',
            'cover_image': 'images/blogs/quest-program.jpg',
            'created_at': datetime.utcnow() - timedelta(days=8),
            'views': 387,
            'featured': True,
        },
        {
            'id': 3,
            'title': 'Agriverse + Qnnex: Transforming Agricultural Data Exchange',
            'slug': 'agriverse-qnnex-integration',
            'summary': 'The integration of Agriverse with Qnnex creates unprecedented opportunities for agricultural data exchange and market connectivity. This article explains how this integration works and its benefits.',
            'author': 'Agriverse Team',
            'category': 'Agriverse',
            'cover_image': 'images/blogs/agriverse-qnnex.jpg',
            'created_at': datetime.utcnow() - timedelta(days=12),
            'views': 256,
            'featured': True,
        },
        {
            'id': 4,
            'title': 'Technical Deep Dive: Qnnex Architecture',
            'slug': 'qnnex-technical-architecture',
            'summary': 'A detailed technical exploration of the Qnnex platform architecture, including its microservices design, security model, and scalability features.',
            'author': 'Qnnex Engineering',
            'category': 'Technical',
            'created_at': datetime.utcnow() - timedelta(days=15),
            'views': 198,
            'featured': False,
        },
        {
            'id': 5,
            'title': 'Business Benefits of Joining the Qnnex Network',
            'slug': 'business-benefits-qnnex',
            'summary': 'Discover how businesses can benefit from joining the Qnnex network, including expanded market reach, reduced integration costs, and enhanced customer experiences.',
            'author': 'Business Development Team',
            'category': 'Business',
            'created_at': datetime.utcnow() - timedelta(days=18),
            'views': 312,
            'featured': False,
        },
        {
            'id': 6,
            'title': 'Case Study: National Agricultural Market Transformation',
            'slug': 'case-study-agriculture-market',
            'summary': 'A detailed case study on how the Agriverse platform, integrated with Qnnex, has transformed agricultural markets by connecting farmers directly with buyers nationwide.',
            'author': 'Research Team',
            'category': 'Case-Studies',
            'created_at': datetime.utcnow() - timedelta(days=22),
            'views': 175,
            'featured': False,
        },
    ]
    
    # Filter blogs by category if specified
    if category:
        blogs_list = [blog for blog in all_blogs if blog['category'] == category]
    else:
        blogs_list = all_blogs
        
    # Separate featured blogs
    featured_blogs = [blog for blog in all_blogs if blog.get('featured', False)]
    
    return render_template('blogs.html', 
                          blogs=blogs_list, 
                          featured_blogs=featured_blogs)
                          
@app.route('/blogs/<int:blog_id>')
def blog_detail(blog_id):
    """Individual blog article page"""
    # Sample blog data (same as above)
    all_blogs = [
        {
            'id': 1,
            'title': 'Introducing Qnnex: The Future of Digital Commerce Networks',
            'slug': 'introducing-qnnex-platform',
            'summary': 'Qnnex is revolutionizing digital commerce by enabling seamless transactions across platforms. This article introduces the core concepts and architecture behind the Qnnex platform.',
            'content': """
            <p>In today's digital landscape, businesses face unprecedented challenges in connecting with customers across diverse platforms and marketplaces. Qnnex was created to address this fragmentation by providing a standardized protocol for digital commerce networks.</p>
            
            <h3>The Vision Behind Qnnex</h3>
            <p>Qnnex was conceived as part of the broader Quest Program, with a vision to create interoperable digital frameworks that transcend traditional boundaries. By establishing a common language for digital commerce, Qnnex enables seamless interactions between buyers, sellers, and service providers regardless of their underlying platforms.</p>
            
            <p>At its core, Qnnex is built on three foundational principles:</p>
            <ul>
                <li><strong>Open Standards</strong>: All Qnnex specifications are open and freely available, encouraging widespread adoption and community-driven innovation.</li>
                <li><strong>Protocol-First Design</strong>: Rather than focusing on specific implementations, Qnnex defines communication protocols that can be implemented in any programming language or technology stack.</li>
                <li><strong>Domain Adaptability</strong>: While providing a common core, Qnnex can be extended with domain-specific capabilities for specialized industries like agriculture, healthcare, or manufacturing.</li>
            </ul>
            
            <h3>Technical Architecture</h3>
            <p>Qnnex employs a microservices architecture built around three core components:</p>
            <ul>
                <li><strong>QAP (Qnnex Application Platform)</strong>: The consumer-facing component that initiates transactions and presents options to end-users.</li>
                <li><strong>QPP (Qnnex Provider Platform)</strong>: The supplier-facing component that processes requests and provides products or services.</li>
                <li><strong>Registry</strong>: A decentralized directory that facilitates discovery and authentication between QAPs and QPPs.</li>
            </ul>
            
            <p>This architecture enables high performance with support for over 30,000 transactions per second while maintaining sub-100ms latencies. The decentralized approach ensures no single point of failure and allows for unlimited horizontal scaling.</p>
            
            <h3>Real-World Applications</h3>
            <p>Qnnex is already transforming digital commerce across multiple sectors:</p>
            <ul>
                <li><strong>Retail</strong>: Enabling seamless product discovery and purchasing across multiple marketplaces</li>
                <li><strong>Mobility</strong>: Connecting transportation providers for multi-modal journey planning</li>
                <li><strong>Agriculture</strong>: Facilitating farm-to-market connections and agricultural data exchange</li>
                <li><strong>Healthcare</strong>: Streamlining appointment booking and healthcare service discovery</li>
            </ul>
            
            <h3>Getting Started with Qnnex</h3>
            <p>Businesses can join the Qnnex ecosystem in one of two ways:</p>
            <ul>
                <li>Implementing a QAP to offer Qnnex-enabled services to your customers</li>
                <li>Implementing a QPP to make your products or services available through the Qnnex network</li>
            </ul>
            
            <p>The Qnnex developer portal provides comprehensive documentation, SDKs for popular programming languages, and a sandbox environment for testing your implementations before going live.</p>
            
            <h3>The Road Ahead</h3>
            <p>The Qnnex platform continues to evolve with upcoming features including enhanced security protocols, artificial intelligence integrations, and expanded domain-specific capabilities. By joining the Qnnex ecosystem today, businesses position themselves at the forefront of the digital commerce revolution.</p>
            """,
            'author': 'Qnnex Team',
            'category': 'Qnnex',
            'cover_image': 'images/blogs/qnnex-intro.jpg',
            'created_at': datetime.utcnow() - timedelta(days=5),
            'views': 423,
            'featured': True,
        },
        {
            'id': 2,
            'title': 'Quest Program: Building Pakistan\'s Digital Future',
            'slug': 'quest-program-digital-future',
            'summary': 'The Quest Program is creating standardized frameworks across seven innovation domains to accelerate Pakistan\'s digital transformation. Learn how these frameworks will shape the future.',
            'content': """
            <p>The Quest Program represents a transformative nationwide initiative to accelerate Pakistan's digital evolution through the development of standardized frameworks across seven critical innovation domains.</p>
            
            <h3>The Genesis of Quest</h3>
            <p>Launched under the National Science & Technology Park (NSTP), the Quest Program was conceived to address fundamental challenges in Pakistan's digital ecosystem: fragmentation, redundancy, and limited interoperability. By creating standardized frameworks and digital infrastructure, Quest aims to dramatically reduce the cost and complexity of digital innovation while enabling unprecedented collaboration.</p>
            
            <h3>Seven Domains of Innovation</h3>
            <p>The Quest Program focuses on creating frameworks in seven strategic domains:</p>
            
            <h4>1. Business Digitization</h4>
            <p>Establishing standards for e-commerce, digital payments, and business process automation that enable businesses of all sizes to participate in the digital economy with minimal technical overhead.</p>
            
            <h4>2. Agri Digitization</h4>
            <p>Creating frameworks for agricultural data exchange, precision farming systems, and farm-to-market platforms that enhance productivity and reduce waste across the agricultural value chain.</p>
            
            <h4>3. Health Tech</h4>
            <p>Developing interoperable standards for electronic health records, telemedicine, and healthcare service discovery to improve healthcare access and outcomes nationwide.</p>
            
            <h4>4. Urban Solutions</h4>
            <p>Building frameworks for smart city infrastructure, urban mobility, and public service digitization that enhance quality of life and resource efficiency in urban centers.</p>
            
            <h4>5. Applied Robotics</h4>
            <p>Establishing standards for robotic process automation, industrial robotics, and human-robot interaction that accelerate adoption of automation technologies across sectors.</p>
            
            <h4>6. Digital Experiences</h4>
            <p>Creating frameworks for immersive technologies, digital content platforms, and interactive experiences that enable rich digital engagement for education, entertainment, and commerce.</p>
            
            <h4>7. Manufacturing Innovations</h4>
            <p>Developing standards for Industry 4.0 technologies, digital supply chains, and smart manufacturing systems that enhance competitiveness in global manufacturing.</p>
            
            <h3>Implementation Approach</h3>
            <p>The Quest Program employs a collaborative, ecosystem-oriented approach to framework development:</p>
            <ul>
                <li><strong>Inclusive Stakeholder Engagement</strong>: Bringing together government, industry, academia, and startups to ensure frameworks address real-world needs.</li>
                <li><strong>Open Standards</strong>: All frameworks are developed as open standards with transparent governance processes.</li>
                <li><strong>Reference Implementations</strong>: Each framework includes reference implementations to accelerate adoption.</li>
                <li><strong>Digital Sandboxes</strong>: Providing testing environments where innovations can be developed and validated against Quest standards.</li>
                <li><strong>Skills Development</strong>: Building human capacity through training programs aligned with Quest frameworks.</li>
            </ul>
            
            <h3>Economic and Social Impact</h3>
            <p>The Quest Program is projected to deliver substantial economic and social benefits:</p>
            <ul>
                <li>Contribution of up to 4.5% to GDP growth over the next decade</li>
                <li>Creation of 125,000+ direct jobs and 275,000+ indirect jobs</li>
                <li>Attraction of $5.2 billion in foreign direct investment</li>
                <li>Reduction of digital divide between urban and rural areas by 65%</li>
                <li>Improvement of government service accessibility by 75%</li>
            </ul>
            
            <h3>Join the Quest Journey</h3>
            <p>The Quest Program invites organizations and individuals to participate in this transformative journey:</p>
            <ul>
                <li><strong>For Businesses</strong>: Adopt Quest frameworks to reduce development costs and access new markets</li>
                <li><strong>For Developers</strong>: Build on Quest standards to create interoperable applications with broader reach</li>
                <li><strong>For Investors</strong>: Identify investment opportunities in the growing Quest ecosystem</li>
                <li><strong>For Academics</strong>: Contribute to framework development and align research with national priorities</li>
            </ul>
            
            <p>By establishing common digital foundations, the Quest Program is creating a future where innovation can flourish, businesses can grow, and all citizens can participate in the digital economy.</p>
            """,
            'author': 'Quest Program Team',
            'category': 'Quest',
            'cover_image': 'images/blogs/quest-program.jpg',
            'created_at': datetime.utcnow() - timedelta(days=8),
            'views': 387,
            'featured': True,
        },
        {
            'id': 3,
            'title': 'Agriverse + Qnnex: Transforming Agricultural Data Exchange',
            'slug': 'agriverse-qnnex-integration',
            'summary': 'The integration of Agriverse with Qnnex creates unprecedented opportunities for agricultural data exchange and market connectivity. This article explains how this integration works and its benefits.',
            'content': """
            <p>The integration of the Agriverse platform with Qnnex protocol represents a landmark development in agricultural digitization, creating a seamless connection between agricultural data services and the broader digital economy.</p>
            
            <h3>The Agricultural Data Challenge</h3>
            <p>Agriculture has historically suffered from data fragmentation and limited connectivity. Farmers, service providers, and agricultural businesses have operated in isolated data environments, preventing the full realization of precision agriculture's potential. The Agriverse platform was developed to address these challenges by providing comprehensive agricultural data management capabilities.</p>
            
            <h3>Bridging Agriculture and Digital Commerce</h3>
            <p>The integration with Qnnex extends Agriverse's capabilities by:</p>
            <ul>
                <li><strong>Enabling data exchange</strong> between Agriverse and other digital platforms across sectors</li>
                <li><strong>Creating market connectivity</strong> that links agricultural producers directly with buyers, processors, and service providers</li>
                <li><strong>Facilitating service discovery</strong> for agricultural stakeholders seeking specialized services</li>
                <li><strong>Supporting traceability</strong> across the entire agricultural value chain</li>
            </ul>
            
            <h3>Technical Implementation</h3>
            <p>The integration was achieved through the development of specialized adapters that translate between Agriverse's agricultural data models and Qnnex's commerce protocols:</p>
            
            <h4>Agriverse QPP (Qnnex Provider Platform) Components:</h4>
            <ul>
                <li><strong>Farm Registry Service</strong>: Exposes farm and field data through the Qnnex protocol</li>
                <li><strong>Crop Management Service</strong>: Enables access to crop planning and monitoring data</li>
                <li><strong>Agricultural Product Catalog</strong>: Makes farm products discoverable and transactable across the Qnnex network</li>
                <li><strong>Imagery Analysis Service</strong>: Provides satellite image analysis capabilities as a service to Qnnex applications</li>
            </ul>
            
            <h4>Agriverse QAP (Qnnex Application Platform) Components:</h4>
            <ul>
                <li><strong>Input Discovery Module</strong>: Helps farmers find agricultural inputs (seeds, fertilizers, etc.) across the Qnnex network</li>
                <li><strong>Service Provider Connector</strong>: Connects farmers with equipment rentals, transportation, and other agricultural services</li>
                <li><strong>Market Access Module</strong>: Enables farmers to discover buyers and marketplaces for their products</li>
            </ul>
            
            <h3>Real-World Applications</h3>
            <p>The Agriverse-Qnnex integration is already enabling new use cases:</p>
            
            <h4>1. Precision Input Procurement</h4>
            <p>Farmers can now use Agriverse's soil analysis and crop planning tools to generate precise input requirements, which are automatically matched with suppliers across the Qnnex network to find the best products at competitive prices.</p>
            
            <h4>2. Data-Driven Crop Marketing</h4>
            <p>Agricultural products can now be marketed with verified data on growing conditions, inputs used, and quality parameters, enabling premium pricing for quality-conscious buyers and supporting sustainability certifications.</p>
            
            <h4>3. Equipment-as-a-Service</h4>
            <p>Farmers can discover and book specialized agricultural equipment through the Qnnex network based on their specific field and crop requirements as defined in Agriverse.</p>
            
            <h4>4. Imagery-Based Insurance</h4>
            <p>Insurance providers can access Agriverse's satellite imagery analysis through the Qnnex protocol to offer precision crop insurance products with automated damage assessment.</p>
            
            <h3>Impact and Benefits</h3>
            <p>The integration delivers significant benefits to agricultural stakeholders:</p>
            <ul>
                <li><strong>For Farmers</strong>: Expanded market access, better input prices, and access to specialized services</li>
                <li><strong>For Agribusinesses</strong>: Improved supply chain visibility, quality verification, and customer targeting</li>
                <li><strong>For Service Providers</strong>: Wider customer reach and data-informed service development</li>
                <li><strong>For Policymakers</strong>: Enhanced agricultural sector visibility and better-informed policy decisions</li>
            </ul>
            
            <h3>Future Directions</h3>
            <p>The Agriverse-Qnnex integration continues to evolve with upcoming capabilities including:</p>
            <ul>
                <li>AI-powered crop yield prediction and quality forecasting</li>
                <li>Blockchain-based traceability for premium agricultural products</li>
                <li>IoT device integration for real-time field monitoring and automated service triggering</li>
                <li>Cross-border agricultural trade facilitation</li>
            </ul>
            
            <p>This transformative integration demonstrates how domain-specific platforms like Agriverse can leverage interoperability protocols like Qnnex to create unprecedented value for their users while contributing to broader digital ecosystem development.</p>
            """,
            'author': 'Agriverse Team',
            'category': 'Agriverse',
            'cover_image': 'images/blogs/agriverse-qnnex.jpg',
            'created_at': datetime.utcnow() - timedelta(days=12),
            'views': 256,
            'featured': True,
        },
        {
            'id': 4,
            'title': 'Technical Deep Dive: Qnnex Architecture',
            'slug': 'qnnex-technical-architecture',
            'summary': 'A detailed technical exploration of the Qnnex platform architecture, including its microservices design, security model, and scalability features.',
            'author': 'Qnnex Engineering',
            'category': 'Technical',
            'created_at': datetime.utcnow() - timedelta(days=15),
            'views': 198,
            'featured': False,
        },
        {
            'id': 5,
            'title': 'Business Benefits of Joining the Qnnex Network',
            'slug': 'business-benefits-qnnex',
            'summary': 'Discover how businesses can benefit from joining the Qnnex network, including expanded market reach, reduced integration costs, and enhanced customer experiences.',
            'author': 'Business Development Team',
            'category': 'Business',
            'created_at': datetime.utcnow() - timedelta(days=18),
            'views': 312,
            'featured': False,
        },
        {
            'id': 6,
            'title': 'Case Study: National Agricultural Market Transformation',
            'slug': 'case-study-agriculture-market',
            'summary': 'A detailed case study on how the Agriverse platform, integrated with Qnnex, has transformed agricultural markets by connecting farmers directly with buyers nationwide.',
            'author': 'Research Team',
            'category': 'Case-Studies',
            'created_at': datetime.utcnow() - timedelta(days=22),
            'views': 175,
            'featured': False,
        },
    ]
    
    # Find the blog with the matching ID
    blog = next((b for b in all_blogs if b['id'] == blog_id), None)
    
    if not blog:
        return render_template('404.html'), 404
        
    # Get related blogs (same category, excluding current blog)
    related_blogs = [b for b in all_blogs if b['category'] == blog.get('category') and b['id'] != blog_id][:3]
    
    return render_template('blog_detail.html', blog=blog, related_blogs=related_blogs)
    
@app.route('/qnnex-revolution')
def qnnex_revolution():
    """Qnnex revolution information"""
    return render_template('qnnex_revolution.html')
    
@app.route('/stripe-checkout')
def stripe_checkout():
    """Stripe checkout page"""
    return render_template('stripe_checkout.html')
    
@app.route('/signup')
def signup():
    """User signup page"""
    return render_template('signup.html')

@app.route('/login')
def login():
    """User login page"""
    return render_template('login.html')

@app.route('/terms')
def terms():
    """Terms of Service page"""
    return render_template('terms.html')

@app.route('/privacy')
def privacy():
    """Privacy Policy page"""
    return render_template('privacy.html')

@app.route('/contact')
def contact():
    """Contact page"""
    return render_template('contact.html')

@app.route('/support')
def support():
    """Support Portal"""
    from datetime import datetime
    return render_template('support.html', now=datetime.now())
    
@app.route('/agriverse-integration')
def agriverse_integration():
    """Agriverse Integration page"""
    return render_template('agriverse_integration.html')

@app.route('/agriverse-caas')
def agriverse_caas():
    """Agriverse CaaS (Capability as a Service) main page"""
    return render_template('agriverse_caas.html')
    
@app.route('/agriverse-caas/become-provider')
def agriverse_caas_become_provider():
    """Agriverse CaaS become provider page"""
    return render_template('agriverse_caas_become_provider.html')
    
@app.route('/agriverse-caas/contact')
def agriverse_caas_contact():
    """Agriverse CaaS contact page"""
    return render_template('agriverse_caas_contact.html')

@app.route('/agriverse-caas/documentation')
def agriverse_caas_documentation():
    """Agriverse CaaS documentation page"""
    return render_template('agriverse_caas_documentation.html')

@app.route('/agriverse-caas/analytics-dashboard')
def agriverse_caas_analytics_dashboard():
    """Agriverse CaaS Analytics Dashboard"""
    return render_template('agriverse_caas_analytics_dashboard.html')

@app.route('/agriverse-caas/alerts')
def agriverse_caas_alerts():
    """Agriverse CaaS Alerts page"""
    return render_template('agriverse_caas_alerts.html')

@app.route('/agriverse-caas/changelog')
def agriverse_caas_changelog():
    """Agriverse CaaS Changelog page"""
    return render_template('agriverse_caas_changelog.html')

@app.route('/agriverse-caas/developer-portal')
def agriverse_caas_developer_portal():
    """Agriverse CaaS Developer Portal"""
    return render_template('agriverse_caas_developer_portal.html')

@app.route('/download/documentation/technical/<path:filename>')
def download_technical_doc(filename):
    """Download technical documentation"""
    if filename.endswith('.md'):
        if filename == 'AGRIVERSE_CAAS.md':
            return send_from_directory('documentation/technical', filename, as_attachment=True)
    return abort(404)

@app.route('/download/documentation/user_guides/<path:filename>')
def download_user_guide(filename):
    """Download user guide"""
    if filename.endswith('.md'):
        if filename == 'AGRIVERSE_CAAS_USER_GUIDE.md':
            return send_from_directory('documentation/user_guides', filename, as_attachment=True)
    return abort(404)

@app.route('/download/documentation/developer_guides/<path:filename>')
def download_developer_guide(filename):
    """Download developer guide"""
    if filename.endswith('.md'):
        if filename == 'AGRIVERSE_CAAS_DEVELOPER_GUIDE.md':
            return send_from_directory('documentation/developer_guides', filename, as_attachment=True)
    return abort(404)

# Download Code Routes
@app.route('/download/code/agriverse-python-sdk.zip')
def download_python_sdk():
    """Download Python SDK"""
    return send_from_directory('static/downloads/code', 'agriverse-python-sdk.zip', as_attachment=True)

@app.route('/download/code/agriverse-javascript-sdk.zip')
def download_javascript_sdk():
    """Download JavaScript SDK"""
    return send_from_directory('static/downloads/code', 'agriverse-javascript-sdk.zip', as_attachment=True)

@app.route('/download/code/agriverse_caas_sdks_complete.zip')
def download_sdks_complete():
    """Download complete SDKs package"""
    return send_from_directory('static/downloads/code', 'agriverse_caas_sdks_complete.zip', as_attachment=True)

# Download Presentation Routes
@app.route('/download/presentations/agriverse_caas_overview.pptx')
def download_presentation_overview_pptx():
    """Download overview presentation PPTX"""
    return send_from_directory('static/downloads/presentations', 'agriverse_caas_overview.pptx', as_attachment=True)

@app.route('/download/presentations/agriverse_caas_overview.pdf')
def download_presentation_overview_pdf():
    """Download overview presentation PDF"""
    return send_from_directory('static/downloads/presentations', 'agriverse_caas_overview.pdf', as_attachment=True)

@app.route('/download/presentations/agriverse_caas_technical_deep_dive.pptx')
def download_presentation_technical_pptx():
    """Download technical deep dive presentation PPTX"""
    return send_from_directory('static/downloads/presentations', 'agriverse_caas_technical_deep_dive.pptx', as_attachment=True)

@app.route('/download/presentations/agriverse_caas_technical_deep_dive.pdf')
def download_presentation_technical_pdf():
    """Download technical deep dive presentation PDF"""
    return send_from_directory('static/downloads/presentations', 'agriverse_caas_technical_deep_dive.pdf', as_attachment=True)

@app.route('/download/presentations/agriverse_caas_business_value.pptx')
def download_presentation_business_pptx():
    """Download business value presentation PPTX"""
    return send_from_directory('static/downloads/presentations', 'agriverse_caas_business_value.pptx', as_attachment=True)

@app.route('/download/presentations/agriverse_caas_business_value.pdf')
def download_presentation_business_pdf():
    """Download business value presentation PDF"""
    return send_from_directory('static/downloads/presentations', 'agriverse_caas_business_value.pdf', as_attachment=True)

# Additional download routes
@app.route('/download/code')
def download_code_directory():
    """Download code directory landing page"""
    try:
        return render_template('downloads/code_directory.html')
    except TemplateNotFound:
        # If template doesn't exist, fall back to direct download
        return download_code()

@app.route('/download/docs')
def download_docs_directory():
    """Download documentation directory landing page"""
    try:
        return render_template('downloads/docs_directory.html')
    except TemplateNotFound:
        # If template doesn't exist, fall back to direct download
        return download_documentation()

@app.route('/download/presentation')
def download_presentation_directory():
    """Download presentation directory landing page"""
    try:
        return render_template('downloads/presentation_directory.html')
    except TemplateNotFound:
        # If template doesn't exist, fall back to direct download
        return download_presentation()

@app.route('/download/presentation-pdf')
def download_presentation_pdf_directory():
    """Download PDF presentations directory landing page"""
    try:
        return render_template('downloads/presentation_pdf_directory.html')
    except TemplateNotFound:
        # If template doesn't exist, fall back to direct download
        return download_presentation_pdf()

@app.route('/download/qnnex-pdf')
def download_qnnex_pdf():
    """Download Qnnex platform PDF document"""
    return send_from_directory('static/downloads', 'qnnex_platform_overview.pdf', as_attachment=True)

@app.route('/download/code/agriverse-python-sdk.zip')
def download_agriverse_python_sdk():
    """Download Agriverse Python SDK"""
    return send_from_directory('static/downloads/code', 'agriverse-python-sdk.zip', as_attachment=True)

@app.route('/download/code/agriverse-javascript-sdk.zip')
def download_agriverse_javascript_sdk():
    """Download Agriverse JavaScript SDK"""
    return send_from_directory('static/downloads/code', 'agriverse-javascript-sdk.zip', as_attachment=True)

@app.route('/download/code/agriverse_caas_sdks_complete.zip')
def download_agriverse_caas_sdks_complete():
    """Download complete Agriverse CaaS SDKs package"""
    return send_from_directory('static/downloads/code', 'agriverse_caas_sdks_complete.zip', as_attachment=True)

@app.route('/download/agriverse_caas_documentation_complete.zip')
def download_documentation_complete():
    """Download complete documentation package"""
    return send_from_directory('static/downloads', 'agriverse_caas_documentation_complete.zip', as_attachment=True)

# Additional downloads for Agriverse CaaS
# Routes for /download/presentations are already defined elsewhere

# Routes for these services are already defined elsewhere in the app

@app.route('/agriverse-caas/capabilities')
def agriverse_caas_capabilities():
    """Agriverse CaaS capabilities listing page"""
    # Get query parameters for filtering
    category = request.args.get('category', '')
    certification = request.args.get('certification', '')
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)
    per_page = 6
    
    # In a real application, this would query a database
    # For now, we're using mock data for demonstration
    capabilities = [
        {
            'id': 1,
            'name': 'Satellite Imagery Analysis',
            'description': 'Process and analyze agricultural fields using multi-spectral satellite imagery.',
            'version': '1.2.0',
            'category': 'Satellite Imagery',
            'certification_status': 'CERTIFIED',
            'provider_name': 'AgriTech Solutions',
            'provider_contact': 'support@agritech.example.com',
            'average_latency_ms': 250,
            'sla_percentage': 99.9,
            'max_requests_per_minute': 100,
            'pricing_model': 'PAY_PER_USE',
            'tags': ['NDVI', 'Crop Health', 'Field Monitoring']
        },
        {
            'id': 2,
            'name': 'Crop Disease Detection',
            'description': 'AI-powered detection of crop diseases from field images.',
            'version': '1.0.3',
            'category': 'Agricultural AI',
            'certification_status': 'PROVISIONAL',
            'provider_name': 'FarmGuard Systems',
            'provider_contact': 'api@farmguard.example.com',
            'average_latency_ms': 350,
            'sla_percentage': 99.5,
            'max_requests_per_minute': 60,
            'pricing_model': 'SUBSCRIPTION',
            'tags': ['Disease Detection', 'AI', 'Plant Health']
        },
        {
            'id': 3,
            'name': 'Field Boundary Detection',
            'description': 'Automated detection and mapping of agricultural field boundaries from satellite imagery.',
            'version': '2.1.0',
            'category': 'Geospatial Services',
            'certification_status': 'CERTIFIED',
            'provider_name': 'GeoFarm Analytics',
            'provider_contact': 'support@geofarm.example.com',
            'average_latency_ms': 500,
            'sla_percentage': 99.8,
            'max_requests_per_minute': 30,
            'pricing_model': 'TIERED',
            'tags': ['Field Mapping', 'Boundary Detection', 'GIS']
        },
        {
            'id': 4,
            'name': 'Weather Forecast API',
            'description': 'Hyperlocal agricultural weather forecasting with field-specific metrics.',
            'version': '3.2.1',
            'category': 'Weather Intelligence',
            'certification_status': 'CERTIFIED',
            'provider_name': 'AgriClimate Services',
            'provider_contact': 'api@agriclimate.example.com',
            'average_latency_ms': 180,
            'sla_percentage': 99.95,
            'max_requests_per_minute': 200,
            'pricing_model': 'PAY_PER_USE',
            'tags': ['Weather', 'Forecasting', 'Climate']
        },
        {
            'id': 5,
            'name': 'Soil Analysis Platform',
            'description': 'Comprehensive soil property analysis and recommendation engine.',
            'version': '1.5.2',
            'category': 'Farm Data Management',
            'certification_status': 'PROVISIONAL',
            'provider_name': 'SoilSense Technologies',
            'provider_contact': 'info@soilsense.example.com',
            'average_latency_ms': 300,
            'sla_percentage': 99.7,
            'max_requests_per_minute': 50,
            'pricing_model': 'SUBSCRIPTION',
            'tags': ['Soil Health', 'Nutrient Analysis', 'Recommendations']
        },
        {
            'id': 6,
            'name': 'Crop Yield Prediction',
            'description': 'AI-driven crop yield forecasting based on multiple data sources.',
            'version': '2.0.1',
            'category': 'Agricultural AI',
            'certification_status': 'EXPERIMENTAL',
            'provider_name': 'HarvestAI',
            'provider_contact': 'support@harvestai.example.com',
            'average_latency_ms': 450,
            'sla_percentage': 98.5,
            'max_requests_per_minute': 40,
            'pricing_model': 'PAY_PER_USE',
            'tags': ['Yield Prediction', 'Forecasting', 'Machine Learning']
        }
    ]
    
    # Apply filters if provided
    filtered_capabilities = capabilities
    
    if category:
        filtered_capabilities = [c for c in filtered_capabilities if c['category'].lower().replace(' ', '_') == category.lower()]
    
    if certification:
        filtered_capabilities = [c for c in filtered_capabilities if c['certification_status'].lower() == certification.upper()]
    
    if search:
        filtered_capabilities = [c for c in filtered_capabilities if search.lower() in c['name'].lower() or search.lower() in c['description'].lower()]
    
    # Calculate pagination
    total_capabilities = len(filtered_capabilities)
    total_pages = (total_capabilities + per_page - 1) // per_page
    start_idx = (page - 1) * per_page
    end_idx = min(start_idx + per_page, total_capabilities)
    paginated_capabilities = filtered_capabilities[start_idx:end_idx]
    
    return render_template('agriverse_caas_capabilities.html',
                         capabilities=paginated_capabilities,
                         total_pages=total_pages,
                         current_page=page,
                         category=category,
                         certification=certification,
                         search=search)

# Routes for Agriverse CaaS already exist above, so we don't need to add them again

@app.route('/agriverse-caas/examples/farm-management')
def agriverse_examples_farm_management():
    """Agriverse CaaS Farm Management example page"""
    return render_template('agriverse_caas_examples_farm_management.html')

@app.route('/agriverse-caas/examples/crop-monitoring')
def agriverse_examples_crop_monitoring():
    """Agriverse CaaS Crop Monitoring example page"""
    return render_template('agriverse_caas_examples_crop_monitoring.html')

@app.route('/agriverse-caas/examples/precision-agriculture')
def agriverse_examples_precision_agriculture():
    """Agriverse CaaS Precision Agriculture example page"""
    return render_template('agriverse_caas_examples_precision_agriculture.html')

@app.route('/agriverse-caas/examples/supply-chain')
def agriverse_examples_supply_chain():
    """Agriverse CaaS Supply Chain example page"""
    return render_template('agriverse_caas_examples_supply_chain.html')


@app.route('/agriverse-caas/capabilities/<int:capability_id>/integrate')
def agriverse_caas_capability_integrate(capability_id):
    """Agriverse CaaS capability integration page"""
    # Get optional tier parameter
    tier_id = request.args.get('tier', None)
    
    # Use the same capabilities data as defined in the capability_detail route
    capabilities = {
        1: {
            'id': 1,
            'name': 'Satellite Imagery Analysis',
            'description': 'Process and analyze agricultural fields using multi-spectral satellite imagery.',
            'category': 'Satellite Imagery',
            'provider_name': 'AgriTech Solutions',
            'features': [
                'Multi-spectral image analysis (NDVI, EVI, NDWI)',
                'Crop health assessment and stress detection',
                'Field anomaly identification and mapping',
                'Historical time-series analysis',
                'Cloud-free composite generation'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 199,
                        'period': 'monthly',
                        'features': [
                            'Up to 1,000 acres',
                            'Monthly image updates',
                            'Basic analytics',
                            'Email support',
                            '1 user account'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 499,
                        'period': 'monthly',
                        'features': [
                            'Up to 5,000 acres',
                            'Weekly image updates',
                            'Advanced analytics',
                            'Priority support',
                            '5 user accounts'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 999,
                        'period': 'monthly',
                        'features': [
                            'Unlimited acres',
                            'Daily image updates',
                            'Premium analytics',
                            'Dedicated support',
                            'Unlimited user accounts'
                        ],
                        'recommended': False
                    }
                ]
            },
            'documentation_url': '/docs/agriverse/satellite-imagery-api',
            'api_base_url': 'https://api.agriverse.example.com/v1/satellite-analysis',
            'examples': {
                'curl': 'curl -X POST "https://api.agriverse.example.com/v1/satellite-analysis" \\n-H "Authorization: Bearer YOUR_API_KEY" \\n-H "Content-Type: application/json" \\n-d \'{\n  "field_id": "12345",\n  "indices": ["NDVI", "EVI"],\n  "resolution": "high"\n}\'',
                'python': 'import requests\n\napi_key = "YOUR_API_KEY"\nurl = "https://api.agriverse.example.com/v1/satellite-analysis"\n\npayload = {\n    "field_id": "12345",\n    "indices": ["NDVI", "EVI"],\n    "resolution": "high"\n}\n\nheaders = {\n    "Authorization": f"Bearer {api_key}",\n    "Content-Type": "application/json"\n}\n\nresponse = requests.post(url, json=payload, headers=headers)\n\nif response.status_code == 200:\n    result = response.json()\n    print(f"Average NDVI: {result[\'indices\'][\'NDVI\'][\'mean\']}")\nelse:\n    print(f"Error: {response.status_code} - {response.text}")',
                'javascript': 'const analyzeField = async () => {\n  const apiKey = "YOUR_API_KEY";\n  const url = "https://api.agriverse.example.com/v1/satellite-analysis";\n  \n  const payload = {\n    field_id: "12345",\n    indices: ["NDVI", "EVI"],\n    resolution: "high"\n  };\n  \n  try {\n    const response = await fetch(url, {\n      method: "POST",\n      headers: {\n        "Authorization": `Bearer ${apiKey}`,\n        "Content-Type": "application/json"\n      },\n      body: JSON.stringify(payload)\n    });\n    \n    if (!response.ok) {\n      throw new Error(`HTTP error ${response.status}`);\n    }\n    \n    const result = await response.json();\n    console.log(`Average NDVI: ${result.indices.NDVI.mean}`);\n    return result;\n  } catch (error) {\n    console.error("Error analyzing field:", error);\n  }\n};'
            }
        },
        2: {
            'id': 2,
            'name': 'Crop Disease Detection',
            'description': 'AI-powered identification and treatment of crop diseases using machine vision.',
            'category': 'Agricultural AI',
            'provider_name': 'FarmGuard Technologies',
            'features': [
                'Real-time disease identification',
                'Treatment recommendations',
                'Historical disease tracking',
                'Early warning system',
                'Integration with drone imagery'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 149,
                        'period': 'monthly',
                        'features': [
                            'Up to 500 acres',
                            '100 image analyses per month',
                            'Basic treatment guidance',
                            'Email support',
                            'Weekly reports'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 399,
                        'period': 'monthly',
                        'features': [
                            'Up to 3,000 acres',
                            'Unlimited image analyses',
                            'Advanced treatment plans',
                            'Priority support',
                            'Daily monitoring'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 899,
                        'period': 'monthly',
                        'features': [
                            'Unlimited acres',
                            'Custom AI model training',
                            'Integration with farm equipment',
                            'Dedicated support',
                            'Real-time alerts'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        3: {
            'id': 3,
            'name': 'Precision Irrigation',
            'description': 'Smart water management system for optimal crop growth with minimal water usage.',
            'category': 'Smart Irrigation',
            'provider_name': 'AquaTech Farming',
            'features': [
                'Real-time soil moisture monitoring',
                'Weather-based irrigation scheduling',
                'Zone-specific watering controls',
                'Water usage analytics',
                'Integration with irrigation hardware'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 249,
                        'period': 'monthly',
                        'features': [
                            'Up to 100 acres',
                            '5 irrigation zones',
                            'Daily scheduling',
                            'Email support',
                            'Basic water analytics'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 499,
                        'period': 'monthly',
                        'features': [
                            'Up to 500 acres',
                            '20 irrigation zones',
                            'Weather integration',
                            'Priority support',
                            'Advanced water analytics'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 999,
                        'period': 'monthly',
                        'features': [
                            'Unlimited acres',
                            'Unlimited zones',
                            'Full hardware integration',
                            'Dedicated support',
                            'Water conservation reporting'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        4: {
            'id': 4,
            'name': 'Yield Prediction',
            'description': 'Advanced analytics for forecasting harvest outcomes with high accuracy.',
            'category': 'Predictive Analytics',
            'provider_name': 'HarvestMetrics',
            'features': [
                'Multi-factor yield analysis',
                'Field-level predictions',
                'Historical comparison',
                'Scenario modeling',
                'Harvest planning tools'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 199,
                        'period': 'monthly',
                        'features': [
                            'Up to 1,000 acres',
                            'Monthly forecast updates',
                            'Basic prediction accuracy',
                            'Email support',
                            'CSV export'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 449,
                        'period': 'monthly',
                        'features': [
                            'Up to 5,000 acres',
                            'Weekly forecast updates',
                            'Enhanced prediction accuracy',
                            'Priority support',
                            'API access'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 899,
                        'period': 'monthly',
                        'features': [
                            'Unlimited acres',
                            'Real-time forecast updates',
                            'Highest prediction accuracy',
                            'Dedicated support',
                            'Custom integrations'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        5: {
            'id': 5,
            'name': 'Weather Forecasting',
            'description': 'Agricultural-specific weather predictions and climate analysis for farm planning.',
            'category': 'Weather Intelligence',
            'provider_name': 'AgriClimate Systems',
            'features': [
                'Hyperlocal field forecasts',
                'Growing degree day tracking',
                'Frost and heat alerts',
                'Climate trend analysis',
                'Precipitation predictions'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 129,
                        'period': 'monthly',
                        'features': [
                            'Up to 5 field locations',
                            '7-day forecasts',
                            'Basic alerts',
                            'Email support',
                            'Web dashboard access'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 299,
                        'period': 'monthly',
                        'features': [
                            'Up to 25 field locations',
                            '14-day forecasts',
                            'Advanced alerts system',
                            'Priority support',
                            'Mobile app access'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 699,
                        'period': 'monthly',
                        'features': [
                            'Unlimited field locations',
                            '30-day forecasts',
                            'Custom alert thresholds',
                            'Dedicated support',
                            'Climate analytics'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        6: {
            'id': 6,
            'name': 'Supply Chain Traceability',
            'description': 'End-to-end tracking of agricultural products from farm to consumer using blockchain.',
            'category': 'Blockchain Technology',
            'provider_name': 'ChainTrack AG',
            'features': [
                'Blockchain verification',
                'QR code generation',
                'Chain of custody tracking',
                'Compliance documentation',
                'Consumer transparency portal'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 299,
                        'period': 'monthly',
                        'features': [
                            'Up to 1,000 items/month',
                            'Basic QR codes',
                            'Standard verification',
                            'Email support',
                            'Web portal access'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 599,
                        'period': 'monthly',
                        'features': [
                            'Up to 10,000 items/month',
                            'Enhanced QR & NFC tags',
                            'Advanced verification',
                            'Priority support',
                            'API access'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 1299,
                        'period': 'monthly',
                        'features': [
                            'Unlimited items',
                            'Custom tracking solutions',
                            'Real-time monitoring',
                            'Dedicated support',
                            'White-label consumer portal'
                        ],
                        'recommended': False
                    }
                ]
            }
        }
    }
    
    # Get the capability data
    capability = capabilities.get(capability_id)
    if not capability:
        abort(404)
    
    # Get the selected pricing tier if provided
    tier = None
    if tier_id and capability and 'pricing_details' in capability and 'tiers' in capability['pricing_details']:
        for t in capability['pricing_details']['tiers']:
            if 'name' in t and t['name'].lower() == tier_id.lower():
                tier = t
                break
    
    return render_template('agriverse_caas_capability_integrate.html',
                          capability=capability,
                          tier=tier)

@app.route('/agriverse-caas/capabilities/<int:capability_id>')
def agriverse_caas_capability_detail(capability_id):
    """Agriverse CaaS capability detail page"""
    # In a real application, this would query a database
    # For now, we're using mock data for demonstration
    capabilities = {
        1: {
            'id': 1,
            'name': 'Satellite Imagery Analysis',
            'description': 'Process and analyze agricultural fields using multi-spectral satellite imagery.',
            'category': 'Satellite Imagery',
            'provider_name': 'AgriTech Solutions',
            'features': [
                'Multi-spectral image analysis (NDVI, EVI, NDWI)',
                'Crop health assessment and stress detection',
                'Field anomaly identification and mapping',
                'Historical time-series analysis',
                'Cloud-free composite generation'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 199,
                        'period': 'monthly',
                        'features': [
                            'Up to 1,000 acres',
                            'Monthly image updates',
                            'Basic analytics',
                            'Email support',
                            '1 user account'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 499,
                        'period': 'monthly',
                        'features': [
                            'Up to 5,000 acres',
                            'Weekly image updates',
                            'Advanced analytics',
                            'Priority support',
                            '5 user accounts'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 999,
                        'period': 'monthly',
                        'features': [
                            'Unlimited acres',
                            'Daily image updates',
                            'Premium analytics',
                            'Dedicated support',
                            'Unlimited user accounts'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        2: {
            'id': 2,
            'name': 'Crop Disease Detection',
            'description': 'AI-powered identification and treatment of crop diseases using machine vision.',
            'category': 'Agricultural AI',
            'provider_name': 'FarmGuard Technologies',
            'features': [
                'Real-time disease identification',
                'Treatment recommendations',
                'Historical disease tracking',
                'Early warning system',
                'Integration with drone imagery'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 149,
                        'period': 'monthly',
                        'features': [
                            'Up to 500 acres',
                            '100 image analyses per month',
                            'Basic treatment guidance',
                            'Email support',
                            'Weekly reports'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 399,
                        'period': 'monthly',
                        'features': [
                            'Up to 3,000 acres',
                            'Unlimited image analyses',
                            'Advanced treatment plans',
                            'Priority support',
                            'Daily monitoring'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 899,
                        'period': 'monthly',
                        'features': [
                            'Unlimited acres',
                            'Custom AI model training',
                            'Integration with farm equipment',
                            'Dedicated support',
                            'Real-time alerts'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        3: {
            'id': 3,
            'name': 'Precision Irrigation',
            'description': 'Smart water management system for optimal crop growth with minimal water usage.',
            'category': 'Smart Irrigation',
            'provider_name': 'AquaTech Farming',
            'features': [
                'Real-time soil moisture monitoring',
                'Weather-based irrigation scheduling',
                'Zone-specific watering controls',
                'Water usage analytics',
                'Integration with irrigation hardware'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 249,
                        'period': 'monthly',
                        'features': [
                            'Up to 100 acres',
                            '5 irrigation zones',
                            'Daily scheduling',
                            'Email support',
                            'Basic water analytics'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 499,
                        'period': 'monthly',
                        'features': [
                            'Up to 500 acres',
                            '20 irrigation zones',
                            'Weather integration',
                            'Priority support',
                            'Advanced water analytics'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 999,
                        'period': 'monthly',
                        'features': [
                            'Unlimited acres',
                            'Unlimited zones',
                            'Full hardware integration',
                            'Dedicated support',
                            'Water conservation reporting'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        4: {
            'id': 4,
            'name': 'Yield Prediction',
            'description': 'Advanced analytics for forecasting harvest outcomes with high accuracy.',
            'category': 'Predictive Analytics',
            'provider_name': 'HarvestMetrics',
            'features': [
                'Multi-factor yield analysis',
                'Field-level predictions',
                'Historical comparison',
                'Scenario modeling',
                'Harvest planning tools'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 199,
                        'period': 'monthly',
                        'features': [
                            'Up to 1,000 acres',
                            'Monthly forecast updates',
                            'Basic prediction accuracy',
                            'Email support',
                            'CSV export'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 449,
                        'period': 'monthly',
                        'features': [
                            'Up to 5,000 acres',
                            'Weekly forecast updates',
                            'Enhanced prediction accuracy',
                            'Priority support',
                            'API access'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 899,
                        'period': 'monthly',
                        'features': [
                            'Unlimited acres',
                            'Real-time forecast updates',
                            'Highest prediction accuracy',
                            'Dedicated support',
                            'Custom integrations'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        5: {
            'id': 5,
            'name': 'Weather Forecasting',
            'description': 'Agricultural-specific weather predictions and climate analysis for farm planning.',
            'category': 'Weather Intelligence',
            'provider_name': 'AgriClimate Systems',
            'features': [
                'Hyperlocal field forecasts',
                'Growing degree day tracking',
                'Frost and heat alerts',
                'Climate trend analysis',
                'Precipitation predictions'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 129,
                        'period': 'monthly',
                        'features': [
                            'Up to 5 field locations',
                            '7-day forecasts',
                            'Basic alerts',
                            'Email support',
                            'Web dashboard access'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 299,
                        'period': 'monthly',
                        'features': [
                            'Up to 25 field locations',
                            '14-day forecasts',
                            'Advanced alerts system',
                            'Priority support',
                            'Mobile app access'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 699,
                        'period': 'monthly',
                        'features': [
                            'Unlimited field locations',
                            '30-day forecasts',
                            'Custom alert thresholds',
                            'Dedicated support',
                            'Climate analytics'
                        ],
                        'recommended': False
                    }
                ]
            }
        },
        6: {
            'id': 6,
            'name': 'Supply Chain Traceability',
            'description': 'End-to-end tracking of agricultural products from farm to consumer using blockchain.',
            'category': 'Blockchain Technology',
            'provider_name': 'ChainTrack AG',
            'features': [
                'Blockchain verification',
                'QR code generation',
                'Chain of custody tracking',
                'Compliance documentation',
                'Consumer transparency portal'
            ],
            'pricing_details': {
                'tiers': [
                    {
                        'name': 'Basic',
                        'price': 299,
                        'period': 'monthly',
                        'features': [
                            'Up to 1,000 items/month',
                            'Basic QR codes',
                            'Standard verification',
                            'Email support',
                            'Web portal access'
                        ],
                        'recommended': False
                    },
                    {
                        'name': 'Professional',
                        'price': 599,
                        'period': 'monthly',
                        'features': [
                            'Up to 10,000 items/month',
                            'Enhanced QR & NFC tags',
                            'Advanced verification',
                            'Priority support',
                            'API access'
                        ],
                        'recommended': True
                    },
                    {
                        'name': 'Enterprise',
                        'price': 1299,
                        'period': 'monthly',
                        'features': [
                            'Unlimited items',
                            'Custom tracking solutions',
                            'Real-time monitoring',
                            'Dedicated support',
                            'White-label consumer portal'
                        ],
                        'recommended': False
                    }
                ]
            }
        }
    }
    
    # Get the capability data
    capability = capabilities.get(capability_id)
    if not capability:
        abort(404)
    
    # Get related capabilities (in a real app, this would be more sophisticated)
    related_capabilities = [
        {
            'id': 2,
            'name': 'Crop Disease Detection',
            'description': 'AI-powered detection of crop diseases from field images.',
            'category': 'Agricultural AI'
        },
        {
            'id': 3,
            'name': 'Field Boundary Detection',
            'description': 'Automated detection and mapping of agricultural field boundaries from satellite imagery.',
            'category': 'Geospatial Services'
        },
        {
            'id': 4,
            'name': 'Weather Forecast API',
            'description': 'Hyperlocal agricultural weather forecasting with field-specific metrics.',
            'category': 'Weather Intelligence'
        }
    ]
    
    return render_template('agriverse_caas_capability_detail.html',
                         capability=capability,
                         related_capabilities=related_capabilities)

@app.route('/docs/integration/lending')
def docs_lending_integration():
    """Lending Integration Documentation"""
    return render_template('documentation/integration/lending.html')

@app.route('/docs/integration/insurance')
def docs_insurance_integration():
    """Insurance Integration Documentation"""
    return render_template('documentation/integration/insurance.html')
    
@app.route('/docs/api-gateway')
def docs_api_gateway():
    """API Gateway Documentation"""
    return render_template('documentation/api_gateway.html')

@app.route('/docs/api-gateway/integration')
def docs_api_gateway_integration_path():
    """API Gateway Integration Documentation"""
    return render_template('documentation/api_gateway_integration.html')

@app.route('/docs/api-gateway/authentication')
def docs_api_gateway_authentication():
    """API Gateway Authentication Documentation"""
    return render_template('docs/api_gateway/authentication.html')

@app.route('/docs/api-gateway/rate-limiting')
def docs_api_gateway_rate_limiting():
    """API Gateway Rate Limiting Documentation"""
    return render_template('docs/api_gateway/rate_limiting.html')

@app.route('/docs/api-gateway/monitoring')
def docs_api_gateway_monitoring():
    """API Gateway Monitoring Documentation"""
    return render_template('docs/api_gateway/monitoring.html')

@app.route('/docs/api-gateway/security')
def docs_api_gateway_security():
    """API Gateway Security Documentation"""
    return render_template('docs/api_gateway/security.html')

@app.route('/docs/api-gateway/integration/http')
def docs_api_gateway_integration_http():
    """API Gateway HTTP Integration Documentation"""
    return render_template('documentation/api_gateway_integration_http.html')

@app.route('/docs/api-gateway/integration/sdk')
def docs_api_gateway_integration_sdk():
    """API Gateway SDK Integration Documentation"""
    return render_template('documentation/api_gateway_integration_sdk.html')

@app.route('/docs/api-gateway/integration/webhooks')
def docs_api_gateway_integration_webhooks():
    """API Gateway Webhooks Integration Documentation"""
    return render_template('documentation/api_gateway_integration_webhooks.html')

@app.route('/docs/agriverse/integration-examples')
def docs_agriverse_integration_examples():
    """Agriverse Integration Examples Documentation"""
    return render_template('docs/agriverse/integration_examples.html')

@app.route('/docs/agriverse/precision-irrigation')
def docs_agriverse_precision_irrigation():
    """Agriverse Precision Irrigation API Documentation"""
    return render_template('docs/agriverse/precision_irrigation.html')

@app.route('/docs/agriverse/authentication')
def docs_agriverse_authentication():
    """Agriverse Authentication Documentation"""
    return render_template('docs/agriverse/authentication.html')

@app.route('/qnnex-pakistan')
def qnnex_pakistan():
    """Qnnex Open Network - Pakistan Impact Analysis"""
    return render_template('qnnex_pakistan.html')

# Routes have been commented out due to conflicts
# Will add them individually after resolving conflicts

@app.route('/docs/api-gateway/integration/grpc')
def docs_api_gateway_integration_grpc():
    """API Gateway gRPC Integration Documentation"""
    return render_template('documentation/api_gateway_integration_grpc.html')

@app.route('/docs/integration/api-gateway')
def docs_integration_api_gateway():
    """API Gateway Integration Documentation"""
    return render_template('documentation/integration/api_gateway.html')

@app.route('/docs/integration/supply-chain')
def docs_supply_chain_integration():
    """Supply Chain Integration Documentation"""
    return render_template('documentation/integration/supply_chain.html')

@app.route('/docs/integration/health-tech')
def docs_health_tech_integration():
    """Health Tech Integration Documentation"""
    try:
        with open('documentation/technical/HEALTH_TECH_INTEGRATION.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Health Tech Integration", content=content)
    except FileNotFoundError:
        return render_template('documentation/integration/health_tech.html')

@app.route('/docs/integration/health-tech/caas')
def docs_health_tech_caas():
    """Health Tech CaaS Technical Specification"""
    try:
        with open('documentation/technical/HEALTH_TECH_CAAS.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Health Tech CaaS Technical Specification", content=content)
    except FileNotFoundError:
        return render_template('documentation/integration/health_tech_caas.html')

@app.route('/docs/integration/business-digitization')
def docs_business_digitization_integration():
    """Business Digitization Integration Documentation"""
    try:
        with open('documentation/technical/BUSINESS_DIGITIZATION_INTEGRATION.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Business Digitization Integration", content=content)
    except FileNotFoundError:
        return render_template('business_digitization/user_guide.html')

@app.route('/docs/integration/business-digitization/caas')
def docs_business_digitization_caas():
    """Business Digitization CaaS Technical Specification"""
    try:
        with open('documentation/technical/BUSINESS_DIGITIZATION_CAAS.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Business Digitization CaaS Technical Specification", content=content)
    except FileNotFoundError:
        return render_template('documentation/integration/business_digitization_caas.html')

@app.route('/docs/integration/urban-cleantech')
def docs_urban_cleantech_integration():
    """Urban & Cleantech Integration Documentation"""
    try:
        with open('documentation/technical/URBAN_CLEANTECH_INTEGRATION.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Urban & Cleantech Integration", content=content)
    except FileNotFoundError:
        return render_template('documentation/integration/urban_cleantech.html')

@app.route('/docs/integration/urban-cleantech/caas')
def docs_urban_cleantech_caas():
    """Urban & Cleantech CaaS Technical Specification"""
    from datetime import datetime
    try:
        with open('documentation/technical/URBAN_CLEANTECH_CAAS.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Urban & Cleantech CaaS Technical Specification", content=content, now=datetime.now())
    except FileNotFoundError:
        return render_template('documentation/integration/urban_cleantech_caas.html', now=datetime.now())

@app.route('/docs/urban-cleantech/user-guide')
def docs_urban_cleantech_user_guide():
    """Urban & Cleantech User Guide"""
    from datetime import datetime
    try:
        with open('documentation/user_guides/URBAN_CLEANTECH_USER_GUIDE.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Urban & Cleantech User Guide", content=content, now=datetime.now())
    except FileNotFoundError:
        return render_template('urban_cleantech/user_guide.html', now=datetime.now())

@app.route('/download/docs')
def download_documentation():
    """Download complete documentation package"""
    try:
        return send_file('documentation_archive.tar.gz', 
                        as_attachment=True,
                        download_name='qnnex_documentation.tar.gz')
    except:
        return "Documentation package not found", 404
        
@app.route('/download/documentation_archive.tar.gz')
def download_documentation_archive():
    """Download documentation archive directly"""
    try:
        return send_file('documentation_archive.tar.gz',
                        as_attachment=True, 
                        download_name='qnnex_documentation.tar.gz')
    except:
        return "Documentation archive not found", 404

@app.route('/download/code')
def download_code():
    """Download complete code package"""
    try:
        return send_file('code_archive.tar.gz',
                        as_attachment=True, 
                        download_name='qnnex_code.tar.gz')
    except:
        return "Code package not found", 404
        
@app.route('/download/code_archive.tar.gz')
def download_code_archive():
    """Download code archive directly"""
    try:
        return send_file('code_archive.tar.gz',
                        as_attachment=True, 
                        download_name='qnnex_code.tar.gz')
    except:
        return "Code archive not found", 404

@app.route('/download/presentations')
def download_presentations():
    """Download presentation materials"""
    try:
        return send_file('presentation_materials.tar.gz',
                        as_attachment=True,
                        download_name='qnnex_presentation.tar.gz')
    except:
        return "Presentation materials not found", 404
        
@app.route('/download/presentation_materials.tar.gz')
def download_presentation_materials():
    """Download presentation materials archive directly"""
    try:
        return send_file('presentation_materials.tar.gz',
                        as_attachment=True,
                        download_name='qnnex_presentation.tar.gz')
    except:
        return "Presentation materials archive not found", 404

@app.route('/docs')
def docs_home():
    """Documentation Home"""
    return render_template('documentation/home.html')

@app.route('/docs/sdk')
def docs_sdk():
    """SDK Documentation"""
    return render_template('docs/sdk.html')

@app.route('/docs/examples')
def docs_examples():
    """Examples Documentation"""
    return render_template('docs/examples.html')

# SDK sub-pages
@app.route('/docs/sdk/javascript')
def docs_sdk_javascript():
    """JavaScript SDK Documentation"""
    return render_template('docs/sdk/javascript.html')

@app.route('/docs/sdk/python')
def docs_sdk_python():
    """Python SDK Documentation"""
    return render_template('docs/sdk/python.html')

@app.route('/docs/sdk/java')
def docs_sdk_java():
    """Java SDK Documentation"""
    return render_template('docs/sdk/java.html')

@app.route('/docs/sdk/php')
def docs_sdk_php():
    """PHP SDK Documentation"""
    return render_template('docs/sdk/php.html')

@app.route('/docs/sdk/go')
def docs_sdk_go():
    """Go SDK Documentation"""
    return render_template('docs/sdk/go.html')

# Example sub-pages - E-commerce
@app.route('/docs/examples/ecommerce/marketplace')
def docs_examples_ecommerce_marketplace():
    """E-commerce Marketplace Example"""
    return render_template('docs/examples/ecommerce_marketplace.html')

@app.route('/docs/examples/ecommerce/inventory')
def docs_examples_ecommerce_inventory():
    """E-commerce Inventory Example"""
    return render_template('docs/examples/ecommerce_inventory.html')

# Example sub-pages - Mobility
@app.route('/docs/examples/mobility/ride-sharing')
def docs_examples_mobility_ridesharing():
    """Mobility Ride Sharing Example"""
    return render_template('docs/examples/mobility_ridesharing.html')

# Example sub-pages - Agriculture
@app.route('/docs/examples/agriculture/farm-management')
def docs_examples_agriculture_farm():
    """Agriculture Farm Management Example"""
    return render_template('docs/examples/agriculture_farm.html')

@app.route('/docs/examples/agriculture/crop-marketplace')
def docs_examples_agriculture_crop():
    """Agriculture Crop Marketplace Example"""
    return render_template('docs/examples/agriculture_crop.html')

# Example sub-pages - Healthcare
@app.route('/docs/examples/healthcare/telemedicine')
def docs_examples_healthcare_telemedicine():
    """Healthcare Telemedicine Example"""
    return render_template('docs/examples/healthcare_telemedicine.html')

@app.route('/docs/examples/healthcare/medication-delivery')
def docs_examples_healthcare_medication():
    """Healthcare Medication Delivery Example"""
    return render_template('docs/examples/healthcare_medication.html')

# Example sub-pages - Urban & Cleantech
@app.route('/docs/examples/urban/smart-building')
def docs_examples_urban_smartbuilding():
    """Urban Smart Building Example"""
    return render_template('docs/examples/urban_smartbuilding.html')

@app.route('/docs/examples/urban/waste-management')
def docs_examples_urban_waste():
    """Urban Waste Management Example"""
    return render_template('docs/examples/urban_waste.html')

@app.route('/docs/faq')
def docs_faq():
    """Frequently Asked Questions"""
    return render_template('docs/faq.html')

@app.route('/architecture-costs')
def architecture_costs():
    """Platform Architecture and Cost Analysis"""
    return render_template('architecture_costs.html')

@app.route('/docs/architects')
def docs_architects():
    """System Architects Guide"""
    return render_template('docs_architects.html')

@app.route('/docs/developers')
def docs_developers():
    """Software Development Guide"""
    return render_template('docs_developers.html')

@app.route('/docs/operations')
def docs_operations():
    """System Operations Guide"""
    return render_template('docs_operations.html')

@app.route('/generate-cost-pdf', methods=['POST'])
def generate_cost_pdf():
    """Generate PDF from cost estimate data"""
    try:
        cost_data = json.loads(request.form.get('cost_data', '{}'))
        
        class DotDict(dict):
            __getattr__ = dict.get
            __setattr__ = dict.__setitem__
            __delattr__ = dict.__delitem__
        
        def to_dotdict(d):
            if isinstance(d, dict):
                return DotDict({k: to_dotdict(v) for k, v in d.items()})
            return d
        
        capex = to_dotdict(cost_data.get('capex', {}))
        opex = to_dotdict(cost_data.get('opex', {}))
        
        capex_totals = DotDict({
            'year1': sum(v.get('year1', 0) for v in cost_data.get('capex', {}).values()),
            'year5': sum(v.get('year5', 0) for v in cost_data.get('capex', {}).values()),
            'year10': sum(v.get('year10', 0) for v in cost_data.get('capex', {}).values())
        })
        
        opex_totals = DotDict({
            'year1': sum(v.get('year1', 0) for v in cost_data.get('opex', {}).values()),
            'year5': sum(v.get('year5', 0) for v in cost_data.get('opex', {}).values()),
            'year10': sum(v.get('year10', 0) for v in cost_data.get('opex', {}).values())
        })
        
        html_content = render_template('cost_estimate_pdf.html',
            capex=capex,
            opex=opex,
            capex_totals=capex_totals,
            opex_totals=opex_totals,
            generated_date=datetime.now().strftime('%B %d, %Y')
        )
        
        pdf_file = io.BytesIO()
        HTML(string=html_content).write_pdf(pdf_file)
        pdf_file.seek(0)
        
        return Response(
            pdf_file.getvalue(),
            mimetype='application/pdf',
            headers={
                'Content-Disposition': 'attachment; filename=qnnex_cost_estimate.pdf'
            }
        )
    except Exception as e:
        logger.error(f"PDF generation error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/docs/integration/agriverse')
def docs_agriverse_integration():
    """Agriverse Integration Documentation"""
    try:
        with open('documentation/technical/AGRIVERSE_INTEGRATION.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Agriverse Integration", content=content)
    except FileNotFoundError:
        return render_template('documentation/integration/agriverse.html')

@app.route('/docs/user-guides/health-tech')
def docs_health_tech_user_guide():
    """Health Tech User Guide"""
    try:
        with open('documentation/user_guides/HEALTH_TECH_USER_GUIDE.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Health Tech CaaS User Guide", content=content)
    except FileNotFoundError:
        return render_template('documentation/user_guides/health_tech.html')

@app.route('/docs/user-guides/agriverse')
def docs_user_guides_agriverse():
    """Agriverse User Guide"""
    try:
        with open('documentation/user_guides/AGRIVERSE_USER_GUIDE.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Agriverse User Guide", content=content)
    except FileNotFoundError:
        return render_template('documentation/user_guides/agriverse.html')

@app.route('/docs/user-guides/business-digitization')
def docs_user_guides_business_digitization():
    """Business Digitization User Guide"""
    try:
        with open('documentation/user_guides/BUSINESS_DIGITIZATION_USER_GUIDE.md', 'r') as f:
            content = f.read()
        return render_template('documentation.html', title="Business Digitization User Guide", content=content)
    except FileNotFoundError:
        return render_template('documentation/user_guides/business_digitization.html')

@app.route('/docs/user-guides')
def docs_user_guides_index():
    """User Guides Index"""
    return render_template('documentation/user_guides_index.html')

@app.route('/docs/glossary')
def docs_glossary():
    """Glossary"""
    return render_template('documentation/glossary.html')

@app.route('/docs/release-notes')
def docs_release_notes():
    """Release Notes"""
    return render_template('documentation/release_notes.html')

@app.route('/docs/resources')
def docs_resources():
    """Resources"""
    return render_template('documentation/resources.html')

@app.route('/docs/getting-started')
def docs_getting_started():
    """Getting Started Guide"""
    return render_template('documentation/getting_started.html')

@app.route('/docs/integration')
def docs_integration_index():
    """Integration Index"""
    return render_template('documentation/integration_index.html')

@app.route('/docs/integration/bi')
def docs_bi_integration():
    """BI Integration Documentation"""
    return render_template('documentation/integration/bi.html')

@app.route('/docs/integration/blockchain')
def docs_blockchain_integration():
    """Blockchain Integration Documentation"""
    return render_template('documentation/integration/blockchain.html')

@app.route('/docs/integration/ecommerce')
def docs_ecommerce_integration():
    """E-Commerce Integration Documentation"""
    return render_template('documentation/integration/ecommerce.html')

@app.route('/docs/integration/ml')
def docs_ml_integration():
    """Machine Learning Integration Documentation"""
    return render_template('documentation/integration/ml.html')

@app.route('/docs/integration/nlp')
def docs_nlp_integration():
    """NLP Integration Documentation"""
    return render_template('documentation/integration/nlp.html')

@app.route('/docs/integration/payments')
def docs_payments_integration():
    """Payments Integration Documentation"""
    return render_template('documentation/integration/payments.html')

@app.route('/docs/integration/credit')
def docs_credit_integration():
    """Credit Integration Documentation"""
    return render_template('documentation/integration/credit.html')

@app.route('/docs/security')
def docs_security():
    """Security Documentation"""
    return render_template('documentation/security.html')

@app.route('/docs/tutorials')
def docs_tutorials():
    """Tutorials"""
    return render_template('documentation/tutorials.html')

@app.route('/agriverse-qnnex-integration')
def agriverse_qnnex_integration():
    """Agriverse-Qnnex Integration"""
    from datetime import datetime
    return render_template('agriverse_qnnex_integration.html', now=datetime.now())

@app.route('/agriverse-caas/signup')
def agriverse_caas_signup():
    """Agriverse CaaS Signup"""
    return render_template('agriverse_caas_signup.html')

@app.route('/agriverse-caas/login')
def agriverse_caas_login():
    """Agriverse CaaS Login"""
    return render_template('agriverse_caas_login.html')

@app.route('/agriverse-caas/sandbox')
def agriverse_caas_sandbox():
    """Agriverse CaaS Sandbox"""
    return render_template('agriverse_caas_sandbox.html')

@app.route('/download/presentation')
def download_presentation():
    """Download presentation"""
    try:
        return send_file('static/downloads/qnnex_presentation.pdf', 
                        as_attachment=True,
                        download_name='qnnex_presentation.pdf')
    except:
        return "Presentation not found", 404

@app.route('/download/presentation-pdf')
def download_presentation_pdf():
    """Download presentation PDF"""
    try:
        return send_file('static/downloads/qnnex_presentation.pdf', 
                        as_attachment=True,
                        download_name='qnnex_presentation.pdf')
    except:
        return "Presentation PDF not found", 404

# Route already defined
# @app.route('/download/qnnex-pdf')
# def download_qnnex_pdf_duplicate():
#     """Download Qnnex PDF"""
#     try:
#         return send_file('static/downloads/qnnex_documentation.pdf', 
#                         as_attachment=True,
#                         download_name='qnnex_documentation.pdf')
#     except:
#         return "Qnnex PDF not found", 404

@app.route('/status')
def system_status():
    """System Status"""
    return render_template('system_status.html')

@app.route('/presentations')
def presentations():
    """Presentations"""
    return render_template('presentations.html')

@app.route('/documentation')
def documentation_redirect():
    """Documentation redirect"""
    return redirect(url_for('docs_home'))

# Documentation routes (already defined elsewhere)
# These routes have been commented out to avoid conflicts with existing route functions
# @app.route('/docs/getting-started')
# def docs_getting_started():
#     """Documentation - Getting Started"""
#     return render_template('docs/getting_started.html')
# 
# @app.route('/docs/api-gateway/authentication')
# def docs_api_gateway_authentication():
#     """Documentation - API Gateway Authentication"""
#     return render_template('docs/api_gateway/authentication.html')
# 
# @app.route('/docs/sdk')
# def docs_sdk():
#     """Documentation - SDK"""
#     return render_template('docs/sdk.html')
# 
# @app.route('/docs/examples')
# def docs_examples():
#     """Documentation - Examples"""
#     return render_template('docs/examples.html')
# 
# @app.route('/docs/faq')
# def docs_faq():
#     """Documentation - FAQ"""
#     return render_template('docs/faq.html')

# Business Digitization Documentation routes
# Most of these routes are likely already defined elsewhere, commenting out to avoid conflicts
# @app.route('/business-digitization')
# def business_digitization():
#     """Business Digitization"""
#     return render_template('business_digitization/index.html')
# 
# @app.route('/integration/business-digitization/documentation')
# def integration_business_digitization_documentation():
#     """Integration - Business Digitization Documentation"""
#     return render_template('business_digitization/documentation/index.html')
# 
# @app.route('/business-digitization/documentation/api/authentication')
# def business_digitization_api_authentication():
#     """Business Digitization - API Authentication"""
#     return render_template('business_digitization/documentation/api/authentication.html')
# 
# @app.route('/business-digitization/documentation/api/rate-limits')
# def business_digitization_api_rate_limits():
#     """Business Digitization - API Rate Limits"""
#     return render_template('business_digitization/documentation/api/rate_limits.html')
# 
# @app.route('/business-digitization/documentation/api/overview')
# def business_digitization_api_overview():
#     """Business Digitization - API Overview"""
#     return render_template('business_digitization/documentation/api/overview.html')
# 
# @app.route('/signup')
# def signup():
#     """User Signup"""
#     return render_template('signup.html')

# Agriverse CaaS Capability routes are already defined elsewhere
# Our templates are in a different location than what's currently used
# Check lines 1814-1815 and 1899-1900 for the existing route definitions

@app.route('/quest-program')
def quest_program():
    """Quest Program"""
    return render_template('quest_program.html')

@app.route('/quest-impact')
def quest_impact():
    """Quest Impact"""
    return render_template('quest_impact.html')

# Route already defined in line 1421
# @app.route('/qnnex-revolution')
# def qnnex_revolution_duplicate():
#     """Qnnex Revolution"""
#     return render_template('qnnex_revolution.html')

# Route already defined in line 1071
# @app.route('/blogs')
# def blogs_duplicate():
#     """Blogs listing page"""
#     return render_template('blogs.html')

# Route already defined in line 350
# @app.route('/network-topology')
# def network_topology_duplicate():
#     """Network Topology visualization"""
#     return render_template('network_topology.html')

# Route already defined in line 355
# @app.route('/integration')
# def integration_duplicate():
#     """Integration Overview"""
#     return render_template('integration.html')

# Route already defined in line 345
# @app.route('/domain-management')
# def domain_management_duplicate():
#     """Domain Management"""
#     return render_template('domain_management.html')
    
# Route already defined in line 1461
# @app.route('/agriverse-caas/documentation')
# def agriverse_caas_documentation_duplicate():
#     """Agriverse CaaS Documentation"""
#     return render_template('agriverse_caas_documentation.html')
    
# Route already defined in line 1456
# @app.route('/agriverse-caas/contact')
# def agriverse_caas_contact_duplicate():
#     """Agriverse CaaS Contact Page"""
#     return render_template('agriverse_caas_contact.html')
    
# Route already defined in line 1451
# @app.route('/agriverse-caas/become-provider')
# def agriverse_caas_become_provider_duplicate():
#     """Agriverse CaaS Become Provider"""
#     return render_template('agriverse_caas_become_provider.html')
    
# Route already defined in line 2168
# @app.route('/agriverse-caas/signup')
# def agriverse_caas_signup_duplicate():
#     """Agriverse CaaS Signup"""
#     return render_template('agriverse_caas_signup.html')
    
# Route already defined in line 2173
# @app.route('/agriverse-caas/login')
# def agriverse_caas_login_duplicate():
#     """Agriverse CaaS Login"""
#     return render_template('agriverse_caas_login.html')

# Route already defined in line 2178
# @app.route('/agriverse-caas/sandbox')
# def agriverse_caas_sandbox_duplicate():
#     """Agriverse CaaS Sandbox"""
#     return render_template('agriverse_caas_sandbox.html')
    
# Route already defined in line 2163
# @app.route('/agriverse-qnnex-integration')
# def agriverse_qnnex_integration_duplicate():
#     """Agriverse Qnnex Integration"""
#     return render_template('agriverse_qnnex_integration.html')

@app.route('/api/docs/')
def api_docs_home():
    """API Documentation Home"""
    return render_template('api_docs.html')
    
@app.route('/api/docs/<api_id>')
def api_docs_specific(api_id):
    """API Documentation for Specific API"""
    return render_template('api_docs.html', api_id=api_id)

# Integration route endpoints
@app.route('/integration/bi/dashboard')
def integration_bi_dashboard():
    """Business Intelligence Dashboard Integration"""
    return render_template('bi_dashboard.html')

@app.route('/integration/ml/predict')
def integration_ml_predict():
    """Machine Learning Prediction Integration"""
    return render_template('ml_dashboard.html')

@app.route('/integration/nlp/analyze')
def integration_nlp_analyze():
    """Natural Language Processing Analysis Integration"""
    return render_template('nlp_dashboard.html')

@app.route('/integration/blockchain/chain')
def integration_blockchain_chain():
    """Blockchain Chain Integration"""
    return render_template('blockchain_dashboard.html')

@app.route('/integration/security')
def integration_security():
    """Security Integration"""
    return render_template('security/dashboard.html')

@app.route('/integration/api-gateway')
def integration_api_gateway():
    """API Gateway Integration"""
    return render_template('api_gateway.html')

@app.route('/integration/health-tech')
def integration_health_tech():
    """Health Tech Integration"""
    return render_template('health_tech/dashboard.html')

@app.route('/integration/health-tech/gateway')
def integration_health_tech_gateway():
    """Health Tech Gateway Integration"""
    return render_template('health_tech/gateway.html')

@app.route('/integration/business-digitization')
def integration_business_digitization():
    """Business Digitization Integration"""
    return render_template('business_digitization/dashboard.html')

@app.route('/integration/business-digitization/gateway')
def integration_business_digitization_gateway():
    """Business Digitization Gateway Integration"""
    return render_template('business_digitization/gateway.html')

@app.route('/integration/urban-cleantech')
def integration_urban_cleantech():
    """Urban Cleantech Integration"""
    return render_template('urban_cleantech/dashboard.html')

@app.route('/integration/urban-cleantech/gateway')
def integration_urban_cleantech_gateway():
    """Urban Cleantech Gateway Integration"""
    return render_template('urban_cleantech/gateway.html')

# Route already defined in line 917, which serves a different template
# We keep the documentation routes for health-tech and business-digitization

@app.route('/urban-cleantech/documentation/details')
def urban_cleantech_documentation_details():
    """Urban Cleantech Documentation Details"""
    return render_template('urban_cleantech/documentation/api.html')
    
@app.route('/docs/integration/urban-cleantech/caas')
def docs_integration_urban_cleantech_caas():
    """Urban Cleantech CaaS Documentation"""
    from datetime import datetime
    return render_template('documentation/integration/urban_cleantech_caas.html', now=datetime.now())
    
# Route already defined in line 1988
# @app.route('/docs/urban-cleantech/user-guide')
# def docs_urban_cleantech_user_guide_duplicate():
#     """Urban Cleantech User Guide"""
#     return render_template('urban_cleantech/user_guide.html')
    
@app.route('/urban-cleantech/documentation/api-reference')
def urban_cleantech_documentation_api_reference():
    """Urban Cleantech API Reference"""
    from datetime import datetime
    # Using the health tech API reference as a template since it exists
    return render_template('health_tech/api_reference.html', now=datetime.now(), domain="Urban Cleantech")
    
# SDK documentation with optional language parameter
@app.route('/urban-cleantech/documentation/sdk', methods=['GET'])
@app.route('/urban-cleantech/documentation/sdk/<language>', methods=['GET'])
def urban_cleantech_documentation_sdk(language=None):
    """Urban Cleantech SDK Documentation by Language"""
    from datetime import datetime
    # Using the health tech SDK template since it exists
    return render_template('health_tech/documentation/sdk.html', language=language, now=datetime.now(), domain="Urban Cleantech")
    
# Route already defined in line 478
# @app.route('/health-tech/documentation')
# def health_tech_documentation_duplicate():
#     """Health Tech Documentation"""
#     return render_template('health_tech/documentation/api.html')
    
# Route already defined in line 719
# @app.route('/business-digitization/documentation')
# def business_digitization_documentation_duplicate():
#     """Business Digitization Documentation"""
#     return render_template('business_digitization/documentation/api.html')

@app.route('/integration/ecommerce')
def integration_ecommerce():
    """eCommerce Integration"""
    return render_template('ecommerce_dashboard.html')

@app.route('/integration/credit')
def integration_credit():
    """Credit Integration"""
    return render_template('credit_dashboard.html')

@app.route('/integration/lending')
def integration_lending():
    """Lending Integration"""
    return render_template('lending_dashboard.html')

@app.route('/integration/insurance')
def integration_insurance():
    """Insurance Integration"""
    return render_template('insurance_dashboard.html')

@app.route('/integration/supply-chain')
def integration_supply_chain():
    """Supply Chain Integration"""
    return render_template('supply_chain_dashboard.html')

# Route already defined in line 1426
# @app.route('/stripe-checkout')
# def stripe_checkout_duplicate():
#     """Stripe Checkout"""
#     return render_template('stripe_checkout.html')

@app.route('/integration/payments/integration')
def integration_payments_integration():
    """Payments Integration"""
    return render_template('payments_integration.html')

# Additional missing routes
@app.route('/documentation')
def documentation():
    """Documentation page"""
    return render_template('documentation.html')

# Route already defined in line 2235
# @app.route('/presentations')
# def presentations_duplicate():
#     """Presentations page"""
#     return render_template('presentations.html')

@app.route('/docs/integration/ml')
def docs_integration_ml():
    """ML Integration Documentation"""
    return render_template('docs/integration/ml.html')

@app.route('/docs/integration/nlp')
def docs_integration_nlp():
    """NLP Integration Documentation"""
    return render_template('docs/integration/nlp.html')

# Route already defined in line 1428
# @app.route('/qnnex-revolution')
# def qnnex_revolution_duplicate():
#     """Qnnex Revolution"""
#     return render_template('qnnex_revolution.html')

# Route already defined in line 1572
# @app.route('/download/qnnex-pdf')
# def download_qnnex_pdf_duplicate():
#     """Download Qnnex PDF Documentation"""
#     # In a real application, this would return a PDF file
#     # For now, we'll redirect to the documentation page
#     return redirect(url_for('documentation'))

# Route already defined in line 2246
# @app.route('/quest-program')
# def quest_program_duplicate():
#     """Quest Program"""
#     return render_template('quest_program.html')

@app.route('/download/project-archive')
def download_project_archive():
    """Download the complete project source code archive"""
    archive_path = os.path.join(app.static_folder, 'qnnex-project-complete.tar.gz')
    if os.path.exists(archive_path):
        return send_file(archive_path, as_attachment=True, download_name='qnnex-project-complete.tar.gz')
    return "Archive not found. Please regenerate.", 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)