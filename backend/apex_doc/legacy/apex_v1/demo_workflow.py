#!/usr/bin/env python3
"""
APEX → TrueMark Complete Workflow Demo
Demonstrates the full provenance-to-asset pipeline
"""

import asyncio
import json
from pathlib import Path
from apex_protocol.apex_core import apex_protocol
from generate_truemark_metadata import generate_truemark_metadata
from datetime import datetime

async def demo_complete_workflow():
    """Demonstrate APEX → TrueMark workflow"""

    print("🔐 APEX Protocol Elite X → TrueMark Mint Workflow Demo")
    print("=" * 60)

    # Step 1: Generate APEX batch
    print("\n📄 Step 1: Generating APEX Forensic Batch")
    batch_config = {
        "batch_name": "WORKFLOW_DEMO",
        "organization_id": "DEMO_ORG",
        "metadata": {"program": "Workflow Demonstration"}
    }

    documents = [
        {
            "name": "John Citizen",
            "program": "Identity Verification",
            "timestamp": "2026-01-12T12:00:00Z"
        }
    ]

    print("   Creating batch with APEX provenance engine...")
    result = await apex_protocol.generate_batch(batch_config, documents)

    serial_number = result['documents'][0]['dals_serial']
    print(f"   ✅ Batch generated: {result['batch_id']}")
    print(f"   ✅ Document created: {serial_number}")

    # Step 2: Verify document
    print("\n🔍 Step 2: APEX Shepherd Verification")
    pdf_path = f"storage/apex_certificates/DEMO_ORG/{serial_number}.pdf"
    verification = await apex_protocol.verify_certificate(Path(pdf_path), serial_number)

    if verification['apex_status'] == 'VALID':
        print("   ✅ Document verified - all 13 forensic layers intact")
        print(f"   ✅ Blockchain anchor: {verification['blockchain_anchor']['chain']} Block #{verification['blockchain_anchor']['block_number']}")
    else:
        print("   ❌ Verification failed")
        return

    # Step 3: Generate TrueMark metadata
    print("\n🚀 Step 3: TrueMark Mint-Ready Metadata Generation")
    seal_path = f"storage/apex_certificates/DEMO_ORG/{serial_number}.seal.json"

    metadata_file = generate_truemark_metadata(
        pdf_path=pdf_path,
        apex_seal_path=seal_path,
        serial_number=serial_number,
        issuer="APEX Demo Organization",
        chain="polygon"
    )

    print(f"   ✅ Metadata generated: {metadata_file}")

    # Step 4: Show what TrueMark receives
    print("\n💎 Step 4: TrueMark Mint Payload Summary")
    with open(metadata_file, 'r') as f:
        metadata = json.load(f)

    print(f"   NFT Name: {metadata['name']}")
    print(f"   Issuer: {metadata['issuer']}")
    print(f"   Chain: {metadata['truemark']['chain']}")
    print(f"   Royalties: {metadata['truemark']['royalties_bps']/100}%")
    print(f"   Utility Class: {metadata['truemark']['utility_class']}")
    print(f"   Court Admissible: {'✅' if metadata['schema']['court_admissible'] else '❌'}")

    # Step 5: Simulate minting
    print("\n⛓️  Step 5: TrueMark Minting (Simulated)")
    # In production, this would call TrueMark smart contract
    simulated_token_id = f"0x{hash(serial_number) % (10**8):08x}"

    print(f"   🔨 Minting to blockchain...")
    print(f"   ✅ NFT Minted! Token ID: {simulated_token_id}")
    print(f"   ✅ View on TrueMark: https://truemark.io/token/{simulated_token_id}")

    # Step 6: Update document with token ID
    print("\n🔗 Step 6: Physical-Digital Link Establishment")
    print(f"   Updating document {serial_number} with token ID...")
    
    # Simulate the token ID update
    truemark_path = f"storage/apex_certificates/DEMO_ORG/{serial_number}.truemark.json"
    pdf_path = f"storage/apex_certificates/DEMO_ORG/{serial_number}.pdf"
    
    # Update metadata
    with open(truemark_path, 'r') as f:
        metadata = json.load(f)
    
    # Handle different metadata structures
    if 'truemark' in metadata:
        metadata['blockchain_token_id'] = simulated_token_id
        metadata['truemark']['minted_at'] = datetime.utcnow().isoformat() + "Z"
        metadata['truemark']['minted_on_chain'] = "polygon"
    else:
        metadata['blockchain_token_id'] = simulated_token_id
        metadata['minted_at'] = datetime.utcnow().isoformat() + "Z"
        metadata['minted_on_chain'] = "polygon"
    
    with open(truemark_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    # Update PDF footer
    updated_pdf_path = f"storage/apex_certificates/DEMO_ORG/{serial_number}.updated.pdf"
    with open(pdf_path, 'r') as f:
        content = f.read()
    
    updated_content = content.replace(
        'Blockchain Token ID: Not yet minted - Ready for TrueMark',
        f'Blockchain Token ID: {simulated_token_id}'
    ).replace(
        'View NFT: https://truemark.io/token/pending',
        f'View NFT: https://truemark.io/token/{simulated_token_id}'
    )
    
    with open(updated_pdf_path, 'w') as f:
        f.write(updated_content)
    
    print(f"   ✅ Document updated with token ID: {simulated_token_id}")
    print(f"   ✅ Updated PDF: {updated_pdf_path}")
    print(f"   🔗 Physical document → Digital twin → Immutable asset")

    # Step 7: TrueMark Callback Processing
    print("\n🔄 Step 7: TrueMark Mint Callback Processing")
    print(f"   Smart contract confirms minting and calls APEX callback...")

    # Simulate the callback data that TrueMark would send
    callback_data = {
        "serial_number": serial_number,
        "organization_id": "DEMO_ORG",
        "token_id": simulated_token_id,
        "transaction_hash": f"0x{hash(f'{serial_number}_tx') % (10**64):064x}",
        "block_number": 56310998,
        "chain": "polygon",
        "contract_address": "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
        "minter_address": "0x1234567890123456789012345678901234567890",
        "mint_timestamp": datetime.utcnow().isoformat() + "Z",
        "royalty_bps": 500,
        "metadata_uri": f"ipfs://Qm{hash(serial_number) % (10**44):044x}"
    }

    # Process the callback
    from mint_callback import MintCallbackHandler
    handler = MintCallbackHandler()
    callback_result = handler.process_mint_callback(callback_data)

    print(f"   ✅ Callback processed successfully")
    print(f"   ✅ Final PDF: {callback_result['updated_pdf_path']}")
    print(f"   ✅ Blockchain URLs generated")
    print(f"   🔗 Document now has live blockchain links")

    print("\n" + "=" * 60)
    print("🎯 WORKFLOW COMPLETE")
    print("   APEX Provenance Engine → TrueMark Asset Birth")
    print("   Document is now: Verified Reality Infrastructure")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(demo_complete_workflow())