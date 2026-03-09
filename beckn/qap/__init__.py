"""
Qnnex Application Platform (QAP) implementation
This module implements the QAP side of the Qnnex Platform
"""

from flask import Blueprint

bap_bp = Blueprint('qap', __name__)

from beckn.qap import routes
