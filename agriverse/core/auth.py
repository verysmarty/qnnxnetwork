"""
Agriverse Platform - Authentication utilities
"""
import os
from datetime import datetime, timedelta
from flask import current_app, jsonify, request
from flask_jwt_extended import create_access_token, create_refresh_token
from werkzeug.security import generate_password_hash, check_password_hash
from agriverse.models.base import User
from app import db

def register_user(data):
    """Register a new user"""
    # Check if user already exists
    username = data.get('username')
    email = data.get('email')
    
    if User.query.filter_by(username=username).first():
        return None, {'error': 'Username already exists'}
    
    if User.query.filter_by(email=email).first():
        return None, {'error': 'Email already exists'}
    
    # Create new user
    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(data.get('password')),
        full_name=data.get('full_name'),
        organization=data.get('organization'),
        role=data.get('role', 'user')
    )
    
    db.session.add(user)
    db.session.commit()
    
    return user, None

def authenticate_user(username_or_email, password):
    """Authenticate a user"""
    # Find user by username or email
    user = User.query.filter_by(username=username_or_email).first()
    
    if not user:
        user = User.query.filter_by(email=username_or_email).first()
    
    if not user:
        return None, {'error': 'User not found'}
    
    # Check password
    if not check_password_hash(user.password_hash, password):
        return None, {'error': 'Invalid password'}
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    return user, None

def generate_tokens(user_id):
    """Generate access and refresh tokens"""
    access_token = create_access_token(identity=user_id)
    refresh_token = create_refresh_token(identity=user_id)
    
    return {
        'access_token': access_token,
        'refresh_token': refresh_token,
        'token_type': 'bearer'
    }

def get_api_key():
    """Generate a new API key"""
    import secrets
    return secrets.token_urlsafe(32)