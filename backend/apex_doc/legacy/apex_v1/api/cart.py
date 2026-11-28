# api/cart.py
"""
Shopping Cart API for APEX E-Commerce Platform
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from .database import get_db, DBCartItem, DBProduct, CartItem, CartItemBase
from .auth import get_current_user, DBUser

router = APIRouter()

class CartItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    product_description: str
    product_price: float
    quantity: int
    total_price: float
    image_url: str = None

class CartSummary(BaseModel):
    items: List[CartItemResponse]
    total_items: int
    total_amount: float

@router.get("/", response_model=CartSummary)
async def get_cart(current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get user's shopping cart"""
    cart_items = db.query(DBCartItem).filter(DBCartItem.user_id == current_user.id).all()

    items = []
    total_amount = 0.0

    for cart_item in cart_items:
        product = db.query(DBProduct).filter(DBProduct.id == cart_item.product_id).first()
        if product:
            item_total = product.price * cart_item.quantity
            total_amount += item_total

            items.append(CartItemResponse(
                id=cart_item.id,
                product_id=product.id,
                product_name=product.name,
                product_description=product.description,
                product_price=product.price,
                quantity=cart_item.quantity,
                total_price=item_total,
                image_url=product.image_url
            ))

    return CartSummary(
        items=items,
        total_items=len(items),
        total_amount=round(total_amount, 2)
    )

@router.post("/add", response_model=CartItem)
async def add_to_cart(
    item: CartItemBase,
    current_user: DBUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add item to cart"""
    # Check if product exists
    product = db.query(DBProduct).filter(
        DBProduct.id == item.product_id,
        DBProduct.is_active == True
    ).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Check if item already in cart
    existing_item = db.query(DBCartItem).filter(
        DBCartItem.user_id == current_user.id,
        DBCartItem.product_id == item.product_id
    ).first()

    if existing_item:
        # Update quantity
        existing_item.quantity += item.quantity
        db.commit()
        db.refresh(existing_item)
        return existing_item
    else:
        # Create new cart item
        cart_item = DBCartItem(
            user_id=current_user.id,
            product_id=item.product_id,
            quantity=item.quantity
        )
        db.add(cart_item)
        db.commit()
        db.refresh(cart_item)
        return cart_item

@router.put("/{item_id}", response_model=CartItem)
async def update_cart_item(
    item_id: int,
    quantity: int,
    current_user: DBUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update cart item quantity"""
    cart_item = db.query(DBCartItem).filter(
        DBCartItem.id == item_id,
        DBCartItem.user_id == current_user.id
    ).first()

    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    if quantity <= 0:
        # Remove item if quantity is 0 or negative
        db.delete(cart_item)
        db.commit()
        return cart_item

    cart_item.quantity = quantity
    db.commit()
    db.refresh(cart_item)
    return cart_item

@router.delete("/{item_id}")
async def remove_from_cart(
    item_id: int,
    current_user: DBUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove item from cart"""
    cart_item = db.query(DBCartItem).filter(
        DBCartItem.id == item_id,
        DBCartItem.user_id == current_user.id
    ).first()

    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    db.delete(cart_item)
    db.commit()

    return {"message": "Item removed from cart"}

@router.delete("/")
async def clear_cart(current_user: DBUser = Depends(get_current_user), db: Session = Depends(get_db)):
    """Clear entire cart"""
    db.query(DBCartItem).filter(DBCartItem.user_id == current_user.id).delete()
    db.commit()

    return {"message": "Cart cleared"}