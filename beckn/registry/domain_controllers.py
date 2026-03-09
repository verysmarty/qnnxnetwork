"""
Domain management controllers for the Qnnex Registry
"""
import json
import logging
from app import db
from models import Domain, DomainAttribute, Subscriber
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_

logger = logging.getLogger(__name__)

def get_domains_controller():
    """
    Get all domains from the registry
    
    Returns:
        dict: List of domains
    """
    try:
        domains = Domain.query.filter_by(status="ACTIVE").all()
        domain_list = [domain.to_dict() for domain in domains]
        
        return {"domains": domain_list}
    except Exception as e:
        logger.error(f"Error in get_domains_controller: {str(e)}")
        return {"error": {"code": "DOMAIN_ERROR", "message": str(e)}}
    
def get_domain_controller(domain_name):
    """
    Get details of a specific domain
    
    Args:
        domain_name: Name of the domain to retrieve
        
    Returns:
        dict: Domain details or error
    """
    try:
        domain = Domain.query.filter_by(name=domain_name).first()
        
        if not domain:
            return {"error": {"code": "DOMAIN_NOT_FOUND", "message": f"Domain '{domain_name}' not found"}}
        
        domain_dict = domain.to_dict()
        
        # Get domain attributes
        attributes = DomainAttribute.query.filter_by(domain_id=domain.id).all()
        domain_dict["attributes"] = [attr.to_dict() for attr in attributes]
        
        # Get domain subscribers
        subscribers = domain.subscribers
        domain_dict["subscribers"] = [sub.subscriber_id for sub in subscribers]
        
        return domain_dict
    except Exception as e:
        logger.error(f"Error in get_domain_controller: {str(e)}")
        return {"error": {"code": "DOMAIN_ERROR", "message": str(e)}}

def create_domain_controller(data):
    """
    Create a new domain in the registry
    
    Args:
        data: Domain data
        
    Returns:
        dict: Created domain or error
    """
    try:
        # Check if domain already exists
        domain_name = data.get("name")
        existing_domain = Domain.query.filter_by(name=domain_name).first()
        
        if existing_domain:
            return {"error": {"code": "DOMAIN_ALREADY_EXISTS", "message": f"Domain '{domain_name}' already exists"}}
        
        # Handle parent domain if specified
        parent_domain_id = None
        if data.get("parent_domain"):
            parent_domain = Domain.query.filter_by(name=data.get("parent_domain")).first()
            if parent_domain:
                parent_domain_id = parent_domain.id
            else:
                return {"error": {"code": "PARENT_DOMAIN_NOT_FOUND", "message": f"Parent domain '{data.get('parent_domain')}' not found"}}
        
        # Create new domain
        new_domain = Domain(
            name=domain_name,
            display_name=data.get("display_name"),
            description=data.get("description"),
            version=data.get("version"),
            schema=json.dumps(data.get("schema")),
            parent_domain_id=parent_domain_id,
            is_abstract=data.get("is_abstract", False),
            priority=data.get("priority", 0),
            validation_level=data.get("validation_level", "STRICT"),
            status=data.get("status", "ACTIVE"),
            domain_metadata=json.dumps(data.get("metadata", {}))
        )
        
        db.session.add(new_domain)
        db.session.commit()
        
        # Create domain attributes if provided
        create_nested_attributes(new_domain.id, data.get("attributes", []), None)
            
        return {"domain": new_domain.to_dict(include_full_schema=True), "message": "Domain created successfully"}
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error in create_domain_controller: {str(e)}")
        return {"error": {"code": "DATABASE_ERROR", "message": str(e)}}
    except Exception as e:
        logger.error(f"Error in create_domain_controller: {str(e)}")
        return {"error": {"code": "DOMAIN_ERROR", "message": str(e)}}
        
