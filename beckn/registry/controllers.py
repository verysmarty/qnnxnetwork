"""
Controller functions for the Beckn Registry
"""
import json
import logging
from app import db
from models import Subscriber
from beckn.common.utils import is_valid_url, create_error

logger = logging.getLogger(__name__)

def lookup_controller(data):
    """
    Controller for lookup requests
    
    Args:
        data: Lookup request data
        
    Returns:
        dict: Lookup response
    """
    try:
        # Extract lookup criteria
        subscriber_id = data.get("subscriber_id")
        subscriber_type = data.get("type")
        domain = data.get("domain")
        country = data.get("country")
        city = data.get("city")
        
        # Build query
        query = db.session.query(Subscriber)
        
        if subscriber_id:
            query = query.filter(Subscriber.subscriber_id == subscriber_id)
        
        if subscriber_type:
            query = query.filter(Subscriber.type == subscriber_type)
        
        if domain:
            # Either primary domain matches OR this domain is in the subscriber's domains
            from models import Domain, domain_subscriber
            domain_obj = Domain.query.filter_by(name=domain).first()
            
            if domain_obj:
                # Check if the domain is in the subscriber's capabilities list
                query = query.filter(
                    (Subscriber.primary_domain == domain) | 
                    (Subscriber.id.in_(
                        db.session.query(domain_subscriber.c.subscriber_id)
                        .filter(domain_subscriber.c.domain_id == domain_obj.id)
                    ))
                )
            else:
                # If domain doesn't exist in the domains table, just filter by primary domain
                query = query.filter(Subscriber.primary_domain == domain)
        
        if country:
            query = query.filter(Subscriber.country == country)
        
        if city:
            query = query.filter(Subscriber.city == city)
        
        # Execute query
        subscribers = query.filter(Subscriber.status == "ACTIVE").all()
        
        # Format response
        response = {
            "subscribers": [subscriber.to_dict() for subscriber in subscribers]
        }
        
        return response
    
    except Exception as e:
        logger.error(f"Error in lookup controller: {str(e)}")
        raise

def subscribe_controller(data):
    """
    Controller for subscribe requests
    
    Args:
        data: Subscribe request data
        
    Returns:
        dict: Subscribe response
    """
    try:
        # Extract data
        subscriber_id = data.get("subscriber_id")
        subscriber_url = data.get("subscriber_url")
        subscriber_type = data.get("type")
        primary_domain = data.get("domain")  # For backward compatibility
        domains = data.get("domains", [])  # New field for multiple domains
        city = data.get("city")
        country = data.get("country")
        signing_public_key = data.get("signing_public_key")
        capabilities = data.get("capabilities", {})
        
        # Validate URL
        if not is_valid_url(subscriber_url):
            return {
                "error": {
                    "code": "INVALID_SUBSCRIBER_URL",
                    "message": "Subscriber URL is not valid"
                }
            }
        
        # Check if subscriber already exists
        existing_subscriber = Subscriber.query.filter_by(subscriber_id=subscriber_id).first()
        
        if existing_subscriber:
            return {
                "error": {
                    "code": "SUBSCRIBER_ALREADY_EXISTS",
                    "message": f"Subscriber with ID {subscriber_id} already exists"
                }
            }
        
        # Create new subscriber
        subscriber = Subscriber(
            subscriber_id=subscriber_id,
            subscriber_url=subscriber_url,
            type=subscriber_type,
            primary_domain=primary_domain,
            city=city,
            country=country,
            signing_public_key=signing_public_key,
            capabilities=json.dumps(capabilities) if capabilities else None,
            status="ACTIVE"
        )
        
        db.session.add(subscriber)
        db.session.commit()
        
        # Add domains if specified
        if domains:
            from models import Domain
            
            # Get domain objects
            for domain_name in domains:
                domain = Domain.query.filter_by(name=domain_name).first()
                if domain:
                    subscriber.domains.append(domain)
            
            db.session.commit()
        
        # Return success response
        return {
            "message": "Subscriber registered successfully",
            "subscriber": subscriber.to_dict()
        }
    
    except Exception as e:
        logger.error(f"Error in subscribe controller: {str(e)}")
        raise

def unsubscribe_controller(data):
    """
    Controller for unsubscribe requests
    
    Args:
        data: Unsubscribe request data
        
    Returns:
        dict: Unsubscribe response
    """
    try:
        # Extract data
        subscriber_id = data.get("subscriber_id")
        
        # Find subscriber
        subscriber = Subscriber.query.filter_by(subscriber_id=subscriber_id).first()
        
        if not subscriber:
            return {
                "error": {
                    "code": "SUBSCRIBER_NOT_FOUND",
                    "message": f"Subscriber with ID {subscriber_id} not found"
                }
            }
        
        # Update subscriber status
        subscriber.status = "INACTIVE"
        db.session.commit()
        
        # Return success response
        return {
            "message": "Subscriber unsubscribed successfully",
            "subscriber_id": subscriber_id
        }
    
    except Exception as e:
        logger.error(f"Error in unsubscribe controller: {str(e)}")
        raise

def update_controller(data):
    """
    Controller for update requests
    
    Args:
        data: Update request data
        
    Returns:
        dict: Update response
    """
    try:
        # Extract data
        subscriber_id = data.get("subscriber_id")
        
        # Find subscriber
        subscriber = Subscriber.query.filter_by(subscriber_id=subscriber_id).first()
        
        if not subscriber:
            return {
                "error": {
                    "code": "SUBSCRIBER_NOT_FOUND",
                    "message": f"Subscriber with ID {subscriber_id} not found"
                }
            }
        
        # Update fields
        if "subscriber_url" in data:
            subscriber_url = data.get("subscriber_url")
            if not is_valid_url(subscriber_url):
                return {
                    "error": {
                        "code": "INVALID_SUBSCRIBER_URL",
                        "message": "Subscriber URL is not valid"
                    }
                }
            subscriber.subscriber_url = subscriber_url
        
        if "type" in data:
            subscriber.type = data.get("type")
        
        if "domain" in data:
            subscriber.primary_domain = data.get("domain")
        
        if "city" in data:
            subscriber.city = data.get("city")
        
        if "country" in data:
            subscriber.country = data.get("country")
        
        if "signing_public_key" in data:
            subscriber.signing_public_key = data.get("signing_public_key")
        
        if "status" in data:
            subscriber.status = data.get("status")
            
        if "capabilities" in data:
            capabilities = data.get("capabilities")
            subscriber.capabilities = json.dumps(capabilities) if capabilities else None
        
        # Update domains if specified
        if "domains" in data:
            from models import Domain
            
            # Clear existing domains
            subscriber.domains = []
            
            # Add new domains
            domains = data.get("domains", [])
            for domain_name in domains:
                domain = Domain.query.filter_by(name=domain_name).first()
                if domain:
                    subscriber.domains.append(domain)
        
        db.session.commit()
        
        # Return success response
        return {
            "message": "Subscriber updated successfully",
            "subscriber": subscriber.to_dict()
        }
    
    except Exception as e:
        logger.error(f"Error in update controller: {str(e)}")
        raise
