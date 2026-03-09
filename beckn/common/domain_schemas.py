"""
Domain-specific schema definitions for Qnnex Platform
"""
import json

# Retail domain context extensions
RETAIL_DOMAIN_CONTEXT = {
    "type": "object",
    "properties": {
        "product_category": {"type": "string"},  # e.g., electronics, clothing, home
        "brand": {"type": "string"},
        "size": {"type": "string"},
        "color": {"type": "string"},
        "warranty_period": {"type": "string"},  # e.g., "1 year", "2 years"
        "return_window": {"type": "string"},  # e.g., "30 days", "15 days"
        "is_perishable": {"type": "boolean"},
        "storage_conditions": {"type": "string"},
        "expiry_date": {"type": "string", "format": "date"},
        "packaging_type": {"type": "string"},
        "age_restriction": {"type": "integer"},
        "sustainability_score": {"type": "number"},
        "manufacturing_country": {"type": "string"},
        "customs_tariff_code": {"type": "string"},
        "certifications": {
            "type": "array",
            "items": {"type": "string"}
        }
    }
}

# Mobility domain context extensions
MOBILITY_DOMAIN_CONTEXT = {
    "type": "object",
    "properties": {
        "vehicle_type": {"type": "string"},  # e.g., car, bike, scooter
        "seating_capacity": {"type": "integer"},
        "luggage_capacity": {"type": "string"},  # e.g., "2 suitcases"
        "fuel_type": {"type": "string"},  # e.g., petrol, diesel, electric
        "is_air_conditioned": {"type": "boolean"},
        "is_wheelchair_accessible": {"type": "boolean"},
        "driver_speaking_languages": {
            "type": "array",
            "items": {"type": "string"}
        },
        "estimated_travel_time": {"type": "string"},  # e.g., "45 min"
        "estimated_distance": {"type": "string"},  # e.g., "12 km"
        "pickup_location": {
            "type": "object",
            "properties": {
                "lat": {"type": "number"},
                "lon": {"type": "number"},
                "address": {"type": "string"},
                "landmark": {"type": "string"}
            }
        },
        "drop_location": {
            "type": "object",
            "properties": {
                "lat": {"type": "number"},
                "lon": {"type": "number"},
                "address": {"type": "string"},
                "landmark": {"type": "string"}
            }
        }
    }
}

# Food delivery domain context extensions
FOOD_DOMAIN_CONTEXT = {
    "type": "object",
    "properties": {
        "cuisine_type": {"type": "string"},  # e.g., Italian, Indian, Chinese
        "dietary_restrictions": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "vegan", "gluten-free", "halal"
        },
        "preparation_time": {"type": "string"},  # e.g., "20 min"
        "contains_allergens": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "nuts", "eggs", "dairy"
        },
        "spice_level": {"type": "string"},  # e.g., "mild", "medium", "hot"
        "is_ready_to_eat": {"type": "boolean"},
        "serves": {"type": "integer"},  # Number of people the dish serves
        "calories_per_serving": {"type": "integer"},
        "nutritional_info": {
            "type": "object",
            "properties": {
                "protein": {"type": "string"},  # e.g., "12g"
                "fat": {"type": "string"},  # e.g., "5g"
                "carbs": {"type": "string"}  # e.g., "30g"
            }
        },
        "restaurant_rating": {"type": "number"},  # e.g., 4.5
        "is_live_order_tracking": {"type": "boolean"}
    }
}

# Healthcare domain context extensions
HEALTHCARE_DOMAIN_CONTEXT = {
    "type": "object",
    "properties": {
        "service_type": {"type": "string"},  # e.g., consultation, procedure, test
        "specialization": {"type": "string"},  # e.g., cardiology, pediatrics
        "qualification": {"type": "string"},  # e.g., "MD", "MBBS"
        "experience_years": {"type": "integer"},
        "languages_spoken": {
            "type": "array",
            "items": {"type": "string"}
        },
        "consultation_mode": {"type": "string"},  # e.g., in-person, tele-consult
        "consultation_duration": {"type": "string"},  # e.g., "30 min"
        "emergency_service": {"type": "boolean"},
        "insurance_accepted": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "Medicare", "BlueCross"
        },
        "facilities_available": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "X-ray", "MRI", "ICU"
        },
        "prescribes_medication": {"type": "boolean"},
        "home_visit_available": {"type": "boolean"},
        "appointment_booking_window": {"type": "string"}  # e.g., "7 days", "30 days"
    }
}