def create_nested_attributes(domain_id, attributes, parent_attribute_id=None):
    """
    Recursively create domain attributes with nested children
    
    Args:
        domain_id: ID of the domain
        attributes: List of attribute data
        parent_attribute_id: ID of the parent attribute (None for top-level)
    """
    for attr_data in attributes:
        new_attr = DomainAttribute(
            domain_id=domain_id,
            parent_attribute_id=parent_attribute_id,
            name=attr_data.get("name"),
            display_name=attr_data.get("display_name"),
            description=attr_data.get("description"),
            attribute_type=attr_data.get("attribute_type"),
            required=attr_data.get("required", False),
            default_value=attr_data.get("default_value"),
            validation_rules=json.dumps(attr_data.get("validation_rules", {})),
            example_value=attr_data.get("example_value"),
            sensitivity_level=attr_data.get("sensitivity_level", "NORMAL")
        )
        db.session.add(new_attr)
        db.session.flush()  # Get the ID without committing the transaction
        
        # Recursively create child attributes if any
        child_attributes = attr_data.get("child_attributes", [])
        if child_attributes and new_attr.id:
            create_nested_attributes(domain_id, child_attributes, new_attr.id)
            
    db.session.commit()

def update_domain_controller(domain_name, data):
    """
    Update an existing domain in the registry
    
    Args:
        domain_name: Name of the domain to update
        data: Updated domain data
        
    Returns:
        dict: Updated domain or error
    """
    try:
        # Get the domain to update
        domain = Domain.query.filter_by(name=domain_name).first()
        
        if not domain:
            return {"error": {"code": "DOMAIN_NOT_FOUND", "message": f"Domain '{domain_name}' not found"}}
        
        # Handle parent domain change if specified
        if "parent_domain" in data:
            if data["parent_domain"]:
                parent_domain = Domain.query.filter_by(name=data["parent_domain"]).first()
                if parent_domain:
                    domain.parent_domain_id = parent_domain.id
                else:
                    return {"error": {"code": "PARENT_DOMAIN_NOT_FOUND", "message": f"Parent domain '{data['parent_domain']}' not found"}}
            else:
                domain.parent_domain_id = None
        
        # Update fields if provided
        if "display_name" in data:
            domain.display_name = data["display_name"]
        if "description" in data:
            domain.description = data["description"]
        if "version" in data:
            domain.version = data["version"]
        if "schema" in data:
            domain.schema = json.dumps(data["schema"])
        if "is_abstract" in data:
            domain.is_abstract = data["is_abstract"]
        if "priority" in data:
            domain.priority = data["priority"]
        if "validation_level" in data:
            domain.validation_level = data["validation_level"]
        if "status" in data:
            domain.status = data["status"]
        if "metadata" in data:
            domain.domain_metadata = json.dumps(data["metadata"])
            
        db.session.commit()
        
        # Update domain attributes if provided
        if "attributes" in data:
            # Delete existing attributes
            DomainAttribute.query.filter_by(domain_id=domain.id, parent_attribute_id=None).delete()
            
            # Create new attributes
            create_nested_attributes(domain.id, data["attributes"])
        
        return {"domain": domain.to_dict(include_full_schema=True), "message": "Domain updated successfully"}
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error in update_domain_controller: {str(e)}")
        return {"error": {"code": "DATABASE_ERROR", "message": str(e)}}
    except Exception as e:
        logger.error(f"Error in update_domain_controller: {str(e)}")
        return {"error": {"code": "DOMAIN_ERROR", "message": str(e)}}

def delete_domain_controller(domain_name):
    """
    Delete a domain from the registry
    
    Args:
        domain_name: Name of the domain to delete
        
    Returns:
        dict: Success message or error
    """
    try:
        # Get the domain to delete
        domain = Domain.query.filter_by(name=domain_name).first()
        
        if not domain:
            return {"error": {"code": "DOMAIN_NOT_FOUND", "message": f"Domain '{domain_name}' not found"}}
        
        # Check if there are any subscribers using this domain
        if domain.subscribers:
            return {
                "error": {
                    "code": "DOMAIN_IN_USE", 
                    "message": f"Domain '{domain_name}' is being used by subscribers and cannot be deleted"
                }
            }
            
        # Check if there are any child domains using this as a parent
        if domain.child_domains:
            child_domains = [child.name for child in domain.child_domains]
            return {
                "error": {
                    "code": "DOMAIN_HAS_CHILDREN", 
                    "message": f"Domain '{domain_name}' is a parent of other domains ({', '.join(child_domains)}) and cannot be deleted"
                }
            }
        
        # Delete all attributes (including nested ones)
        DomainAttribute.query.filter_by(domain_id=domain.id).delete()
        
        # Delete the domain
        db.session.delete(domain)
        db.session.commit()
        
        return {"message": f"Domain '{domain_name}' deleted successfully"}
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error in delete_domain_controller: {str(e)}")
        return {"error": {"code": "DATABASE_ERROR", "message": str(e)}}
    except Exception as e:
        logger.error(f"Error in delete_domain_controller: {str(e)}")
        return {"error": {"code": "DOMAIN_ERROR", "message": str(e)}}
        
