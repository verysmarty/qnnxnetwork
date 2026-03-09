"""
Qnnex Provider Platform (QPP) implementation
This module implements the QPP side of the Qnnex Platform
"""

from flask import Blueprint

bpp_bp = Blueprint('qpp', __name__)

from beckn.qpp import routes
