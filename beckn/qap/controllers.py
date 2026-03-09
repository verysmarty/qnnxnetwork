"""
Controller functions for the Qnnex Application Platform (QAP)
"""
import json
import logging
from flask import current_app
from app import db
from models import Transaction, TransactionResponse
from beckn.common.utils import (
    create_ack_response, create_error, send_http_request, log_request_response
)
from beckn.common.auth import sign_request, load_key_pair
from config import AUTH_PRIVATE_KEY_PATH, AUTH_PUBLIC_KEY_PATH

logger = logging.getLogger(__name__)

# Load key pair for authentication
private_key_pem, public_key_pem = load_key_pair(AUTH_PRIVATE_KEY_PATH, AUTH_PUBLIC_KEY_PATH)

def search_controller(data):
    """
    Controller for search requests
    
    Args:
        data: Search request data
        
    Returns:
        dict: Acknowledgement response
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        
        # Create transaction record
        transaction = Transaction(
            transaction_id=context.get("transaction_id"),
            message_id=context.get("message_id"),
            action="search",
            status="INITIATED",
            bap_id=context.get("bap_id"),
            bpp_id=context.get("bpp_id"),
            context=json.dumps(context),
            message=json.dumps(message)
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Return acknowledgement
        return create_ack_response(context)
    
    except Exception as e:
        logger.error(f"Error in search controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("QAP_SEARCH_ERROR", str(e)))

def on_search_controller(data):
    """
    Controller for on_search responses
    
    Args:
        data: on_search response data
        
    Returns:
        dict: Acknowledgement response
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        
        # Find transaction
        transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="search"
        ).first()
        
        if not transaction:
            logger.warning(f"Transaction not found for on_search: {context.get('transaction_id')}")
            # Still acknowledge the response
            return create_ack_response(context)
        
        # Update transaction status
        transaction.status = "RESPONDED"
        
        # Create transaction response record
        transaction_response = TransactionResponse(
            transaction_id=context.get("transaction_id"),
            responder_id=context.get("bpp_id"),
            action="on_search",
            message=json.dumps(message)
        )
        db.session.add(transaction_response)
        db.session.commit()
        
        # Return acknowledgement
        return create_ack_response(context)
    
    except Exception as e:
        logger.error(f"Error in on_search controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BAP_ON_SEARCH_ERROR", str(e)))

def select_controller(data):
    """
    Controller for select requests
    
    Args:
        data: Select request data
        
    Returns:
        dict: Acknowledgement response
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        
        # Create transaction record
        transaction = Transaction(
            transaction_id=context.get("transaction_id"),
            message_id=context.get("message_id"),
            action="select",
            status="INITIATED",
            bap_id=context.get("bap_id"),
            bpp_id=context.get("bpp_id"),
            context=json.dumps(context),
            message=json.dumps(message)
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Return acknowledgement
        return create_ack_response(context)
    
    except Exception as e:
        logger.error(f"Error in select controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BAP_SELECT_ERROR", str(e)))

def on_select_controller(data):
    """
    Controller for on_select responses
    
    Args:
        data: on_select response data
        
    Returns:
        dict: Acknowledgement response
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        
        # Find transaction
        transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="select"
        ).first()
        
        if not transaction:
            logger.warning(f"Transaction not found for on_select: {context.get('transaction_id')}")
            # Still acknowledge the response
            return create_ack_response(context)
        
        # Update transaction status
        transaction.status = "RESPONDED"
        
        # Create transaction response record
        transaction_response = TransactionResponse(
            transaction_id=context.get("transaction_id"),
            responder_id=context.get("bpp_id"),
            action="on_select",
            message=json.dumps(message)
        )
        db.session.add(transaction_response)
        db.session.commit()
        
        # Return acknowledgement
        return create_ack_response(context)
    
    except Exception as e:
        logger.error(f"Error in on_select controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BAP_ON_SELECT_ERROR", str(e)))

