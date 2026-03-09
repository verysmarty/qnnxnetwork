"""
JSON Schema definitions for Qnnex Platform
"""
import json
import jsonschema
from jsonschema import validate

# Base context schema
CONTEXT_SCHEMA = {
    "type": "object",
    "required": [
        "domain",
        "action",
        "core_version",
        "message_id",
        "timestamp"
    ],
    "properties": {
        "domain": {"type": "string"},
        "country": {"type": "string"},
        "city": {"type": "string"},
        "action": {"type": "string"},
        "core_version": {"type": "string"},
        "qap_id": {"type": "string"},
        "qap_uri": {"type": "string"},
        "qpp_id": {"type": "string"},
        "qpp_uri": {"type": "string"},
        "transaction_id": {"type": "string"},
        "message_id": {"type": "string"},
        "timestamp": {"type": "string", "format": "date-time"},
        "ttl": {"type": "string"},
        "domain_context": {"type": "object"}  # Will hold domain-specific context extensions
    }
}

# Search schema
SEARCH_SCHEMA = {
    "type": "object",
    "required": ["context", "message"],
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "object"
                }
            }
        }
    }
}

# On Search schema
ON_SEARCH_SCHEMA = {
    "type": "object",
    "required": ["context", "message"],
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "catalog": {
                    "type": "object",
                    "properties": {
                        "qpp/providers": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "string"},
                                    "descriptor": {"type": "object"},
                                    "items": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "id": {"type": "string"},
                                                "descriptor": {"type": "object"},
                                                "price": {"type": "object"},
                                                "category_id": {"type": "string"}
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

# Select schema
SELECT_SCHEMA = {
    "type": "object",
    "required": ["context", "message"],
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "order": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "string"},
                                    "quantity": {
                                        "type": "object",
                                        "properties": {
                                            "count": {"type": "integer"}
                                        }
                                    }
                                }
                            }
                        },
                        "provider": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"}
                            }
                        }
                    }
                }
            }
        }
    }
}

# On Select schema
ON_SELECT_SCHEMA = {
    "type": "object",
    "required": ["context", "message"],
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "order": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object"
                            }
                        },
                        "quote": {
                            "type": "object",
                            "properties": {
                                "price": {"type": "object"},
                                "breakup": {
                                    "type": "array",
                                    "items": {"type": "object"}
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

# Init schema
INIT_SCHEMA = {
    "type": "object",
    "required": ["context", "message"],
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "order": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object"
                            }
                        },
                        "billing": {"type": "object"},
                        "fulfillment": {"type": "object"}
                    }
                }
            }
        }
    }
}

# On Init schema
ON_INIT_SCHEMA = {
    "type": "object",
    "required": ["context", "message"],
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "order": {
                    "type": "object",
                    "properties": {
                        "provider": {"type": "object"},
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object"
                            }
                        },
                        "billing": {"type": "object"},
                        "fulfillment": {"type": "object"},
                        "quote": {"type": "object"},
                        "payment": {"type": "object"}
                    }
                }
            }
        }
    }
}

# Confirm schema
CONFIRM_SCHEMA = {
    "type": "object",
    "required": ["context", "message"],
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "order": {
                    "type": "object",
                    "properties": {
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object"
                            }
                        },
                        "billing": {"type": "object"},
                        "fulfillment": {"type": "object"},
                        "payment": {"type": "object"}
                    }
                }
            }
        }
    }
}

# On Confirm schema
ON_CONFIRM_SCHEMA = {
    "type": "object",
    "required": ["context", "message"],
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "order": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "provider": {"type": "object"},
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object"
                            }
                        },
                        "billing": {"type": "object"},
                        "fulfillment": {"type": "object"},
                        "quote": {"type": "object"},
                        "payment": {"type": "object"},
                        "status": {"type": "string"}
                    }
                }
            }
        }
    }
}

# Registry lookup schema
REGISTRY_LOOKUP_SCHEMA = {
    "type": "object",
    "required": ["subscriber_id", "type", "domain"],
    "properties": {
        "subscriber_id": {"type": "string"},
        "type": {"type": "string", "enum": ["QAP", "QPP"]},
        "domain": {"type": "string"},
        "country": {"type": "string"},
        "city": {"type": "string"}
    }
}

# Registry lookup response schema
REGISTRY_LOOKUP_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "subscribers": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "subscriber_id": {"type": "string"},
                    "subscriber_url": {"type": "string"},
                    "type": {"type": "string"},
                    "domain": {"type": "string"},
                    "city": {"type": "string"},
                    "country": {"type": "string"},
                    "signing_public_key": {"type": "string"},
                    "status": {"type": "string"}
                }
            }
        }
    }
}

# Error schema
ERROR_SCHEMA = {
    "type": "object",
    "properties": {
        "type": {"type": "string"},
        "code": {"type": "string"},
        "path": {"type": "string"},
        "message": {"type": "string"}
    }
}

# Acknowledgement schema
ACK_SCHEMA = {
    "type": "object",
    "properties": {
        "context": CONTEXT_SCHEMA,
        "message": {
            "type": "object",
            "properties": {
                "ack": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string"}
                    }
                }
            }
        },
        "error": ERROR_SCHEMA
    }
}

def validate_schema(data, schema_type):
    """
    Validate data against a schema
    
    Args:
        data: Data to validate
        schema_type: Type of schema to validate against
        
    Returns:
        tuple: (valid, error_message)
    """
    # Import the domain-specific validation
    from .domain_schemas import validate_domain_context, get_domain_schema
    
    schemas = {
        "search": SEARCH_SCHEMA,
        "on_search": ON_SEARCH_SCHEMA,
        "select": SELECT_SCHEMA,
        "on_select": ON_SELECT_SCHEMA,
        "init": INIT_SCHEMA,
        "on_init": ON_INIT_SCHEMA,
        "confirm": CONFIRM_SCHEMA,
        "on_confirm": ON_CONFIRM_SCHEMA,
        "registry_lookup": REGISTRY_LOOKUP_SCHEMA,
        "registry_lookup_response": REGISTRY_LOOKUP_RESPONSE_SCHEMA,
        "ack": ACK_SCHEMA,
    }
    
    if schema_type not in schemas:
        return False, f"Unknown schema type: {schema_type}"
    
    try:
        # First validate against the core schema
        validate(instance=data, schema=schemas[schema_type])
        
        # If there's domain-specific context, validate that too
        if "context" in data and "domain" in data["context"] and "domain_context" in data["context"]:
            domain = data["context"]["domain"]
            domain_context = data["context"]["domain_context"]
            
            # Validate domain-specific context against its schema
            domain_valid, domain_error = validate_domain_context(domain, domain_context)
            if not domain_valid:
                return False, f"Domain context validation failed: {domain_error}"
        
        return True, None
    except jsonschema.exceptions.ValidationError as e:
        return False, str(e)
