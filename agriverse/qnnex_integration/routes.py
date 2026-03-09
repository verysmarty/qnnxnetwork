"""
Agriverse Platform - Qnnex Integration Routes
"""
import json
import uuid
from datetime import datetime
from flask import Blueprint, jsonify, request, current_app
from agriverse.models.qnnex import QnnexTransaction, QnnexCapability, QnnexOrder
from agriverse.models.base import QnnexIntegration
from agriverse.models.agriculture import AgriculturalProduct, Farm, Field, Crop
from agriverse.qnnex_integration.utils import verify_qnnex_signature, sign_response
from app import db

# Create blueprint
qnnex_bp = Blueprint('qnnex', __name__)

# --- Qnnex Callback Routes ---

@qnnex_bp.route('/callback', methods=['POST'])
def qnnex_callback():
    """
    Main callback endpoint for Qnnex network
    Handles incoming requests from QAPs
    """
    # Verify signature if required
    # verify_qnnex_signature(request)
    
    data = request.json
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        context = data.get('context', {})
        action = context.get('action')
        
        # Record the transaction
        transaction = QnnexTransaction(
            transaction_id=context.get('transaction_id', str(uuid.uuid4())),
            message_id=context.get('message_id', str(uuid.uuid4())),
            qnnex_action=action,
            qap_id=context.get('qap_id'),
            context=json.dumps(context),
            message=json.dumps(data.get('message', {}))
        )
        db.session.add(transaction)
        db.session.commit()
        
        # Route to appropriate handler based on action
        if action == 'search':
            return handle_search(transaction, data)
        elif action == 'select':
            return handle_select(transaction, data)
        elif action == 'init':
            return handle_init(transaction, data)
        elif action == 'confirm':
            return handle_confirm(transaction, data)
        else:
            transaction.error = f"Unsupported action: {action}"
            transaction.status = "ERROR"
            db.session.commit()
            return jsonify({'error': f'Unsupported action: {action}'}), 400
            
    except Exception as e:
        current_app.logger.error(f"Error processing Qnnex callback: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


def handle_search(transaction, data):
    """Handle search requests from QAPs"""
    try:
        message = data.get('message', {})
        intent = message.get('intent', {})
        category = intent.get('category', {}).get('descriptor', {}).get('name')
        
        # Update transaction status
        transaction.status = "PROCESSING"
        db.session.commit()
        
        # Query available products based on search criteria
        if category:
            products = AgriculturalProduct.query.filter_by(
                status="AVAILABLE", 
                category=category
            ).all()
        else:
            products = AgriculturalProduct.query.filter_by(
                status="AVAILABLE"
            ).all()
        
        # Prepare catalog response
        catalog = {
            "providers": []
        }
        
        if products:
            # Group products by seller
            sellers = {}
            for product in products:
                if product.seller_id not in sellers:
                    sellers[product.seller_id] = {
                        "id": str(product.seller_id),
                        "descriptor": {
                            "name": product.seller.username if product.seller else "Unknown"
                        },
                        "items": []
                    }
                
                # Add product to seller's items
                sellers[product.seller_id]["items"].append({
                    "id": str(product.id),
                    "descriptor": {
                        "name": product.name,
                        "short_desc": product.description[:100] + "..." if product.description and len(product.description) > 100 else product.description
                    },
                    "quantity": {
                        "available": {
                            "count": str(product.quantity_available)
                        },
                        "unit": product.unit
                    },
                    "price": {
                        "currency": product.currency,
                        "value": str(product.price_per_unit)
                    },
                    "category_id": product.category,
                    "tags": [
                        {"descriptor": {"name": "organic", "value": "true" if product.organic else "false"}}
                    ]
                })
            
            # Add providers to catalog
            catalog["providers"] = list(sellers.values())
        
        # Create response context
        context = json.loads(transaction.context)
        context["action"] = "on_search"
        
        # Prepare response
        response = {
            "context": context,
            "message": {
                "catalog": catalog
            }
        }
        
        # Update transaction
        transaction.status = "COMPLETED"
        transaction.response_sent = True
        db.session.commit()
        
        # Return response
        return jsonify(response)
        
    except Exception as e:
        transaction.error = str(e)
        transaction.status = "ERROR"
        db.session.commit()
        current_app.logger.error(f"Error handling search: {str(e)}")
        return jsonify({'error': 'Failed to process search request'}), 500


def handle_select(transaction, data):
    """Handle select requests from QAPs"""
    try:
        message = data.get('message', {})
        order = message.get('order', {})
        items = order.get('items', [])
        
        # Update transaction status
        transaction.status = "PROCESSING"
        db.session.commit()
        
        # Validate item selections
        product_ids = [item.get('id') for item in items]
        products = []
        
        for product_id in product_ids:
            try:
                product = AgriculturalProduct.query.get(int(product_id))
                if product and product.status == "AVAILABLE":
                    products.append(product)
            except (ValueError, TypeError):
                # Skip invalid IDs
                pass
        
        # Prepare order response
        order_response = {
            "provider": {
                "id": str(products[0].seller_id) if products else "unknown"
            },
            "items": [],
            "quote": {
                "price": {
                    "currency": products[0].currency if products else "USD",
                    "value": "0"
                },
                "breakup": []
            }
        }
        
        total_price = 0
        for product in products:
            item_quantity = next((item.get('quantity', {}).get('count', '1') for item in items if item.get('id') == str(product.id)), '1')
            try:
                quantity = float(item_quantity)
            except (ValueError, TypeError):
                quantity = 1
                
            item_price = product.price_per_unit * quantity
            total_price += item_price
            
            # Add item to order
            order_response["items"].append({
                "id": str(product.id),
                "descriptor": {
                    "name": product.name
                },
                "quantity": {
                    "count": str(quantity),
                    "unit": product.unit
                },
                "price": {
                    "currency": product.currency,
                    "value": str(product.price_per_unit)
                }
            })
            
            # Add price breakup
            order_response["quote"]["breakup"].append({
                "item": {
                    "id": str(product.id),
                    "descriptor": {
                        "name": product.name
                    }
                },
                "price": {
                    "currency": product.currency,
                    "value": str(item_price)
                }
            })
        
        # Update total price
        order_response["quote"]["price"]["value"] = str(total_price)
        
        # Create response context
        context = json.loads(transaction.context)
        context["action"] = "on_select"
        
        # Prepare response
        response = {
            "context": context,
            "message": {
                "order": order_response
            }
        }
        
        # Update transaction
        transaction.status = "COMPLETED"
        transaction.response_sent = True
        db.session.commit()
        
        # Return response
        return jsonify(response)
        
    except Exception as e:
        transaction.error = str(e)
        transaction.status = "ERROR"
        db.session.commit()
        current_app.logger.error(f"Error handling select: {str(e)}")
        return jsonify({'error': 'Failed to process select request'}), 500


def handle_init(transaction, data):
    """Handle init requests from QAPs"""
    try:
        message = data.get('message', {})
        order = message.get('order', {})
        items = order.get('items', [])
        billing = order.get('billing', {})
        
        # Update transaction status
        transaction.status = "PROCESSING"
        db.session.commit()
        
        # Validate items
        product_ids = [item.get('id') for item in items]
        products = []
        
        for product_id in product_ids:
            try:
                product = AgriculturalProduct.query.get(int(product_id))
                if product and product.status == "AVAILABLE":
                    products.append(product)
            except (ValueError, TypeError):
                # Skip invalid IDs
                pass
        
        if not products:
            transaction.error = "No valid products found"
            transaction.status = "ERROR"
            db.session.commit()
            return jsonify({'error': 'No valid products found'}), 400
        
        # Create Qnnex order
        qnnex_order = QnnexOrder(
            order_id=str(uuid.uuid4()),
            qnnex_transaction_id=transaction.transaction_id,
            qap_id=transaction.qap_id,
            order_type="product",
            items=json.dumps(items),
            status="CREATED",
            total_price=float(order.get('quote', {}).get('price', {}).get('value', 0)),
            currency=order.get('quote', {}).get('price', {}).get('currency', 'USD')
        )
        db.session.add(qnnex_order)
        db.session.commit()
        
        # Create response context
        context = json.loads(transaction.context)
        context["action"] = "on_init"
        
        # Prepare response with order details
        response = {
            "context": context,
            "message": {
                "order": {
                    "id": qnnex_order.order_id,
                    "provider": {
                        "id": str(products[0].seller_id)
                    },
                    "items": items,
                    "billing": billing,
                    "quote": order.get('quote', {}),
                    "payment": {
                        "uri": f"/api/payment/{qnnex_order.order_id}",
                        "type": "ON-ORDER",
                        "status": "NOT-PAID"
                    },
                    "created_at": datetime.utcnow().isoformat(),
                    "updated_at": datetime.utcnow().isoformat()
                }
            }
        }
        
        # Update transaction
        transaction.status = "COMPLETED"
        transaction.response_sent = True
        transaction.agriverse_entity_id = str(qnnex_order.id)
        transaction.entity_type = "order"
        db.session.commit()
        
        # Return response
        return jsonify(response)
        
    except Exception as e:
        transaction.error = str(e)
        transaction.status = "ERROR"
        db.session.commit()
        current_app.logger.error(f"Error handling init: {str(e)}")
        return jsonify({'error': 'Failed to process init request'}), 500


def handle_confirm(transaction, data):
    """Handle confirm requests from QAPs"""
    try:
        message = data.get('message', {})
        order_data = message.get('order', {})
        order_id = order_data.get('id')
        
        # Update transaction status
        transaction.status = "PROCESSING"
        db.session.commit()
        
        # Find the order
        qnnex_order = QnnexOrder.query.filter_by(order_id=order_id).first()
        if not qnnex_order:
            transaction.error = f"Order not found: {order_id}"
            transaction.status = "ERROR"
            db.session.commit()
            return jsonify({'error': f'Order not found: {order_id}'}), 404
        
        # Update order status
        qnnex_order.status = "CONFIRMED"
        qnnex_order.updated_at = datetime.utcnow()
        db.session.commit()
        
        # Process payment if provided
        payment = order_data.get('payment', {})
        if payment.get('status') == 'PAID':
            qnnex_order.payment_status = "COMPLETED"
            db.session.commit()
        
        # Create response context
        context = json.loads(transaction.context)
        context["action"] = "on_confirm"
        
        # Prepare response
        response = {
            "context": context,
            "message": {
                "order": {
                    "id": qnnex_order.order_id,
                    "status": "CONFIRMED",
                    "provider": order_data.get('provider', {}),
                    "items": json.loads(qnnex_order.items),
                    "billing": order_data.get('billing', {}),
                    "fulfillment": {
                        "status": "PENDING"
                    },
                    "quote": order_data.get('quote', {}),
                    "payment": {
                        "status": qnnex_order.payment_status
                    },
                    "created_at": qnnex_order.created_at.isoformat(),
                    "updated_at": qnnex_order.updated_at.isoformat()
                }
            }
        }
        
        # Update transaction
        transaction.status = "COMPLETED"
        transaction.response_sent = True
        db.session.commit()
        
        # Return response
        return jsonify(response)
        
    except Exception as e:
        transaction.error = str(e)
        transaction.status = "ERROR"
        db.session.commit()
        current_app.logger.error(f"Error handling confirm: {str(e)}")
        return jsonify({'error': 'Failed to process confirm request'}), 500

# --- Registry Integration Routes ---

@qnnex_bp.route('/subscribe', methods=['POST'])
def subscribe_to_registry():
    """
    Register this instance as a QPP with the Qnnex Registry
    """
    try:
        # Get existing configuration or create new
        qnnex_config = QnnexIntegration.query.first()
        
        if not qnnex_config:
            # Generate new signing keys if needed
            # private_key, public_key = generate_key_pair()
            private_key = "sample_private_key"  # In production, generate real keys
            public_key = "sample_public_key"    # In production, generate real keys
            
            # Create new configuration
            qnnex_config = QnnexIntegration(
                qnnex_entity_id=f"agriverse.qpp.{str(uuid.uuid4())[:8]}",
                signing_private_key=private_key,
                signing_public_key=public_key,
                callback_url=request.host_url.rstrip('/') + "/qnnex/callback",
                registry_url=current_app.config.get("QNNEX_REGISTRY_URL", "http://localhost:5000/api/registry")
            )
            db.session.add(qnnex_config)
            db.session.commit()
        
        # Prepare registry subscription request
        subscription_request = {
            "subscriber_id": qnnex_config.qnnex_entity_id,
            "subscriber_url": qnnex_config.callback_url,
            "type": "QPP",
            "domain": "agriculture",
            "city": "Lahore",
            "country": "Pakistan",
            "signing_public_key": qnnex_config.signing_public_key,
            "capabilities": json.dumps({
                "agriculture": {
                    "crops": ["wheat", "rice", "cotton", "sugarcane"],
                    "services": ["soil_analysis", "weather_forecasting", "crop_monitoring"]
                }
            })
        }
        
        # TODO: Make actual HTTP request to Registry
        # In a real implementation, this would use requests library to call the registry API
        
        return jsonify({
            "status": "success",
            "message": "Subscription request submitted",
            "qnnex_entity_id": qnnex_config.qnnex_entity_id
        })
        
    except Exception as e:
        current_app.logger.error(f"Error subscribing to registry: {str(e)}")
        return jsonify({'error': 'Failed to subscribe to registry'}), 500


@qnnex_bp.route('/config', methods=['GET'])
def get_qnnex_config():
    """Get Qnnex integration configuration"""
    qnnex_config = QnnexIntegration.query.first()
    
    if not qnnex_config:
        return jsonify({
            "status": "not_configured",
            "message": "Qnnex integration not configured"
        })
    
    return jsonify({
        "status": "configured",
        "entity_id": qnnex_config.qnnex_entity_id,
        "entity_type": qnnex_config.qnnex_entity_type,
        "callback_url": qnnex_config.callback_url,
        "registry_url": qnnex_config.registry_url,
        "status": qnnex_config.status,
        "domain": qnnex_config.domain,
        "transaction_count": qnnex_config.transaction_count
    })