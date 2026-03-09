"""
API routes for the Beckn Registry
"""
import json
import logging
from flask import Blueprint, request, jsonify
from beckn.common.utils import create_error, log_request_response
from beckn.common.schemas import validate_schema
from beckn.registry.controllers import (
    lookup_controller, subscribe_controller, 
    unsubscribe_controller, update_controller
)
from beckn.registry.domain_controllers import (
    get_domains_controller,
    get_domain_controller,
    create_domain_controller,
    update_domain_controller,
    delete_domain_controller,
    search_domains_controller,
    get_domain_inheritance_tree_controller
)

logger = logging.getLogger(__name__)

registry_bp = Blueprint('registry', __name__)

@registry_bp.route('/lookup', methods=['POST'])
def lookup():
    """
    Registry lookup endpoint
    """
    try:
        data = request.json
        log_request_response("Request", "lookup", data)

        # Validate the request
        is_valid, error_msg = validate_schema(data, "registry_lookup")
        if not is_valid:
            error = create_error("REGISTRY_REQUEST_VALIDATION_FAILED", error_msg)
            return jsonify(error), 400

        # Process the lookup request
        result = lookup_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in lookup endpoint: {str(e)}")
        error = create_error("REGISTRY_LOOKUP_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/lookup', methods=['POST'])
def api_lookup():
    """
    Alias for lookup to support frontend API naming
    """
    return lookup()

@registry_bp.route('/subscribe', methods=['POST'])
def subscribe():
    """
    Registry subscribe endpoint
    """
    try:
        data = request.json
        log_request_response("Request", "subscribe", data)

        # Validate the request
        required_fields = [
            'subscriber_id', 'subscriber_url', 'type', 
            'signing_public_key'
        ]
        
        # Check for domain - either 'domain' (for backward compatibility) or 'domains' list is required
        if 'domain' not in data and ('domains' not in data or not data['domains']):
            error = create_error(
                "REGISTRY_REQUEST_VALIDATION_FAILED", 
                "Either 'domain' or 'domains' field is required"
            )
            return jsonify(error), 400
        
        # If domains is provided, make sure it's a list
        if 'domains' in data and not isinstance(data['domains'], list):
            error = create_error(
                "REGISTRY_REQUEST_VALIDATION_FAILED",
                "'domains' must be a list of domain names"
            )
            return jsonify(error), 400
            
        # Ensure domain field is present for backward compatibility if domains is used
        if 'domains' in data and data['domains'] and 'domain' not in data:
            # Use the first domain as the primary domain
            data['domain'] = data['domains'][0]
        
        for field in required_fields:
            if field not in data:
                error = create_error("REGISTRY_REQUEST_VALIDATION_FAILED", f"Missing required field: {field}")
                return jsonify(error), 400

        # Process the subscribe request
        result = subscribe_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in subscribe endpoint: {str(e)}")
        error = create_error("REGISTRY_SUBSCRIBE_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/subscribe', methods=['POST'])
def api_subscribe():
    """
    Alias for subscribe to support frontend API naming
    """
    return subscribe()

@registry_bp.route('/unsubscribe', methods=['POST'])
def unsubscribe():
    """
    Registry unsubscribe endpoint
    """
    try:
        data = request.json
        log_request_response("Request", "unsubscribe", data)

        # Validate the request
        if 'subscriber_id' not in data:
            error = create_error("REGISTRY_REQUEST_VALIDATION_FAILED", "Missing required field: subscriber_id")
            return jsonify(error), 400

        # Process the unsubscribe request
        result = unsubscribe_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in unsubscribe endpoint: {str(e)}")
        error = create_error("REGISTRY_UNSUBSCRIBE_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/unsubscribe', methods=['POST'])
def api_unsubscribe():
    """
    Alias for unsubscribe to support frontend API naming
    """
    return unsubscribe()

@registry_bp.route('/update', methods=['POST'])
def update():
    """
    Registry update endpoint
    """
    try:
        data = request.json
        log_request_response("Request", "update", data)

        # Validate the request
        if 'subscriber_id' not in data:
            error = create_error("REGISTRY_REQUEST_VALIDATION_FAILED", "Missing required field: subscriber_id")
            return jsonify(error), 400

        # Process the update request
        result = update_controller(data)
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"Error in update endpoint: {str(e)}")
        error = create_error("REGISTRY_UPDATE_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/update', methods=['POST'])
def api_update():
    """
    Alias for update to support frontend API naming
    """
    return update()

@registry_bp.route('/list', methods=['GET'])
def list_subscribers():
    """
    List all subscribers
    """
    try:
        from models import Subscriber
        
        subscribers = Subscriber.query.all()
        subscriber_list = [subscriber.to_dict() for subscriber in subscribers]
        
        return jsonify({"subscribers": subscriber_list})
    
    except Exception as e:
        logger.error(f"Error listing subscribers: {str(e)}")
        error = create_error("REGISTRY_LIST_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/subscribers', methods=['GET'])
def api_list_subscribers():
    """
    Alias for list_subscribers to support frontend API naming
    """
    return list_subscribers()

# Domain Management Endpoints

@registry_bp.route('/domains', methods=['GET'])
def get_domains():
    """
    Get all available domains in the registry
    """
    try:
        result = get_domains_controller()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error getting domains: {str(e)}")
        error = create_error("REGISTRY_DOMAIN_ERROR", str(e))
        return jsonify(error), 500

# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/domains', methods=['GET'])
def api_get_domains():
    """
    Alias for get_domains to support frontend API naming
    """
    return get_domains()

@registry_bp.route('/domains/<domain_name>', methods=['GET'])
def get_domain(domain_name):
    """
    Get details of a specific domain
    """
    try:
        result = get_domain_controller(domain_name)
        if "error" in result:
            return jsonify(result), 404
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error getting domain {domain_name}: {str(e)}")
        error = create_error("REGISTRY_DOMAIN_ERROR", str(e))
        return jsonify(error), 500

# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/domains/<domain_name>', methods=['GET'])
def api_get_domain(domain_name):
    """
    Alias for get_domain to support frontend API naming
    """
    return get_domain(domain_name)

@registry_bp.route('/domains', methods=['POST'])
def create_domain():
    """
    Create a new domain in the registry
    """
    try:
        data = request.json
        log_request_response("Request", "create_domain", data)
        
        # Validate required fields
        required_fields = [
            'name', 'display_name', 'description', 
            'version', 'schema'
        ]
        
        for field in required_fields:
            if field not in data:
                error = create_error("REGISTRY_REQUEST_VALIDATION_FAILED", f"Missing required field: {field}")
                return jsonify(error), 400
                
        result = create_domain_controller(data)
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result), 201
    except Exception as e:
        logger.error(f"Error creating domain: {str(e)}")
        error = create_error("REGISTRY_DOMAIN_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/domains', methods=['POST'])
def api_create_domain():
    """
    Alias for create_domain to support frontend API naming
    """
    return create_domain()

@registry_bp.route('/domains/<domain_name>', methods=['PUT'])
def update_domain(domain_name):
    """
    Update an existing domain in the registry
    """
    try:
        data = request.json
        log_request_response("Request", f"update_domain/{domain_name}", data)
        
        result = update_domain_controller(domain_name, data)
        if "error" in result:
            return jsonify(result), 404
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error updating domain {domain_name}: {str(e)}")
        error = create_error("REGISTRY_DOMAIN_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/domains/<domain_name>', methods=['PUT'])
def api_update_domain(domain_name):
    """
    Alias for update_domain to support frontend API naming
    """
    return update_domain(domain_name)

@registry_bp.route('/domains/<domain_name>', methods=['DELETE'])
def delete_domain(domain_name):
    """
    Delete a domain from the registry
    """
    try:
        result = delete_domain_controller(domain_name)
        if "error" in result:
            return jsonify(result), 404
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error deleting domain {domain_name}: {str(e)}")
        error = create_error("REGISTRY_DOMAIN_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/domains/<domain_name>', methods=['DELETE'])
def api_delete_domain(domain_name):
    """
    Alias for delete_domain to support frontend API naming
    """
    return delete_domain(domain_name)

@registry_bp.route('/domains/search', methods=['POST'])
def search_domains():
    """
    Search domains with various filter criteria
    """
    try:
        query_params = request.json
        log_request_response("Request", "search_domains", query_params)
        
        result = search_domains_controller(query_params)
        
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error searching domains: {str(e)}")
        error = create_error("REGISTRY_DOMAIN_SEARCH_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/domains/search', methods=['POST']) 
def api_search_domains():
    """
    Alias for search_domains to support frontend API naming
    """
    return search_domains()

@registry_bp.route('/domains/<domain_name>/inheritance-tree', methods=['GET'])
def get_domain_inheritance_tree(domain_name):
    """
    Get inheritance tree for a domain
    """
    try:
        result = get_domain_inheritance_tree_controller(domain_name)
        
        if "error" in result:
            return jsonify(result), 404
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error getting domain inheritance tree for {domain_name}: {str(e)}")
        error = create_error("REGISTRY_DOMAIN_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/domains/<domain_name>/tree', methods=['GET'])
def api_get_domain_tree(domain_name):
    """
    Alias for get_domain_inheritance_tree to support frontend API naming
    """
    return get_domain_inheritance_tree(domain_name)

@registry_bp.route('/lookup/multi-domain', methods=['POST'])
def lookup_multi_domain():
    """
    Registry lookup endpoint with multi-domain capability
    This allows filtering subscribers by multiple domain capabilities
    """
    try:
        data = request.json
        log_request_response("Request", "lookup_multi_domain", data)
        
        # Special handling for multiple domains
        if 'domains' in data and isinstance(data['domains'], list):
            response = {
                "subscribers": []
            }
            
            # For each domain in the request, collect matching subscribers
            subscriber_ids = set()
            for domain in data['domains']:
                # Create a modified lookup request with the single domain
                domain_data = dict(data)
                domain_data['domain'] = domain
                if 'domains' in domain_data:
                    del domain_data['domains']
                    
                # Process domain-specific lookup
                domain_result = lookup_controller(domain_data)
                
                # Add unique subscribers to the response
                for subscriber in domain_result.get('subscribers', []):
                    sub_id = subscriber['subscriber_id']
                    if sub_id not in subscriber_ids:
                        subscriber_ids.add(sub_id)
                        response['subscribers'].append(subscriber)
                        
            return jsonify(response)
        
        # Fall back to regular lookup for single domain queries
        return lookup()
    except Exception as e:
        logger.error(f"Error in multi-domain lookup endpoint: {str(e)}")
        error = create_error("REGISTRY_LOOKUP_ERROR", str(e))
        return jsonify(error), 500
        
# Add an alias for the frontend that uses /api/ prefix
@registry_bp.route('/api/lookup/multi-domain', methods=['POST'])
def api_lookup_multi_domain():
    """
    Alias for lookup_multi_domain to support frontend API naming
    """
    return lookup_multi_domain()
