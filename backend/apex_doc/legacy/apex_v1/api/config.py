# api/config.py
"""
Configuration settings for APEX E-Commerce Platform
"""

import os
from pydantic import BaseSettings

class Settings(BaseSettings):
    # Database
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./apex_ecommerce.db")

    # JWT
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30

    # Stripe Payment Processing
    stripe_secret_key: str = os.getenv("STRIPE_SECRET_KEY", "")
    stripe_publishable_key: str = os.getenv("STRIPE_PUBLISHABLE_KEY", "")
    stripe_webhook_secret: str = os.getenv("STRIPE_WEBHOOK_SECRET", "")

    # APEX Configuration
    apex_storage_path: str = os.getenv("APEX_STORAGE_PATH", "storage/apex_certificates")
    apex_template_path: str = os.getenv("APEX_TEMPLATE_PATH", "storage/templates")
    apex_batch_storage: str = os.getenv("APEX_BATCH_STORAGE", "storage/apex_batches")

    # TrueMark Configuration
    polygon_rpc_url: str = os.getenv("POLYGON_RPC_URL", "https://polygon-rpc.com")
    truemark_contract_address: str = os.getenv("TRUEMARK_CONTRACT_ADDRESS", "")

    # Email (for notifications)
    smtp_server: str = os.getenv("SMTP_SERVER", "")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_username: str = os.getenv("SMTP_USERNAME", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")

    class Config:
        env_file = ".env"

settings = Settings()