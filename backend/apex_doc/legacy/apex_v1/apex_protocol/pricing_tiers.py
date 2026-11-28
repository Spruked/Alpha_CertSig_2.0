# apex_protocol/pricing_tiers.py
"""
APEX Service Tiers - Pricing & Feature Matrix
"""

from enum import Enum
from typing import Dict, Any, List
from dataclasses import dataclass

class ServiceTier(Enum):
    """Three-tier service model"""
    BASIC = "basic"
    PROFESSIONAL = "professional"
    ELITE = "elite"

@dataclass
class TierFeatures:
    """Feature set per tier"""
    tier: ServiceTier
    price_per_document: float
    monthly_fee: float
    layers_enabled: List[int]
    batch_support: bool
    blockchain_anchor: bool
    chain_link_crypto: bool
    mechanical_simulation: bool
    tamper_report: bool
    verification_portal_branding: str

# Service definitions
TIER_CONFIG = {
    ServiceTier.BASIC: {
        "name": "APEX Basic",
        "price_per_document": 5.00,
        "monthly_fee": 49.00,
        "layers_enabled": [2, 3, 6],  # Guilloche, Watermark, QR only
        "batch_support": False,
        "blockchain_anchor": False,
        "chain_link_crypto": False,
        "mechanical_simulation": False,
        "tamper_report": False,
        "verification_portal_branding": "GOAT Standard"
    },
    ServiceTier.PROFESSIONAL: {
        "name": "APEX Professional",
        "price_per_document": 12.00,
        "monthly_fee": 299.00,
        "layers_enabled": [2, 3, 4, 5, 6, 8],  # Add typography, emboss, noise
        "batch_support": True,
        "blockchain_anchor": True,
        "chain_link_crypto": True,
        "mechanical_simulation": True,
        "tamper_report": True,
        "verification_portal_branding": "Organization Logo + GOAT"
    },
    ServiceTier.ELITE: {
        "name": "APEX Elite X",
        "price_per_document": 25.00,
        "monthly_fee": 999.00,
        "layers_enabled": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],  # All layers
        "batch_support": True,
        "blockchain_anchor": True,
        "chain_link_crypto": True,
        "mechanical_simulation": True,
        "tamper_report": True,
        "custom_guilloche": True,
        "dedicated_chain": True,
        "verification_portal_branding": "Full White-Label"
    }
}

class TierManager:
    """Manages pricing and feature access per organization"""
    
    def __init__(self, db_connection):
        self.db = db_connection
    
    def get_org_tier(self, org_id: str) -> ServiceTier:
        """Get organization's subscribed tier"""
        # In production, query database
        # Default: Basic tier
        return ServiceTier.PROFESSIONAL  # Changed for testing
    
    def calculate_batch_price(self, org_id: str, quantity: int) -> Dict[str, float]:
        """Calculate bulk pricing with discounts"""
        
        tier = self.get_org_tier(org_id)
        config = TIER_CONFIG[tier]
        
        base_price = config["price_per_document"] * quantity
        
        # Apply tier-based discounts
        if tier == ServiceTier.ELITE:
            discount = 0.20  # 20% bulk discount
        elif tier == ServiceTier.PROFESSIONAL:
            discount = 0.10  # 10% bulk discount
        else:
            discount = 0.0
        
        discounted = base_price * (1 - discount)
        monthly_fee = config["monthly_fee"]
        
        return {
            "tier": tier.value,
            "quantity": quantity,
            "base_price": round(base_price, 2),
            "discount_percent": int(discount * 100),
            "discounted_price": round(discounted, 2),
            "monthly_fee": monthly_fee,
            "total_first_month": round(discounted + monthly_fee, 2)
        }
    
    def get_enabled_layers(self, org_id: str) -> List[int]:
        """Get which APEX layers organization can use"""
        tier = self.get_org_tier(org_id)
        return TIER_CONFIG[tier]["layers_enabled"]
    
    def can_access_feature(self, org_id: str, feature: str) -> bool:
        """Check if organization has access to specific feature"""
        
        tier = self.get_org_tier(org_id)
        config = TIER_CONFIG[tier]
        
        feature_map = {
            "batch_support": "batch_support",
            "chain_link": "chain_link_crypto",
            "mechanical_simulation": "mechanical_simulation",
            "tamper_report": "tamper_report",
            "blockchain": "blockchain_anchor",
            "custom_guilloche": "custom_guilloche"
        }
        
        return config.get(feature_map.get(feature, ""), False)