# Financial services domain context extensions
FINANCIAL_DOMAIN_CONTEXT = {
    "type": "object",
    "properties": {
        "service_type": {"type": "string"},  # e.g., lending, insurance, investment
        "interest_rate": {"type": "string"},  # e.g., "5.25% p.a."
        "loan_tenure": {"type": "string"},  # e.g., "5 years"
        "loan_amount": {
            "type": "object",
            "properties": {
                "min": {"type": "number"},
                "max": {"type": "number"},
                "currency": {"type": "string"}
            }
        },
        "processing_fee": {"type": "string"},  # e.g., "2% of loan amount"
        "foreclosure_charges": {"type": "string"},  # e.g., "3% of outstanding"
        "credit_score_required": {"type": "integer"},  # e.g., 700
        "documentation_required": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "ID proof", "Income proof"
        },
        "disbursement_time": {"type": "string"},  # e.g., "3 working days"
        "collateral_required": {"type": "boolean"},
        "regulatory_approvals": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "SEC", "FINRA"
        },
        "risk_level": {"type": "string"},  # e.g., "low", "medium", "high"
        "insurance_coverage": {"type": "string"},  # e.g., "Up to $1 million"
        "premium_payment_frequency": {"type": "string"}  # e.g., "monthly", "annual"
    }
}

# Supply Chain domain context extensions
SUPPLY_CHAIN_DOMAIN_CONTEXT = {
    "type": "object",
    "properties": {
        "service_type": {"type": "string"},  # e.g., warehousing, logistics, forwarding
        "warehouse_location": {
            "type": "object",
            "properties": {
                "lat": {"type": "number"},
                "lon": {"type": "number"},
                "address": {"type": "string"}
            }
        },
        "storage_capacity": {"type": "string"},  # e.g., "500 sqft", "10000 cubic ft"
        "temperature_controlled": {"type": "boolean"},
        "storage_temperature_range": {
            "type": "object",
            "properties": {
                "min": {"type": "number"},  # in Celsius
                "max": {"type": "number"}   # in Celsius
            }
        },
        "handling_equipment_available": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "forklift", "pallet jack"
        },
        "hazardous_materials_allowed": {"type": "boolean"},
        "security_features": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "CCTV", "24x7 guards"
        },
        "shipment_tracking": {"type": "boolean"},
        "customs_clearance_service": {"type": "boolean"},
        "delivery_time_window": {"type": "string"},  # e.g., "2-3 days"
        "shipment_insurance_available": {"type": "boolean"},
        "packaging_service": {"type": "boolean"},
        "transportation_mode": {"type": "string"}  # e.g., "road", "air", "sea"
    }
}

# Education domain context extensions
EDUCATION_DOMAIN_CONTEXT = {
    "type": "object",
    "properties": {
        "service_type": {"type": "string"},  # e.g., course, workshop, degree
        "subject_area": {"type": "string"},  # e.g., "computer science", "history"
        "level": {"type": "string"},  # e.g., "beginner", "intermediate", "advanced"
        "qualification_offered": {"type": "string"},  # e.g., "certificate", "diploma", "degree"
        "accreditation": {
            "type": "array",
            "items": {"type": "string"}  # e.g., "UGC approved", "AICTE"
        },
        "duration": {"type": "string"},  # e.g., "6 months", "4 years"
        "mode": {"type": "string"},  # e.g., "online", "offline", "hybrid"
        "teaching_language": {
            "type": "array",
            "items": {"type": "string"}
        },
        "faculty_qualifications": {"type": "string"},
        "start_date": {"type": "string", "format": "date"},
        "end_date": {"type": "string", "format": "date"},
        "enrollment_deadline": {"type": "string", "format": "date"},
        "prerequisites": {
            "type": "array",
            "items": {"type": "string"}
        },
        "assessment_method": {"type": "string"},  # e.g., "exam", "project", "continuous"
        "placement_assistance": {"type": "boolean"},
        "scholarship_available": {"type": "boolean"}
    }
}

