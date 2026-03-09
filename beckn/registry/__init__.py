"""
Registry implementation for the Qnnex Network
This module implements the registry functionality for network participants
"""

from flask import Blueprint

registry_bp = Blueprint('registry', __name__)

from beckn.registry import routes
