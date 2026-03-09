"""
Agriverse Platform - Error handling
"""
from flask import jsonify

class ApiError(Exception):
    """Base API error class"""
    status_code = 500
    default_message = 'An internal server error occurred'
    
    def __init__(self, message=None, status_code=None, payload=None):
        super().__init__(message or self.default_message)
        self.message = message or self.default_message
        if status_code is not None:
            self.status_code = status_code
        self.payload = payload
        
    def to_dict(self):
        """Convert error to dictionary"""
        error_dict = dict(self.payload or {})
        error_dict['error'] = self.message
        return error_dict
    
    def to_response(self):
        """Convert error to Flask response"""
        return jsonify(self.to_dict()), self.status_code


class BadRequestError(ApiError):
    """400 Bad Request error"""
    status_code = 400
    default_message = 'Invalid request'


class UnauthorizedError(ApiError):
    """401 Unauthorized error"""
    status_code = 401
    default_message = 'Authentication required'


class ForbiddenError(ApiError):
    """403 Forbidden error"""
    status_code = 403
    default_message = 'Access denied'


class NotFoundError(ApiError):
    """404 Not Found error"""
    status_code = 404
    default_message = 'Resource not found'


class ConflictError(ApiError):
    """409 Conflict error"""
    status_code = 409
    default_message = 'Resource conflict'


class ValidationError(BadRequestError):
    """Validation error"""
    default_message = 'Validation error'
    
    def __init__(self, message=None, errors=None, status_code=None, payload=None):
        super().__init__(message, status_code, payload)
        self.errors = errors or {}
        
    def to_dict(self):
        """Convert error to dictionary"""
        error_dict = super().to_dict()
        error_dict['validation_errors'] = self.errors
        return error_dict