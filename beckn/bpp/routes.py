"""
API routes for the Qnnex Provider Platform (QPP)
"""
import json
import logging
from flask import Blueprint, request, jsonify, current_app
from beckn.common.utils import (
    create_context, create_ack_response, create_error,
    log_request_response, send_http_request
)
from beckn.common.schemas import validate_schema
from beckn.common.auth import verify_signature, sign_request, load_key_pair
from beckn.qpp.controllers import (
    search_controller, select_controller,
    init_controller, confirm_controller
)
from config import (
    BPP_ID, BPP_URI, BPP_COUNTRY, BPP_CITY,
    AUTH_PRIVATE_KEY_PATH, AUTH_PUBLIC_KEY_PATH
)

logger = logging.getLogger(__name__)

bpp_bp = Blueprint('qpp', __name__)

# Load key pair for authentication
private_key_pem, public_key_pem = load_key_pair(AUTH_PRIVATE_KEY_PATH, AUTH_PUBLIC_KEY_PATH)

@bpp_bp.route('/search', methods=['POST'])
def search():
    """
    QPP search endpoint
    """
    try:
        data = request.json
        log_request_response("Request", "search", data)

        # Validate the request
        is_valid, error_msg = validate_schema(data, "search")
        if not is_valid:
            error = create_error("QPP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400
        
        # Verify signature (optional)
        # auth_header = request.headers.get('Authorization')
        # if auth_header:
        #     is_valid = verify_signature(data, auth_header, bap_public_key)
        #     if not is_valid:
        #         error = create_error("QPP_SIGNATURE_VERIFICATION_FAILED", "Invalid signature")
        #         return jsonify(error), 401

        # Process the search request and create acknowledgement
        ack = search_controller(data)
        
        return jsonify(ack)
    
    except Exception as e:
        logger.error(f"Error in search endpoint: {str(e)}")
        context = data.get("context", {}) if 'data' in locals() else {}
        error = create_error("QPP_SEARCH_ERROR", str(e))
        return jsonify(create_ack_response(context, "NACK", error)), 500

@bpp_bp.route('/select', methods=['POST'])
def select():
    """
    QPP select endpoint
    """
    try:
        data = request.json
        log_request_response("Request", "select", data)

        # Validate the request
        is_valid, error_msg = validate_schema(data, "select")
        if not is_valid:
            error = create_error("QPP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the select request and create acknowledgement
        ack = select_controller(data)
        
        return jsonify(ack)
    
    except Exception as e:
        logger.error(f"Error in select endpoint: {str(e)}")
        context = data.get("context", {}) if 'data' in locals() else {}
        error = create_error("BPP_SELECT_ERROR", str(e))
        return jsonify(create_ack_response(context, "NACK", error)), 500

@bpp_bp.route('/init', methods=['POST'])
def init():
    """
    QPP init endpoint
    """
    try:
        data = request.json
        log_request_response("Request", "init", data)

        # Validate the request
        is_valid, error_msg = validate_schema(data, "init")
        if not is_valid:
            error = create_error("QPP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the init request and create acknowledgement
        ack = init_controller(data)
        
        return jsonify(ack)
    
    except Exception as e:
        logger.error(f"Error in init endpoint: {str(e)}")
        context = data.get("context", {}) if 'data' in locals() else {}
        error = create_error("BPP_INIT_ERROR", str(e))
        return jsonify(create_ack_response(context, "NACK", error)), 500

@bpp_bp.route('/confirm', methods=['POST'])
def confirm():
    """
    QPP confirm endpoint
    """
    try:
        data = request.json
        log_request_response("Request", "confirm", data)

        # Validate the request
        is_valid, error_msg = validate_schema(data, "confirm")
        if not is_valid:
            error = create_error("QPP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the confirm request and create acknowledgement
        ack = confirm_controller(data)
        
        return jsonify(ack)
    
    except Exception as e:
        logger.error(f"Error in confirm endpoint: {str(e)}")
        context = data.get("context", {}) if 'data' in locals() else {}
        error = create_error("BPP_CONFIRM_ERROR", str(e))
        return jsonify(create_ack_response(context, "NACK", error)), 500

@bpp_bp.route('/add_catalog_item', methods=['POST'])
def add_catalog_item():
    """
    Add an item to the QPP catalog
    """
    try:
        data = request.json
        
        # Validate input
        required_fields = ['provider_id', 'name', 'price']
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"Missing required field: {field}"}), 400
        
        # Create catalog item
        from models import Catalog
        from app import db
        
        item = Catalog(
            provider_id=data.get('provider_id'),
            item_id=data.get('item_id', f"item_{data.get('provider_id')}_{int(time.time())}"),
            name=data.get('name'),
            description=data.get('description', ''),
            category_id=data.get('category_id', ''),
            price=data.get('price'),
            available=data.get('available', True)
        )
        
        db.session.add(item)
        db.session.commit()
        
        return jsonify({"success": True, "item": item.to_dict()})
    
    except Exception as e:
        logger.error(f"Error adding catalog item: {str(e)}")
        return jsonify({"error": str(e)}), 500

@bpp_bp.route('/catalog', methods=['GET'])
def get_catalog():
    """
    Get all items in the QPP catalog
    """
    try:
        from models import Catalog
        
        items = Catalog.query.all()
        return jsonify({
            "items": [item.to_dict() for item in items]
        })
    
    except Exception as e:
        logger.error(f"Error getting catalog: {str(e)}")
        return jsonify({"error": str(e)}), 500
