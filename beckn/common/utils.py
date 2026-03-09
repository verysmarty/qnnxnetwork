"""
Utility functions for the Qnnex Platform implementation
"""
import json
import uuid
import time
import datetime
import logging
from urllib.parse import urlparse
import requests
from flask import current_app

logger = logging.getLogger(__name__)

def generate_message_id():
    """Generate a unique message ID"""
    return str(uuid.uuid4())

def generate_transaction_id():
    """Generate a unique transaction ID"""
    return str(uuid.uuid4())

def get_timestamp():
    """Get the current timestamp in ISO format"""
    return datetime.datetime.utcnow().isoformat()

def create_context(domain, action, qap_id=None, qap_uri=None, qpp_id=None, qpp_uri=None, transaction_id=None, message_id=None, city=None, country=None, ttl=None):
    """
    Create a context object for Qnnex Platform messages
    
    Args:
        domain: Domain of the message
        action: Action being performed
        qap_id: QAP ID
        qap_uri: QAP URI
        qpp_id: QPP ID
        qpp_uri: QPP URI
        transaction_id: Transaction ID
        message_id: Message ID
        city: City code
        country: Country code
        ttl: Time to live in minutes
    
    Returns:
        dict: Context object
    """
    context = {
        "domain": domain,
        "action": action,
        "core_version": "1.1.0",
        "message_id": message_id or generate_message_id(),
        "timestamp": get_timestamp()
    }
    
    if city:
        context["city"] = city
    
    if country:
        context["country"] = country
    
    if transaction_id:
        context["transaction_id"] = transaction_id
    
    if qap_id:
        context["qap_id"] = qap_id
    
    if qap_uri:
        context["qap_uri"] = qap_uri
    
    if qpp_id:
        context["qpp_id"] = qpp_id
    
    if qpp_uri:
        context["qpp_uri"] = qpp_uri
        
    if ttl:
        context["ttl"] = str(ttl)
    
    return context

def create_error(code, message, type="DOMAIN-ERROR", path=None):
    """
    Create a standardized error object
    
    Args:
        code: Error code
        message: Error message
        type: Error type
        path: Path where the error occurred
        
    Returns:
        dict: Error object
    """
    error = {
        "type": type,
        "code": code,
        "message": message
    }
    
    if path:
        error["path"] = path
    
    return error

def create_ack_response(context, status="ACK", error=None):
    """
    Create an acknowledgement response
    
    Args:
        context: Context from the request
        status: Status of the acknowledgement (ACK/NACK)
        error: Error object if status is NACK
        
    Returns:
        dict: Acknowledgement response
    """
    response = {
        "context": context,
        "message": {
            "ack": {
                "status": status
            }
        }
    }
    
    if error and status == "NACK":
        response["error"] = error
    
    return response

def is_valid_url(url):
    """
    Check if a URL is valid
    
    Args:
        url: URL to check
        
    Returns:
        bool: True if valid, False otherwise
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False

def send_http_request(url, method="POST", headers=None, data=None, timeout=30):
    """
    Send an HTTP request and return the response
    
    Args:
        url: URL to send the request to
        method: HTTP method
        headers: Request headers
        data: Request data
        timeout: Request timeout in seconds
        
    Returns:
        dict: Response data
    """
    if not is_valid_url(url):
        logger.error(f"Invalid URL: {url}")
        return None
    
    if headers is None:
        headers = {}
    
    if 'Content-Type' not in headers:
        headers['Content-Type'] = 'application/json'
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, headers=headers, timeout=timeout)
        elif method.upper() == "POST":
            response = requests.post(url, headers=headers, data=json.dumps(data) if data else None, timeout=timeout)
        elif method.upper() == "PUT":
            response = requests.put(url, headers=headers, data=json.dumps(data) if data else None, timeout=timeout)
        elif method.upper() == "DELETE":
            response = requests.delete(url, headers=headers, timeout=timeout)
        else:
            logger.error(f"Unsupported HTTP method: {method}")
            return None
        
        if response.status_code >= 200 and response.status_code < 300:
            try:
                return response.json()
            except ValueError:
                return {"data": response.text}
        else:
            logger.error(f"HTTP request failed with status code {response.status_code}: {response.text}")
            return None
    
    except requests.exceptions.RequestException as e:
        logger.error(f"HTTP request error: {str(e)}")
        return None

def log_request_response(direction, action, data):
    """
    Log request or response data
    
    Args:
        direction: "Request" or "Response"
        action: Action being performed
        data: Data to log
    """
    logger.info(f"{direction} - {action}")
    logger.debug(f"{direction} Data: {json.dumps(data)}")
