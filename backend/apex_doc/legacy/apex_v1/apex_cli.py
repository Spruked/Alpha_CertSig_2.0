# apex_cli.py
"""
APEX Protocol Command-Line Interface
Generate batches, verify documents, check integrity
"""

import asyncio
import argparse
from pathlib import Path
from apex_protocol.apex_core import apex_protocol
import json
from datetime import datetime

async def generate_batch_cli(args):
    """Generate document batch from CLI"""
    
    batch_config = {
        "batch_name": args.batch_name,
        "organization_id": args.org_id,
        "metadata": {"program": args.program}
    }
    
    # Load documents from CSV or JSON
    import json
    with open(args.documents_file, 'r') as f:
        documents = json.load(f)
    
    result = await apex_protocol.generate_batch(batch_config, documents)
    
    print(f"\n✅ Batch {result['batch_id']} generated:")
    print(f"   {result['total_documents']} documents")
    print(f"   Price: ${result['pricing']['discounted_price']}")
    print(f"\nDocuments:")
    for doc in result['documents']:
        print(f"   - {doc['dals_serial']} (Seal: {doc['apex_seal']})")

async def show_truemark_cli(args):
    """Show TrueMark metadata for a document"""
    
    # Parse serial to get batch info - assume TEST001 for now
    # In production, this would be stored in a database
    batch_id = "TEST001"
    
    truemark_path = Path(f"storage/apex_certificates/{batch_id}/{args.dals_serial}.truemark.json")
    if not truemark_path.exists():
        print(f"❌ TrueMark metadata not found: {truemark_path}")
        return
    
    with open(truemark_path, 'r') as f:
        metadata = json.load(f)
    
    print(f"🚀 TRUE-MARK MINT-READY METADATA: {args.dals_serial}")
    print("=" * 60)
    print(f"Protocol: {metadata['protocol']}")
    print(f"Asset Type: {metadata['asset_type']}")
    print(f"Mint Ready: {'✅' if metadata['mint_ready'] else '❌'}")
    print()
    
    print("📋 DOCUMENT IDENTITY:")
    identity = metadata['document_identity']
    print(f"  Serial: {identity['dals_serial']}")
    print(f"  Batch: {identity['batch_id']}")
    print(f"  Position: {identity['ordinal_position']}")
    print()
    
    print("🔍 FORENSIC PROVENANCE:")
    provenance = metadata['forensic_provenance']
    print(f"  Total Layers: {provenance['total_layers']}")
    print(f"  Master Hash: {provenance['master_hash'][:32]}...")
    print(f"  Standard: {provenance['apex_standard']}")
    print()
    
    print("💎 NFT MINT PAYLOAD:")
    payload = metadata['truemark_mint_payload']
    print(f"  Name: {payload['name']}")
    print(f"  Description: {payload['description'][:60]}...")
    print(f"  External URL: {payload['external_url']}")
    print()
    
    print("💰 ROYALTY STRUCTURE:")
    royalties = metadata['royalty_structure']
    print(f"  Creator Fee: {royalties['creator_fee']/100}%")
    print(f"  Platform Fee: {royalties['platform_fee']/100}%")
    print(f"  APEX Fee: {royalties['apex_provenance_fee']/100}%")
    print()
    
    print("⛓️  BLOCKCHAIN STATUS:")
    token_id = metadata.get('blockchain_token_id')
    if token_id:
        print(f"  Token ID: {token_id}")
        print("  Status: ✅ Minted as NFT")
    else:
        print("  Token ID: Not yet minted")
        print("  Status: 🔄 Ready for TrueMark minting")
async def generate_truemark_cli(args):
    """Generate TrueMark mint-ready metadata"""
    
    # Construct file paths
    pdf_path = f"storage/apex_certificates/{args.org_id}/{args.dals_serial}.pdf"
    seal_path = f"storage/apex_certificates/{args.org_id}/{args.dals_serial}.seal.json"
    
    # Import the generator
    from generate_truemark_metadata import generate_truemark_metadata
    
    try:
        output_file = generate_truemark_metadata(
            pdf_path=pdf_path,
            apex_seal_path=seal_path,
            serial_number=args.dals_serial,
            issuer=args.issuer,
            chain=args.chain
        )
        
        print(f"\n🚀 TrueMark Integration Complete!")
        print(f"   Metadata: {output_file}")
        print(f"   Ready for: TrueMark Mint on {args.chain}")
        print(f"   Issuer: {args.issuer}")
        
    except FileNotFoundError as e:
        print(f"❌ File not found: {e}")
    except Exception as e:
        print(f"❌ Error generating metadata: {e}")