def init_controller(data):
    """
    Controller for init requests
    
    Args:
        data: Init request data
        
    Returns:
        dict: Acknowledgement response
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        
        # Create transaction record
        transaction = Transaction(
            transaction_id=context.get("transaction_id"),
            message_id=context.get("message_id"),
            action="init",
            status="INITIATED",
            bap_id=context.get("bap_id"),
            bpp_id=context.get("bpp_id"),
            context=json.dumps(context),
            message=json.dumps(message)
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Return acknowledgement
        return create_ack_response(context)
    
    except Exception as e:
        logger.error(f"Error in init controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BAP_INIT_ERROR", str(e)))

def on_init_controller(data):
    """
    Controller for on_init responses
    
    Args:
        data: on_init response data
        
    Returns:
        dict: Acknowledgement response
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        
        # Find transaction
        transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="init"
        ).first()
        
        if not transaction:
            logger.warning(f"Transaction not found for on_init: {context.get('transaction_id')}")
            # Still acknowledge the response
            return create_ack_response(context)
        
        # Update transaction status
        transaction.status = "RESPONDED"
        
        # Create transaction response record
        transaction_response = TransactionResponse(
            transaction_id=context.get("transaction_id"),
            responder_id=context.get("bpp_id"),
            action="on_init",
            message=json.dumps(message)
        )
        db.session.add(transaction_response)
        db.session.commit()
        
        # Return acknowledgement
        return create_ack_response(context)
    
    except Exception as e:
        logger.error(f"Error in on_init controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BAP_ON_INIT_ERROR", str(e)))

def confirm_controller(data):
    """
    Controller for confirm requests
    
    Args:
        data: Confirm request data
        
    Returns:
        dict: Acknowledgement response
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        
        # Create transaction record
        transaction = Transaction(
            transaction_id=context.get("transaction_id"),
            message_id=context.get("message_id"),
            action="confirm",
            status="INITIATED",
            bap_id=context.get("bap_id"),
            bpp_id=context.get("bpp_id"),
            context=json.dumps(context),
            message=json.dumps(message)
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Return acknowledgement
        return create_ack_response(context)
    
    except Exception as e:
        logger.error(f"Error in confirm controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BAP_CONFIRM_ERROR", str(e)))

def on_confirm_controller(data):
    """
    Controller for on_confirm responses
    
    Args:
        data: on_confirm response data
        
    Returns:
        dict: Acknowledgement response
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        
        # Find transaction
        transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="confirm"
        ).first()
        
        if not transaction:
            logger.warning(f"Transaction not found for on_confirm: {context.get('transaction_id')}")
            # Still acknowledge the response
            return create_ack_response(context)
        
        # Update transaction status
        transaction.status = "RESPONDED"
        
        # Create transaction response record
        transaction_response = TransactionResponse(
            transaction_id=context.get("transaction_id"),
            responder_id=context.get("bpp_id"),
            action="on_confirm",
            message=json.dumps(message)
        )
        db.session.add(transaction_response)
        
        # Create order record if it contains an order
        order_data = message.get("order", {})
        if order_data and "id" in order_data:
            from models import Order
            
            # Extract order data
            order = Order(
                order_id=order_data.get("id"),
                transaction_id=context.get("transaction_id"),
                bap_id=context.get("bap_id"),
                bpp_id=context.get("bpp_id"),
                provider_id=order_data.get("provider", {}).get("id", ""),
                items=json.dumps(order_data.get("items", [])),
                billing=json.dumps(order_data.get("billing", {})),
                fulfillment=json.dumps(order_data.get("fulfillment", {})),
                quote=json.dumps(order_data.get("quote", {})),
                payment=json.dumps(order_data.get("payment", {})),
                status=order_data.get("status", "CREATED")
            )
            db.session.add(order)
        
        db.session.commit()
        
        # Return acknowledgement
        return create_ack_response(context)
    
    except Exception as e:
        logger.error(f"Error in on_confirm controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BAP_ON_CONFIRM_ERROR", str(e)))