def search_domains_controller(query_params):
    """
    Search for domains based on various criteria
    
    Args:
        query_params: Dictionary containing search parameters
        
    Returns:
        dict: List of matching domains or error
    """
    try:
        # Start with a base query
        query = Domain.query
        
        # Filter by keywords in name, display_name or description
        if "keywords" in query_params and query_params["keywords"]:
            keywords = query_params["keywords"]
            query = query.filter(
                or_(
                    Domain.name.ilike(f"%{keywords}%"),
                    Domain.display_name.ilike(f"%{keywords}%"),
                    Domain.description.ilike(f"%{keywords}%")
                )
            )
            
        # Filter by parent domain
        if "parent_domain" in query_params and query_params["parent_domain"]:
            parent_domain = Domain.query.filter_by(name=query_params["parent_domain"]).first()
            if parent_domain:
                query = query.filter(Domain.parent_domain_id == parent_domain.id)
            else:
                return {"error": {"code": "PARENT_DOMAIN_NOT_FOUND", "message": f"Parent domain '{query_params['parent_domain']}' not found"}}
                
        # Filter by abstract status
        if "is_abstract" in query_params:
            query = query.filter(Domain.is_abstract == query_params["is_abstract"])
            
        # Filter by status
        if "status" in query_params and query_params["status"]:
            query = query.filter(Domain.status == query_params["status"])
        else:
            # Default to active domains only
            query = query.filter(Domain.status == "ACTIVE")
            
        # Order by priority and name
        query = query.order_by(Domain.priority.desc(), Domain.name)
        
        # Execute query
        domains = query.all()
        domain_list = [domain.to_dict() for domain in domains]
        
        return {"domains": domain_list, "count": len(domain_list)}
    except SQLAlchemyError as e:
        logger.error(f"Database error in search_domains_controller: {str(e)}")
        return {"error": {"code": "DATABASE_ERROR", "message": str(e)}}
    except Exception as e:
        logger.error(f"Error in search_domains_controller: {str(e)}")
        return {"error": {"code": "DOMAIN_ERROR", "message": str(e)}}

def get_domain_inheritance_tree_controller(domain_name):
    """
    Get the inheritance tree for a domain
    
    Args:
        domain_name: Name of the domain to get inheritance tree for
        
    Returns:
        dict: Domain inheritance tree or error
    """
    try:
        domain = Domain.query.filter_by(name=domain_name).first()
        
        if not domain:
            return {"error": {"code": "DOMAIN_NOT_FOUND", "message": f"Domain '{domain_name}' not found"}}
            
        # Build inheritance tree
        inheritance_tree = build_domain_tree(domain)
        
        return {"inheritance_tree": inheritance_tree}
    except Exception as e:
        logger.error(f"Error in get_domain_inheritance_tree_controller: {str(e)}")
        return {"error": {"code": "DOMAIN_ERROR", "message": str(e)}}
        
def build_domain_tree(domain):
    """
    Build a tree representation of a domain and its children
    
    Args:
        domain: Domain object
        
    Returns:
        dict: Tree representation of domain
    """
    tree = {
        "name": domain.name,
        "display_name": domain.display_name,
        "id": domain.id,
        "is_abstract": domain.is_abstract,
        "version": domain.version,
        "validation_level": domain.validation_level,
        "status": domain.status,
        "priority": domain.priority,
        "created_at": domain.created_at.isoformat() if domain.created_at else None,
        "updated_at": domain.updated_at.isoformat() if domain.updated_at else None,
        "attributes_count": len(domain.attributes) if hasattr(domain, 'attributes') else 0,
        "children": []
    }
    
    # Add child domains
    for child in domain.child_domains:
        tree["children"].append(build_domain_tree(child))
        
    return tree