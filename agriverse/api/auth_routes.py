"""
Agriverse Platform - Authentication Routes
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from agriverse.core.auth import register_user, authenticate_user, generate_tokens, get_api_key
from agriverse.models.base import User
from app import db, jwt

# Create blueprint
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Validate required fields
    required_fields = ['username', 'email', 'password']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    # Register user
    user, error = register_user(data)
    
    if error:
        return jsonify(error), 400
    
    # Generate tokens
    tokens = generate_tokens(user.id)
    
    return jsonify({
        'message': 'User registered successfully',
        'user': user.to_dict(),
        **tokens
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    """Log in a user"""
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Validate required fields
    if 'username' not in data and 'email' not in data:
        return jsonify({'error': 'Username or email is required'}), 400
    
    if 'password' not in data:
        return jsonify({'error': 'Password is required'}), 400
    
    # Authenticate user
    username_or_email = data.get('username', data.get('email'))
    password = data.get('password')
    
    user, error = authenticate_user(username_or_email, password)
    
    if error:
        return jsonify(error), 401
    
    # Generate tokens
    tokens = generate_tokens(user.id)
    
    return jsonify({
        'message': 'Login successful',
        'user': user.to_dict(),
        **tokens
    })

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token"""
    user_id = get_jwt_identity()
    access_token = generate_tokens(user_id)['access_token']
    
    return jsonify({
        'access_token': access_token,
        'token_type': 'bearer'
    })

@auth_bp.route('/api-key', methods=['POST'])
@jwt_required()
def create_api_key():
    """Generate a new API key for the user"""
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    
    # Generate new API key
    api_key = get_api_key()
    user.api_key = api_key
    db.session.commit()
    
    return jsonify({
        'message': 'API key generated successfully',
        'api_key': api_key
    })

@auth_bp.route('/api-key', methods=['DELETE'])
@jwt_required()
def revoke_api_key():
    """Revoke the user's API key"""
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    
    user.api_key = None
    db.session.commit()
    
    return jsonify({
        'message': 'API key revoked successfully'
    })

@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change the user's password"""
    from werkzeug.security import generate_password_hash, check_password_hash
    
    user_id = get_jwt_identity()
    user = User.query.get_or_404(user_id)
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Validate required fields
    if 'current_password' not in data:
        return jsonify({'error': 'Current password is required'}), 400
    
    if 'new_password' not in data:
        return jsonify({'error': 'New password is required'}), 400
    
    # Verify current password
    if not check_password_hash(user.password_hash, data['current_password']):
        return jsonify({'error': 'Current password is incorrect'}), 401
    
    # Update password
    user.password_hash = generate_password_hash(data['new_password'])
    db.session.commit()
    
    return jsonify({
        'message': 'Password changed successfully'
    })

# JWT error handlers
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    return jsonify({
        'error': 'Token has expired',
        'code': 'token_expired'
    }), 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    return jsonify({
        'error': 'Invalid token',
        'code': 'invalid_token'
    }), 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    return jsonify({
        'error': 'Authorization required',
        'code': 'authorization_required'
    }), 401