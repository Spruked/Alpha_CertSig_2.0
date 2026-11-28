# api/database.py
"""
Database configuration and models for APEX E-Commerce Platform
"""

import os
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from typing import Optional
import databases
from pydantic import BaseModel

# Database URL from environment
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./apex_ecommerce.db")

# SQLAlchemy setup
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Pydantic models for API responses
class UserBase(BaseModel):
    email: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True

class ProductBase(BaseModel):
    name: str
    description: str
    price: float
    category: str
    image_url: Optional[str] = None

class Product(ProductBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True

class CartItemBase(BaseModel):
    product_id: int
    quantity: int

class CartItem(CartItemBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class OrderBase(BaseModel):
    total_amount: float
    status: str = "pending"

class Order(OrderBase):
    id: int
    user_id: int
    created_at: datetime
    stripe_payment_id: Optional[str] = None

    class Config:
        from_attributes = True

# SQLAlchemy models
class DBUser(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # Relationships
    cart_items = relationship("DBCartItem", back_populates="user")
    orders = relationship("DBOrder", back_populates="user")

class DBProduct(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(Text)
    price = Column(Float)
    category = Column(String, index=True)
    image_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # Relationships
    cart_items = relationship("DBCartItem", back_populates="product")

class DBCartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("DBUser", back_populates="cart_items")
    product = relationship("DBProduct", back_populates="cart_items")

class DBOrder(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    total_amount = Column(Float)
    status = Column(String, default="pending")
    stripe_payment_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("DBUser", back_populates="orders")
    items = relationship("DBOrderItem", back_populates="order")

class DBOrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer)
    price = Column(Float)  # Price at time of purchase
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    order = relationship("DBOrder", back_populates="items")

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def init_db():
    """Initialize database and create tables"""
    Base.metadata.create_all(bind=engine)

    # Create default products if they don't exist
    db = SessionLocal()
    try:
        # Check if products exist
        products_count = db.query(DBProduct).count()
        if products_count == 0:
            # Create default APEX products
            default_products = [
                {
                    "name": "APEX Document Generation - Basic",
                    "description": "Generate a single forensic document with 13-layer verification. Perfect for contracts, certificates, and legal documents.",
                    "price": 25.00,
                    "category": "apex_documents",
                    "image_url": "/static/images/apex_basic.png"
                },
                {
                    "name": "APEX Document Generation - Professional",
                    "description": "Generate up to 10 forensic documents with batch processing and enhanced verification. Includes priority processing.",
                    "price": 200.00,
                    "category": "apex_documents",
                    "image_url": "/static/images/apex_pro.png"
                },
                {
                    "name": "APEX Document Generation - Enterprise",
                    "description": "Unlimited forensic document generation with custom templates, API access, and dedicated support.",
                    "price": 1000.00,
                    "category": "apex_documents",
                    "image_url": "/static/images/apex_enterprise.png"
                },
                {
                    "name": "TrueMark NFT Minting - Single",
                    "description": "Mint your APEX document as a verified reality NFT on Polygon blockchain. Includes gas fees and marketplace listing.",
                    "price": 15.00,
                    "category": "truemark_nfts",
                    "image_url": "/static/images/truemark_single.png"
                },
                {
                    "name": "TrueMark NFT Minting - Collection",
                    "description": "Mint a collection of APEX documents as NFTs with optimized gas fees and bulk marketplace listings.",
                    "price": 100.00,
                    "category": "truemark_nfts",
                    "image_url": "/static/images/truemark_collection.png"
                },
                {
                    "name": "APEX + TrueMark Bundle",
                    "description": "Complete package: Generate forensic document + mint as NFT. Save 20% on combined services.",
                    "price": 32.00,
                    "category": "bundles",
                    "image_url": "/static/images/bundle_complete.png"
                }
            ]

            for product_data in default_products:
                product = DBProduct(**product_data)
                db.add(product)

            db.commit()
            print("✅ Default products created")

    finally:
        db.close()