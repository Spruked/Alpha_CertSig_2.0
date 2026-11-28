# api/products.py
"""
Products API for APEX E-Commerce Platform
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from .database import get_db, DBProduct, Product
from .auth import get_current_user

router = APIRouter()

@router.get("/", response_model=List[Product])
async def get_products(
    category: str = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get all products with optional filtering"""
    query = db.query(DBProduct).filter(DBProduct.is_active == True)

    if category:
        query = query.filter(DBProduct.category == category)

    products = query.offset(skip).limit(limit).all()
    return products

@router.get("/{product_id}", response_model=Product)
async def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get a specific product by ID"""
    product = db.query(DBProduct).filter(
        DBProduct.id == product_id,
        DBProduct.is_active == True
    ).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product

@router.get("/categories")
async def get_categories(db: Session = Depends(get_db)):
    """Get all available product categories"""
    categories = db.query(DBProduct.category).distinct().filter(DBProduct.is_active == True).all()
    return {"categories": [cat[0] for cat in categories]}