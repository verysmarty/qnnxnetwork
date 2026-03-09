"""
Controller functions for the Qnnex Provider Platform (QPP)
"""
import json
import logging
import time
from flask import current_app
from app import db
from models import Catalog, Transaction
from beckn.common.utils import (
    create_context, create_ack_response, create_error,
    send_http_request, log_request_response, generate_message_id
)
from beckn.common.auth import sign_request, load_key_pair
from config import (
    BPP_ID, BPP_URI, BPP_COUNTRY, BPP_CITY,
    AUTH_PRIVATE_KEY_PATH, AUTH_PUBLIC_KEY_PATH
)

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
        intent = message.get("intent", {})
        
        # Store transaction
        transaction = Transaction(
            transaction_id=context.get("transaction_id"),
            message_id=context.get("message_id"),
            action="search",
            status="PROCESSING",
            bap_id=context.get("bap_id"),
            bpp_id=BPP_ID,
            context=json.dumps(context),
            message=json.dumps(message)
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Create acknowledgement
        ack = create_ack_response(context)
        
        # Send the on_search response asynchronously
        # In a production system, you would use a task queue like Celery
        # For simplicity, we'll do it in a new thread
        import threading
        threading.Thread(target=send_on_search_response, args=(data,)).start()
        
        return ack
    
    except Exception as e:
        logger.error(f"Error in search controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("QPP_SEARCH_ERROR", str(e)))

def send_on_search_response(data):
    """
    Send on_search response to QAP
    
    Args:
        data: Search request data
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        intent = message.get("intent", {})
        
        # Wait a moment to simulate processing
        time.sleep(1)
        
        # Get items from catalog
        catalog_items = Catalog.query.filter_by(available=True).all()
        
        # Create on_search context
        on_search_context = create_context(
            domain=context.get("domain"),
            action="on_search",
            bap_id=context.get("bap_id"),
            bap_uri=context.get("bap_uri"),
            bpp_id=BPP_ID,
            bpp_uri=BPP_URI,
            transaction_id=context.get("transaction_id"),
            message_id=generate_message_id(),
            country=BPP_COUNTRY,
            city=BPP_CITY
        )
        
        # Build provider catalog
        # Group items by provider
        providers = {}
        for item in catalog_items:
            if item.provider_id not in providers:
                providers[item.provider_id] = {
                    "id": item.provider_id,
                    "descriptor": {
                        "name": f"Provider {item.provider_id}"
                    },
                    "items": []
                }
            
            # Add item to provider
            providers[item.provider_id]["items"].append({
                "id": item.item_id,
                "descriptor": {
                    "name": item.name,
                    "long_desc": item.description
                },
                "price": {
                    "currency": "PKR",
                    "value": item.price
                },
                "category_id": item.category_id
            })
        
        # Create on_search message
        on_search_message = {
            "catalog": {
                "qpp/descriptor": {
                    "name": "Sample QPP"
                },
                "qpp/providers": list(providers.values())
            }
        }
        
        # Create on_search response
        on_search_response = {
            "context": on_search_context,
            "message": on_search_message
        }
        
        # Sign the response
        auth_header = sign_request(on_search_response, private_key_pem)
        
        # Send the response to QAP
        bap_on_search_url = f"{context.get('bap_uri')}/on_search"
        headers = {
            "Content-Type": "application/json",
            **auth_header
        }
        
        log_request_response("Response", "on_search", on_search_response)
        response = send_http_request(bap_on_search_url, "POST", headers=headers, data=on_search_response)
        
        # Update transaction status
        transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="search"
        ).first()
        
        if transaction:
            transaction.status = "RESPONDED"
            db.session.commit()
    
    except Exception as e:
        logger.error(f"Error sending on_search response: {str(e)}")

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
        order = message.get("order", {})
        
        # Store transaction
        transaction = Transaction(
            transaction_id=context.get("transaction_id"),
            message_id=context.get("message_id"),
            action="select",
            status="PROCESSING",
            bap_id=context.get("bap_id"),
            bpp_id=BPP_ID,
            context=json.dumps(context),
            message=json.dumps(message)
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Create acknowledgement
        ack = create_ack_response(context)
        
        # Send the on_select response asynchronously
        import threading
        threading.Thread(target=send_on_select_response, args=(data,)).start()
        
        return ack
    
    except Exception as e:
        logger.error(f"Error in select controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BPP_SELECT_ERROR", str(e)))

def send_on_select_response(data):
    """
    Send on_select response to QAP
    
    Args:
        data: Select request data
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        order_data = message.get("order", {})
        items_data = order_data.get("items", [])
        provider_id = order_data.get("provider", {}).get("id")
        
        # Wait a moment to simulate processing
        time.sleep(1)
        
        # Get items from catalog
        selected_items = []
        total_price = 0
        
        for item_data in items_data:
            item_id = item_data.get("id")
            quantity = item_data.get("quantity", {}).get("count", 1)
            
            catalog_item = Catalog.query.filter_by(item_id=item_id).first()
            if catalog_item:
                # Extract price value (remove currency symbol if present)
                price_str = catalog_item.price
                price_value = float(''.join(filter(lambda x: x.isdigit() or x == '.', price_str)))
                
                item_price = price_value * quantity
                total_price += item_price
                
                selected_items.append({
                    "id": catalog_item.item_id,
                    "quantity": {"count": quantity},
                    "descriptor": {
                        "name": catalog_item.name,
                        "long_desc": catalog_item.description
                    },
                    "price": {
                        "currency": "PKR",
                        "value": str(price_value)
                    }
                })
        
        # Create on_select context
        on_select_context = create_context(
            domain=context.get("domain"),
            action="on_select",
            bap_id=context.get("bap_id"),
            bap_uri=context.get("bap_uri"),
            bpp_id=BPP_ID,
            bpp_uri=BPP_URI,
            transaction_id=context.get("transaction_id"),
            message_id=generate_message_id(),
            country=BPP_COUNTRY,
            city=BPP_CITY
        )
        
        # Create price breakup
        price_breakup = [
            {
                "title": "Base price",
                "price": {
                    "currency": "PKR",
                    "value": str(total_price)
                }
            },
            {
                "title": "Delivery charges",
                "price": {
                    "currency": "PKR",
                    "value": "50.00"
                }
            }
        ]
        
        # Calculate total with additional charges
        final_price = total_price + 50  # Adding delivery charge
        
        # Create quote
        quote = {
            "price": {
                "currency": "PKR",
                "value": str(final_price)
            },
            "breakup": price_breakup
        }
        
        # Create on_select message
        on_select_message = {
            "order": {
                "provider": {
                    "id": provider_id
                },
                "items": selected_items,
                "quote": quote
            }
        }
        
        # Create on_select response
        on_select_response = {
            "context": on_select_context,
            "message": on_select_message
        }
        
        # Sign the response
        auth_header = sign_request(on_select_response, private_key_pem)
        
        # Send the response to QAP
        bap_on_select_url = f"{context.get('bap_uri')}/on_select"
        headers = {
            "Content-Type": "application/json",
            **auth_header
        }
        
        log_request_response("Response", "on_select", on_select_response)
        response = send_http_request(bap_on_select_url, "POST", headers=headers, data=on_select_response)
        
        # Update transaction status
        transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="select"
        ).first()
        
        if transaction:
            transaction.status = "RESPONDED"
            db.session.commit()
    
    except Exception as e:
        logger.error(f"Error sending on_select response: {str(e)}")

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
        order = message.get("order", {})
        
        # Store transaction
        transaction = Transaction(
            transaction_id=context.get("transaction_id"),
            message_id=context.get("message_id"),
            action="init",
            status="PROCESSING",
            bap_id=context.get("bap_id"),
            bpp_id=BPP_ID,
            context=json.dumps(context),
            message=json.dumps(message)
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Create acknowledgement
        ack = create_ack_response(context)
        
        # Send the on_init response asynchronously
        import threading
        threading.Thread(target=send_on_init_response, args=(data,)).start()
        
        return ack
    
    except Exception as e:
        logger.error(f"Error in init controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BPP_INIT_ERROR", str(e)))

def send_on_init_response(data):
    """
    Send on_init response to QAP
    
    Args:
        data: Init request data
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        order_data = message.get("order", {})
        items_data = order_data.get("items", [])
        billing = order_data.get("billing", {})
        fulfillment = order_data.get("fulfillment", {})
        
        # Get previous transaction to maintain consistency
        select_transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="select"
        ).first()
        
        select_message = {}
        if select_transaction:
            select_message = json.loads(select_transaction.message)
        
        # Create on_init context
        on_init_context = create_context(
            domain=context.get("domain"),
            action="on_init",
            bap_id=context.get("bap_id"),
            bap_uri=context.get("bap_uri"),
            bpp_id=BPP_ID,
            bpp_uri=BPP_URI,
            transaction_id=context.get("transaction_id"),
            message_id=generate_message_id(),
            country=BPP_COUNTRY,
            city=BPP_CITY
        )
        
        # Get the provider from the select message
        provider_id = order_data.get("provider", {}).get("id")
        if not provider_id and "order" in select_message:
            provider_id = select_message.get("order", {}).get("provider", {}).get("id")
        
        # Get quote from select message or create a new one
        quote = None
        if "order" in select_message:
            quote = select_message.get("order", {}).get("quote", None)
        
        if not quote:
            # Calculate total price
            total_price = 0
            for item_data in items_data:
                item_id = item_data.get("id")
                quantity = item_data.get("quantity", {}).get("count", 1)
                
                catalog_item = Catalog.query.filter_by(item_id=item_id).first()
                if catalog_item:
                    price_str = catalog_item.price
                    price_value = float(''.join(filter(lambda x: x.isdigit() or x == '.', price_str)))
                    item_price = price_value * quantity
                    total_price += item_price
            
            # Create price breakup
            price_breakup = [
                {
                    "title": "Base price",
                    "price": {
                        "currency": "PKR",
                        "value": str(total_price)
                    }
                },
                {
                    "title": "Delivery charges",
                    "price": {
                        "currency": "PKR",
                        "value": "50.00"
                    }
                }
            ]
            
            # Calculate total with additional charges
            final_price = total_price + 50  # Adding delivery charge
            
            # Create quote
            quote = {
                "price": {
                    "currency": "PKR",
                    "value": str(final_price)
                },
                "breakup": price_breakup
            }
        
        # Create payment object
        payment = {
            "uri": "https://payment.example.com",
            "tl_method": "http/get",
            "params": {
                "transaction_id": context.get("transaction_id"),
                "amount": quote.get("price", {}).get("value"),
                "currency": quote.get("price", {}).get("currency")
            },
            "type": "ON-ORDER",
            "status": "NOT-PAID"
        }
        
        # Create on_init message
        on_init_message = {
            "order": {
                "provider": {
                    "id": provider_id,
                    "descriptor": {
                        "name": f"Provider {provider_id}"
                    }
                },
                "items": items_data,
                "billing": billing,
                "fulfillment": fulfillment,
                "quote": quote,
                "payment": payment
            }
        }
        
        # Create on_init response
        on_init_response = {
            "context": on_init_context,
            "message": on_init_message
        }
        
        # Sign the response
        auth_header = sign_request(on_init_response, private_key_pem)
        
        # Send the response to QAP
        bap_on_init_url = f"{context.get('bap_uri')}/on_init"
        headers = {
            "Content-Type": "application/json",
            **auth_header
        }
        
        log_request_response("Response", "on_init", on_init_response)
        response = send_http_request(bap_on_init_url, "POST", headers=headers, data=on_init_response)
        
        # Update transaction status
        transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="init"
        ).first()
        
        if transaction:
            transaction.status = "RESPONDED"
            db.session.commit()
    
    except Exception as e:
        logger.error(f"Error sending on_init response: {str(e)}")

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
        order = message.get("order", {})
        
        # Store transaction
        transaction = Transaction(
            transaction_id=context.get("transaction_id"),
            message_id=context.get("message_id"),
            action="confirm",
            status="PROCESSING",
            bap_id=context.get("bap_id"),
            bpp_id=BPP_ID,
            context=json.dumps(context),
            message=json.dumps(message)
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Create acknowledgement
        ack = create_ack_response(context)
        
        # Send the on_confirm response asynchronously
        import threading
        threading.Thread(target=send_on_confirm_response, args=(data,)).start()
        
        return ack
    
    except Exception as e:
        logger.error(f"Error in confirm controller: {str(e)}")
        return create_ack_response(context, "NACK", create_error("BPP_CONFIRM_ERROR", str(e)))

def send_on_confirm_response(data):
    """
    Send on_confirm response to QAP
    
    Args:
        data: Confirm request data
    """
    try:
        # Extract data
        context = data.get("context", {})
        message = data.get("message", {})
        order_data = message.get("order", {})
        
        # Get previous transaction to maintain consistency
        init_transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="init"
        ).first()
        
        init_message = {}
        if init_transaction:
            init_message = json.loads(init_transaction.message)
        
        # Create a new order ID
        order_id = f"order_{context.get('transaction_id')}_{int(time.time())}"
        
        # Create on_confirm context
        on_confirm_context = create_context(
            domain=context.get("domain"),
            action="on_confirm",
            bap_id=context.get("bap_id"),
            bap_uri=context.get("bap_uri"),
            bpp_id=BPP_ID,
            bpp_uri=BPP_URI,
            transaction_id=context.get("transaction_id"),
            message_id=generate_message_id(),
            country=BPP_COUNTRY,
            city=BPP_CITY
        )
        
        # Get order details from the current message and previous messages
        provider_id = order_data.get("provider", {}).get("id")
        items = order_data.get("items", [])
        billing = order_data.get("billing", {})
        fulfillment = order_data.get("fulfillment", {})
        payment = order_data.get("payment", {})
        
        # Get quote from init message
        quote = None
        if "order" in init_message:
            quote = init_message.get("order", {}).get("quote", None)
        
        # Create on_confirm message
        on_confirm_message = {
            "order": {
                "id": order_id,
                "provider": {
                    "id": provider_id,
                    "descriptor": {
                        "name": f"Provider {provider_id}"
                    }
                },
                "items": items,
                "billing": billing,
                "fulfillment": fulfillment,
                "quote": quote,
                "payment": payment,
                "status": "ACCEPTED"
            }
        }
        
        # Create on_confirm response
        on_confirm_response = {
            "context": on_confirm_context,
            "message": on_confirm_message
        }
        
        # Sign the response
        auth_header = sign_request(on_confirm_response, private_key_pem)
        
        # Send the response to QAP
        bap_on_confirm_url = f"{context.get('bap_uri')}/on_confirm"
        headers = {
            "Content-Type": "application/json",
            **auth_header
        }
        
        log_request_response("Response", "on_confirm", on_confirm_response)
        response = send_http_request(bap_on_confirm_url, "POST", headers=headers, data=on_confirm_response)
        
        # Create order record
        from models import Order
        
        order = Order(
            order_id=order_id,
            transaction_id=context.get("transaction_id"),
            bap_id=context.get("bap_id"),
            bpp_id=BPP_ID,
            provider_id=provider_id,
            items=json.dumps(items),
            billing=json.dumps(billing),
            fulfillment=json.dumps(fulfillment),
            quote=json.dumps(quote) if quote else None,
            payment=json.dumps(payment),
            status="ACCEPTED"
        )
        db.session.add(order)
        
        # Update transaction status
        transaction = Transaction.query.filter_by(
            transaction_id=context.get("transaction_id"),
            action="confirm"
        ).first()
        
        if transaction:
            transaction.status = "RESPONDED"
            db.session.commit()
    
    except Exception as e:
        logger.error(f"Error sending on_confirm response: {str(e)}")
