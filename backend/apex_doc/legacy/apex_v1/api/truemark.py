# api/truemark.py
"""
TrueMark Integration API for APEX E-Commerce Platform
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Dict, Any
import asyncio
import os
from pathlib import Path

from .database import get_db
from .auth import get_current_user, DBUser

# Import existing TrueMark functionality
try:
    from generate_truemark_metadata import generate_truemark_metadata
    from mint_callback import process_mint_callback
except ImportError:
    # Fallback if modules not found
    def generate_truemark_metadata(*args, **kwargs):
        return {"error": "TrueMark module not available"}

    def process_mint_callback(*args, **kwargs):
        return {"error": "Mint callback module not available"}

router = APIRouter()

class TrueMarkRequest(BaseModel):
    apex_serial: str
    issuer: str
    chain: str = "polygon"

class MintCallbackRequest(BaseModel):
    serial_number: str
    token_id: str
    transaction_hash: str
    block_number: int
    contract_address: str
    chain: str = "polygon"
    metadata_uri: str = None

@router.post("/generate-metadata")
async def generate_truemark_metadata_endpoint(
    request: TrueMarkRequest,
    current_user: DBUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate TrueMark metadata for APEX document"""
    try:
        # Generate metadata using existing function
        metadata = generate_truemark_metadata(
            apex_serial=request.apex_serial,
            issuer=request.issuer,
            chain=request.chain
        )

        return {
            "success": True,
            "metadata": metadata,
            "message": "TrueMark metadata generated successfully"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Metadata generation failed: {str(e)}")

@router.post("/mint-callback")
async def truemark_mint_callback(request: MintCallbackRequest):
    """Handle TrueMark mint completion callback"""
    try:
        # Process callback using existing function
        result = process_mint_callback(request.dict())

        return {
            "success": True,
            "result": result,
            "message": "Mint callback processed successfully"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Callback processing failed: {str(e)}")

@router.get("/mint-status/{serial_number}")
async def get_mint_status(serial_number: str):
    """Check minting status for APEX serial"""
    # This would typically check a database or blockchain
    # For now, return mock status
    return {
        "serial_number": serial_number,
        "status": "pending",  # pending, minted, failed
        "token_id": None,
        "transaction_hash": None,
        "blockchain_url": None
    }

async def process_truemark_order(order_id: int, item: Dict[str, Any], product):
    """Process TrueMark NFT minting for an order"""
    try:
        # Generate a mock APEX serial for demonstration
        # In production, this would be generated from APEX document creation
        apex_serial = f"APX-{order_id:06d}-{item['product_id']:03d}"

        # Generate metadata
        metadata = generate_truemark_metadata(
            apex_serial=apex_serial,
            issuer="APEX Protocol Marketplace",
            chain="polygon"
        )

        # In production, this would trigger actual blockchain minting
        # For now, simulate the process
        print(f"Processing TrueMark mint for order {order_id}: {apex_serial}")

        # Store metadata file
        metadata_path = Path("storage/truemark_metadata") / f"{apex_serial}.json"
        metadata_path.parent.mkdir(parents=True, exist_ok=True)

        import json
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)

        return {
            "order_id": order_id,
            "apex_serial": apex_serial,
            "metadata_path": str(metadata_path),
            "status": "metadata_generated"
        }

    except Exception as e:
        print(f"TrueMark processing failed for order {order_id}: {str(e)}")
        return {"error": str(e)}