async def update_token_id_cli(args):
    """Update document with TrueMark token ID after minting"""

    # Construct file paths
    pdf_path = Path(f"storage/apex_certificates/{args.org_id}/{args.dals_serial}.pdf")
    truemark_path = Path(f"storage/apex_certificates/{args.org_id}/{args.dals_serial}.truemark.json")

    if not pdf_path.exists():
        print(f"❌ PDF not found: {pdf_path}")
        return

    if not truemark_path.exists():
        print(f"❌ TrueMark metadata not found: {truemark_path}")
        return

    try:
        # Update TrueMark metadata JSON
        with open(truemark_path, 'r') as f:
            metadata = json.load(f)

        # Handle different metadata structures
        if 'truemark' in metadata:
            # TrueMark mint metadata structure
            metadata['blockchain_token_id'] = args.token_id
            metadata['truemark']['minted_at'] = datetime.utcnow().isoformat() + "Z"
            metadata['truemark']['minted_on_chain'] = args.chain
        else:
            # APEX provenance metadata structure
            metadata['blockchain_token_id'] = args.token_id
            metadata['minted_at'] = datetime.utcnow().isoformat() + "Z"
            metadata['minted_on_chain'] = args.chain
        # For demo, we'll create a new PDF with updated footer
        updated_pdf_path = pdf_path.with_suffix('.updated.pdf')

        # Read original content and update footer
        with open(pdf_path, 'r') as f:
            content = f.read()

        # Replace the token ID placeholder
        updated_content = content.replace(
            'Blockchain Token ID: Not yet minted - Ready for TrueMark',
            f'Blockchain Token ID: {args.token_id}'
        ).replace(
            'View NFT: https://truemark.io/token/pending',
            f'View NFT: https://truemark.io/token/{args.token_id}'
        )

        with open(updated_pdf_path, 'w') as f:
            f.write(updated_content)

        print(f"✅ TrueMark Token ID Updated!")
        print(f"   Serial: {args.dals_serial}")
        print(f"   Token ID: {args.token_id}")
        print(f"   Chain: {args.chain}")
        print(f"   Updated PDF: {updated_pdf_path}")
        print(f"   View NFT: https://truemark.io/token/{args.token_id}")
        print(f"   🔗 Physical document now linked to immutable asset")

    except Exception as e:
        print(f"❌ Error updating token ID: {e}")

def main():
    parser = argparse.ArgumentParser(description="APEX Protocol Elite X CLI")
    
    subparsers = parser.add_subparsers(dest="command")
    
    # Generate batch
    gen_parser = subparsers.add_parser("generate-batch")
    gen_parser.add_argument("--batch-name", required=True)
    gen_parser.add_argument("--org-id", required=True)
    gen_parser.add_argument("--documents-file", required=True, help="JSON file with document data")
    gen_parser.add_argument("--program", default="General")
    
    # Verify batch
    ver_parser = subparsers.add_parser("verify-batch")
    ver_parser.add_argument("--batch-id", required=True)
    
    # Verify document
    doc_parser = subparsers.add_parser("verify-document")
    doc_parser.add_argument("--pdf-path", required=True)
    doc_parser.add_argument("--dals-serial", required=True)
    
    # Show TrueMark metadata
    tm_parser = subparsers.add_parser("show-truemark")
    tm_parser.add_argument("--dals-serial", required=True)
    
    # Generate TrueMark mint metadata
    mint_parser = subparsers.add_parser("generate-truemark")
    mint_parser.add_argument("--dals-serial", required=True)
    mint_parser.add_argument("--org-id", default="TEST001", help="Organization ID")
    mint_parser.add_argument("--issuer", required=True, help="Issuer organization name")
    mint_parser.add_argument("--chain", default="polygon", help="Blockchain network")
    
    # Update TrueMark token ID after minting
    token_parser = subparsers.add_parser("update-token-id")
    token_parser.add_argument("--dals-serial", required=True)
    token_parser.add_argument("--org-id", default="TEST001", help="Organization ID")
    token_parser.add_argument("--token-id", required=True, help="TrueMark token ID")
    token_parser.add_argument("--chain", default="polygon", help="Blockchain network")
    
    args = parser.parse_args()
    
    if args.command == "generate-batch":
        asyncio.run(generate_batch_cli(args))
    elif args.command == "verify-batch":
        asyncio.run(verify_batch_cli(args))
    elif args.command == "verify-document":
        asyncio.run(verify_document_cli(args))
    elif args.command == "show-truemark":
        asyncio.run(show_truemark_cli(args))
    elif args.command == "generate-truemark":
        asyncio.run(generate_truemark_cli(args))
    elif args.command == "update-token-id":
        asyncio.run(update_token_id_cli(args))
    else:
        parser.print_help()

if __name__ == "__main__":
    main()