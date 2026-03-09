"""
API routes for the Qnnex Application Platform (QAP)
"""
import json
import logging
import time
from flask import Blueprint, request, jsonify, current_app
from beckn.common.utils import (
    create_context, create_ack_response, create_error,
    log_request_response, send_http_request
)
from beckn.common.schemas import validate_schema
from beckn.common.auth import sign_request, load_key_pair
from beckn.qap.controllers import (
    search_controller, on_search_controller,
    select_controller, on_select_controller,
    init_controller, on_init_controller,
    confirm_controller, on_confirm_controller
)
from config import (
    BAP_ID, BAP_URI, BAP_COUNTRY, BAP_CITY, BAP_TTL,
    AUTH_PRIVATE_KEY_PATH, AUTH_PUBLIC_KEY_PATH
)

logger = logging.getLogger(__name__)

bap_bp = Blueprint('qap', __name__)

# Load key pair for authentication
private_key_pem, public_key_pem = load_key_pair(AUTH_PRIVATE_KEY_PATH, AUTH_PUBLIC_KEY_PATH)

@bap_bp.route('/search', methods=['POST'])
def search():
    """
    QAP search endpoint
    """
    try:
        data = request.json
        logger.debug(f"Received search request: {json.dumps(data)}")

        # Validate the request
        is_valid, error_msg = validate_schema(data, "search")
        if not is_valid:
            error = create_error("QAP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the search request
        result = search_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in search endpoint: {str(e)}")
        error = create_error("QAP_SEARCH_ERROR", str(e))
        return jsonify(error), 500

@bap_bp.route('/on_search', methods=['POST'])
def on_search():
    """
    QAP on_search callback endpoint
    """
    try:
        data = request.json
        log_request_response("Response", "on_search", data)

        # Validate the response
        is_valid, error_msg = validate_schema(data, "on_search")
        if not is_valid:
            error = create_error("BAP_RESPONSE_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the on_search response
        result = on_search_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in on_search endpoint: {str(e)}")
        error = create_error("BAP_ON_SEARCH_ERROR", str(e))
        return jsonify(error), 500

@bap_bp.route('/select', methods=['POST'])
def select():
    """
    QAP select endpoint
    """
    try:
        data = request.json
        logger.debug(f"Received select request: {json.dumps(data)}")

        # Validate the request
        is_valid, error_msg = validate_schema(data, "select")
        if not is_valid:
            error = create_error("QAP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the select request
        result = select_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in select endpoint: {str(e)}")
        error = create_error("BAP_SELECT_ERROR", str(e))
        return jsonify(error), 500

@bap_bp.route('/on_select', methods=['POST'])
def on_select():
    """
    QAP on_select callback endpoint
    """
    try:
        data = request.json
        log_request_response("Response", "on_select", data)

        # Validate the response
        is_valid, error_msg = validate_schema(data, "on_select")
        if not is_valid:
            error = create_error("BAP_RESPONSE_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the on_select response
        result = on_select_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in on_select endpoint: {str(e)}")
        error = create_error("BAP_ON_SELECT_ERROR", str(e))
        return jsonify(error), 500

@bap_bp.route('/init', methods=['POST'])
def init():
    """
    QAP init endpoint
    """
    try:
        data = request.json
        logger.debug(f"Received init request: {json.dumps(data)}")

        # Validate the request
        is_valid, error_msg = validate_schema(data, "init")
        if not is_valid:
            error = create_error("QAP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the init request
        result = init_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in init endpoint: {str(e)}")
        error = create_error("BAP_INIT_ERROR", str(e))
        return jsonify(error), 500

@bap_bp.route('/on_init', methods=['POST'])
def on_init():
    """
    QAP on_init callback endpoint
    """
    try:
        data = request.json
        log_request_response("Response", "on_init", data)

        # Validate the response
        is_valid, error_msg = validate_schema(data, "on_init")
        if not is_valid:
            error = create_error("BAP_RESPONSE_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the on_init response
        result = on_init_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in on_init endpoint: {str(e)}")
        error = create_error("BAP_ON_INIT_ERROR", str(e))
        return jsonify(error), 500

@bap_bp.route('/confirm', methods=['POST'])
def confirm():
    """
    QAP confirm endpoint
    """
    try:
        data = request.json
        logger.debug(f"Received confirm request: {json.dumps(data)}")

        # Validate the request
        is_valid, error_msg = validate_schema(data, "confirm")
        if not is_valid:
            error = create_error("QAP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the confirm request
        result = confirm_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in confirm endpoint: {str(e)}")
        error = create_error("BAP_CONFIRM_ERROR", str(e))
        return jsonify(error), 500

@bap_bp.route('/on_confirm', methods=['POST'])
def on_confirm():
    """
    QAP on_confirm callback endpoint
    """
    try:
        data = request.json
        log_request_response("Response", "on_confirm", data)

        # Validate the response
        is_valid, error_msg = validate_schema(data, "on_confirm")
        if not is_valid:
            error = create_error("BAP_RESPONSE_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the on_confirm response
        result = on_confirm_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in on_confirm endpoint: {str(e)}")
        error = create_error("BAP_ON_CONFIRM_ERROR", str(e))
        return jsonify(error), 500

@bap_bp.route('/trigger_search', methods=['POST'])
def trigger_search():
    """
    Trigger a search request to BPPs
    """
    try:
        data = request.json
        domain = data.get('domain', 'retail')
        intent = data.get('intent', {})
        
        # Create context
        context = create_context(
            domain=domain,
            action="search",
            bap_id=BAP_ID,
            bap_uri=BAP_URI,
            country=BAP_COUNTRY,
            city=BAP_CITY,
            ttl=BAP_TTL
        )
        
        # Create search request
        search_request = {
            "context": context,
            "message": {
                "intent": intent
            }
        }
        
        # Validate the request
        is_valid, error_msg = validate_schema(search_request, "search")
        if not is_valid:
            error = create_error("QAP_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400
        
        # Sign the request
        auth_header = sign_request(search_request, private_key_pem)
        
        # Find BPPs from registry
        registry_request = {
            "subscriber_id": BAP_ID,
            "type": "QPP",
            "domain": domain,
            "country": BAP_COUNTRY,
            "city": BAP_CITY
        }
        
        registry_url = current_app.config.get('REGISTRY_URL') + "/lookup"
        registry_response = send_http_request(registry_url, "POST", data=registry_request)
        
        if not registry_response or "subscribers" not in registry_response:
            error = create_error("QAP_REGISTRY_LOOKUP_ERROR", "Failed to get BPPs from registry")
            return jsonify(error), 500
        
        # Send search request to all BPPs
        success_responses = 0
        for qpp in registry_response.get("subscribers", []):
            bpp_id = qpp.get("subscriber_id")
            bpp_uri = qpp.get("subscriber_url")
            
            if not bpp_uri:
                logger.warning(f"QPP {bpp_id} has no URI, skipping")
                continue
            
            # Update context with QPP info
            search_request["context"]["bpp_id"] = bpp_id
            search_request["context"]["bpp_uri"] = bpp_uri
            
            # Send request to QPP
            headers = {
                "Content-Type": "application/json",
                **auth_header
            }
            
            search_url = f"{bpp_uri}/search"
            response = send_http_request(search_url, "POST", headers=headers, data=search_request)
            
            if response:
                success_responses += 1
        
        # Return success message
        return jsonify({
            "message": f"Search request sent to {success_responses} BPPs",
            "transaction_id": context.get("transaction_id")
        })
    
    except Exception as e:
        logger.error(f"Error in trigger_search endpoint: {str(e)}")
        error = create_error("QAP_TRIGGER_SEARCH_ERROR", str(e))
        return jsonify(error), 500