# Map of domain names to their context schemas
DOMAIN_CONTEXT_MAP = {
    "retail": RETAIL_DOMAIN_CONTEXT,
    "mobility": MOBILITY_DOMAIN_CONTEXT,
    "food": FOOD_DOMAIN_CONTEXT,
    "healthcare": HEALTHCARE_DOMAIN_CONTEXT,
    "finance": FINANCIAL_DOMAIN_CONTEXT,
    "supply_chain": SUPPLY_CHAIN_DOMAIN_CONTEXT,
    "education": EDUCATION_DOMAIN_CONTEXT
}

def get_domain_schema(domain):
    """
    Get schema for a specific domain
    
    Args:
        domain: Domain name
        
    Returns:
        dict: Domain-specific schema or None if domain not found
    """
    # First try to get domain schema from database
    from models import Domain
    
    # Try database first
    domain_obj = Domain.query.filter_by(name=domain.lower()).first()
    if domain_obj:
        # Get the full schema (including inherited schemas)
        if domain_obj.parent_domain_id:
            return domain_obj.get_full_schema()
        # No parent, just use the domain's own schema  
        elif domain_obj.schema:
            try:
                return json.loads(domain_obj.schema)
            except (json.JSONDecodeError, TypeError):
                # If DB schema is invalid, fall back to predefined map
                pass
    
    # Fallback to static map
    return DOMAIN_CONTEXT_MAP.get(domain.lower())

def validate_domain_context(domain, context_data):
    """
    Validate domain-specific context data against its schema
    
    Args:
        domain: Domain name
        context_data: Domain-specific context data to validate
        
    Returns:
        tuple: (valid, error_message)
    """
    import jsonschema
    from models import Domain
    
    # Get domain object to check validation level
    domain_obj = Domain.query.filter_by(name=domain.lower()).first()
    
    # Get schema
    schema = get_domain_schema(domain)
    if not schema:
        return False, f"Unknown domain: {domain}"
    
    # If domain exists and validation level is NONE, skip validation
    if domain_obj and domain_obj.validation_level == "NONE":
        return True, None
        
    # For LENIENT validation, only validate if the instance is an object
    if domain_obj and domain_obj.validation_level == "LENIENT":
        if not isinstance(context_data, dict):
            return False, "Domain context must be an object"
        
        # In LENIENT mode, we only validate properties that are in both the schema and the data
        # First, extract schema properties
        schema_props = schema.get("properties", {})
        
        # Create a subset schema with only the properties present in the data
        subset_schema = {
            "type": "object",
            "properties": {}
        }
        
        # For each property in the data, if it's in the schema, add it to the subset
        for prop in context_data:
            if prop in schema_props:
                subset_schema["properties"][prop] = schema_props[prop]
                
        # Required properties are only those that are in both required list and data
        if "required" in schema:
            required_props = [p for p in schema["required"] if p in context_data]
            if required_props:
                subset_schema["required"] = required_props
                
        # Validate with the subset schema
        try:
            jsonschema.validate(instance=context_data, schema=subset_schema)
            return True, None
        except jsonschema.exceptions.ValidationError as e:
            # In LENIENT mode, we report the error but don't consider it a validation failure
            return True, f"Warning: {str(e)}"
    
    # STRICT validation or fallback if domain not in DB
    try:
        jsonschema.validate(instance=context_data, schema=schema)
        return True, None
    except jsonschema.exceptions.ValidationError as e:
        return False, str(e)