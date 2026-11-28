# api/checkout.py
"""
Checkout and Payment Processing API for APEX E-Commerce Platform
Stripe integration for secure payments
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import stripe
import os
from datetime import datetime

from .database import get_db, DBOrder, DBOrderItem, DBCartItem, DBProduct
from .auth import get_current_user, DBUser
from .config import settings

router = APIRouter()

# Initialize Stripe
stripe.api_key = settings.stripe_secret_key

class CheckoutItem(BaseModel):
    product_id: int
    quantity: int

class CheckoutRequest(BaseModel):
    items: List[CheckoutItem]

class PaymentIntentRequest(BaseModel):
    amount: float
    currency: str = "usd"

class PaymentIntentResponse(BaseModel):
    client_secret: str
    payment_intent_id: str

@router.post("/create-payment-intent", response_model=PaymentIntentResponse)
async def create_payment_intent(
    request: PaymentIntentRequest,
    current_user: DBUser = Depends(get_current_user)
):
    """Create Stripe PaymentIntent for checkout"""
    try:
        # Convert amount to cents
        amount_in_cents = int(request.amount * 100)

        # Create PaymentIntent
        payment_intent = stripe.PaymentIntent.create(
            amount=amount_in_cents,
            currency=request.currency,
            metadata={
                'user_id': str(current_user.id),
                'user_email': current_user.email
            }
        )

        return PaymentIntentResponse(
            client_secret=payment_intent.client_secret,
            payment_intent_id=payment_intent.id
        )

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Payment intent creation failed: {str(e)}")

@router.post("/create-order")
async def create_order(
    payment_intent_id: str,
    current_user: DBUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create order from cart after successful payment"""
    try:
        # Get cart items
        cart_items = db.query(DBCartItem).filter(DBCartItem.user_id == current_user.id).all()

        if not cart_items:
            raise HTTPException(status_code=400, detail="Cart is empty")

        # Calculate total
        total_amount = 0.0
        order_items = []

        for cart_item in cart_items:
            product = db.query(DBProduct).filter(DBProduct.id == cart_item.product_id).first()
            if product:
                item_total = product.price * cart_item.quantity
                total_amount += item_total

                order_items.append({
                    'product_id': product.id,
                    'quantity': cart_item.quantity,
                    'price': product.price
                })

        # Create order
        order = DBOrder(
            user_id=current_user.id,
            total_amount=total_amount,
            status="paid",
            stripe_payment_id=payment_intent_id
        )

        db.add(order)
        db.flush()  # Get order ID

        # Create order items
        for item_data in order_items:
            order_item = DBOrderItem(
                order_id=order.id,
                **item_data
            )
            db.add(order_item)

        # Clear cart
        db.query(DBCartItem).filter(DBCartItem.user_id == current_user.id).delete()

        db.commit()

        # Process APEX/TrueMark services based on products purchased
        await process_order_services(order.id, order_items, db)

        return {
            "order_id": order.id,
            "total_amount": total_amount,
            "status": "paid",
            "message": "Order created successfully"
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Order creation failed: {str(e)}")

@router.get("/orders")
async def get_user_orders(current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user's order history"""
    orders = db.query(DBOrder).filter(DBOrder.user_id == current_user.id).all()

    order_list = []
    for order in orders:
        order_items = db.query(DBOrderItem).filter(DBOrderItem.order_id == order.id).all()
        items = []
        for item in order_items:
            product = db.query(DBProduct).filter(DBProduct.id == item.product_id).first()
            items.append({
                "product_name": product.name if product else "Unknown Product",
                "quantity": item.quantity,
                "price": item.price,
                "total": item.price * item.quantity
            })

        order_list.append({
            "id": order.id,
            "total_amount": order.total_amount,
            "status": order.status,
            "created_at": order.created_at,
            "items": items
        })

    return {"orders": order_list}

@router.post("/webhook")
async def stripe_webhook(request: Request):
    """Handle Stripe webhooks"""
    payload = await request.body()
    sig_header = request.headers.get('stripe-signature')

    try:
        # Verify webhook signature
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.stripe_webhook_secret
        )

        # Handle the event
        if event['type'] == 'payment_intent.succeeded':
            payment_intent = event['data']['object']
            await handle_payment_success(payment_intent)

        elif event['type'] == 'payment_intent.payment_failed':
            payment_intent = event['data']['object']
            await handle_payment_failure(payment_intent)

        return {"status": "success"}

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook error: {str(e)}")

async def handle_payment_success(payment_intent):
    """Handle successful payment"""
    print(f"Payment succeeded: {payment_intent['id']}")
    # Additional processing can be added here

async def handle_payment_failure(payment_intent):
    """Handle failed payment"""
    print(f"Payment failed: {payment_intent['id']}")
    # Additional processing can be added here

async def process_order_services(order_id: int, order_items: List[dict], db: Session):
    """Process APEX and TrueMark services for the order"""
    # Import here to avoid circular imports
    from .truemark import process_truemark_order
    from .batch import process_apex_order

    for item in order_items:
        product = db.query(DBProduct).filter(DBProduct.id == item['product_id']).first()

        if product.category == "truemark_nfts":
            # Process TrueMark NFT minting
            await process_truemark_order(order_id, item, product)
        elif product.category == "apex_documents":
            # Process APEX document generation
            await process_apex_order(order_id, item, product)
        elif product.category == "bundles":
            # Process both APEX and TrueMark
            await process_apex_order(order_id, item, product)
            await process_truemark_order(order_id, item, product)