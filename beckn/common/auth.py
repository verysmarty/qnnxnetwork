"""
Authentication and Authorization utilities for Qnnex Platform
"""
import os
import time
import json
import base64
import logging
from typing import Dict, Tuple, Optional
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.serialization import (
    load_pem_private_key,
    load_pem_public_key,
    Encoding,
    PrivateFormat,
    PublicFormat,
    NoEncryption
)

logger = logging.getLogger(__name__)

def generate_key_pair() -> Tuple[str, str]:
    """
    Generate RSA key pair for signing and verification.
    
    Returns:
        Tuple[str, str]: (private_key_pem, public_key_pem)
    """
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    
    private_key_pem = private_key.private_bytes(
        encoding=Encoding.PEM,
        format=PrivateFormat.PKCS8,
        encryption_algorithm=NoEncryption()
    ).decode('utf-8')
    
    public_key = private_key.public_key()
    public_key_pem = public_key.public_bytes(
        encoding=Encoding.PEM,
        format=PublicFormat.SubjectPublicKeyInfo
    ).decode('utf-8')
    
    return private_key_pem, public_key_pem

def load_key_pair(private_key_path: Optional[str] = None, public_key_path: Optional[str] = None) -> Tuple[Optional[str], Optional[str]]:
    """
    Load RSA key pair from files or generate new ones if files don't exist.
    
    Args:
        private_key_path: Path to private key file
        public_key_path: Path to public key file
        
    Returns:
        Tuple[Optional[str], Optional[str]]: (private_key_pem, public_key_pem)
    """
    private_key_pem = None
    public_key_pem = None
    
    if private_key_path and os.path.exists(private_key_path):
        with open(private_key_path, 'r') as f:
            private_key_pem = f.read()
    
    if public_key_path and os.path.exists(public_key_path):
        with open(public_key_path, 'r') as f:
            public_key_pem = f.read()
    
    if not private_key_pem or not public_key_pem:
        logger.warning("Key files not found, generating new key pair")
        private_key_pem, public_key_pem = generate_key_pair()
        
        if private_key_path:
            with open(private_key_path, 'w') as f:
                f.write(private_key_pem)
        
        if public_key_path:
            with open(public_key_path, 'w') as f:
                f.write(public_key_pem)
    
    return private_key_pem, public_key_pem

def create_signing_string(request_body: dict) -> str:
    """
    Create a signing string from request body.
    
    Args:
        request_body: The HTTP request body
        
    Returns:
        str: The signing string
    """
    if not isinstance(request_body, dict):
        raise ValueError("Request body must be a dictionary")
    
    # Extract required fields from context
    context = request_body.get("context", {})
    domain = context.get("domain", "")
    country = context.get("country", "")
    city = context.get("city", "")
    action = context.get("action", "")
    core_version = context.get("core_version", "")
    timestamp = context.get("timestamp", "")
    message_id = context.get("message_id", "")
    transaction_id = context.get("transaction_id", "")
    ttl = context.get("ttl", "")
    qap_id = context.get("qap_id", "")
    qap_uri = context.get("qap_uri", "")
    qpp_id = context.get("qpp_id", "")
    qpp_uri = context.get("qpp_uri", "")
    
    # Create the signing string
    signing_string = f"""(created): {int(time.time())}
(expires): {int(time.time()) + 3600}
digest: BLAKE-512={base64.b64encode(json.dumps(request_body).encode()).decode()}"""
    
    return signing_string

def sign_request(request_body: dict, private_key_pem: str) -> Dict[str, str]:
    """
    Sign a request using the private key.
    
    Args:
        request_body: The HTTP request body
        private_key_pem: The private key in PEM format
        
    Returns:
        Dict[str, str]: Authorization header with signature
    """
    try:
        private_key = load_pem_private_key(
            private_key_pem.encode(),
            password=None,
        )
        
        signing_string = create_signing_string(request_body)
        
        signature = private_key.sign(
            signing_string.encode(),
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        
        encoded_signature = base64.b64encode(signature).decode()
        
        # Create the authorization header
        created = int(time.time())
        expires = created + 3600
        headers = f'(created) (expires) digest'
        
        auth_header = {
            'Authorization': f'Signature keyId="1",algorithm="rsa-sha256",created="{created}",expires="{expires}",headers="{headers}",signature="{encoded_signature}"'
        }
        
        return auth_header
    
    except Exception as e:
        logger.error(f"Error signing request: {str(e)}")
        raise

def verify_signature(request_body: dict, auth_header: str, public_key_pem: str) -> bool:
    """
    Verify the signature of a request.
    
    Args:
        request_body: The HTTP request body
        auth_header: The Authorization header
        public_key_pem: The public key in PEM format
        
    Returns:
        bool: True if the signature is valid
    """
    try:
        # Parse the auth header
        if not auth_header.startswith('Signature '):
            logger.error("Invalid Authorization header format")
            return False
        
        auth_parts = {}
        for part in auth_header[10:].split(','):
            key, value = part.split('=', 1)
            auth_parts[key] = value.strip('"')
        
        # Extract signature
        if 'signature' not in auth_parts:
            logger.error("Signature not found in Authorization header")
            return False
        
        signature = base64.b64decode(auth_parts['signature'])
        
        # Create signing string
        signing_string = create_signing_string(request_body)
        
        # Verify signature
        public_key = load_pem_public_key(public_key_pem.encode())
        
        public_key.verify(
            signature,
            signing_string.encode(),
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        
        return True
    
    except Exception as e:
        logger.error(f"Error verifying signature: {str(e)}")
        return False
