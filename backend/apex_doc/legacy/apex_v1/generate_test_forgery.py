# generate_test_forgery.py
"""
APEX Adversarial Test Suite
Creates tampered documents to test Shepherd detection capabilities
"""

import json
from pathlib import Path
from shutil import copy2

def create_pixel_shift_forgery(original_path: Path, output_path: Path):
    """TS-01: Pixel-shift forgery - modify serial number slightly"""
    print(f"⚠️ Creating TS-01 Pixel-Shift forgery from: {original_path}")

    # Read original
    with open(original_path, 'r') as f:
        content = f.read()

    # Modify serial number (simulate 0.05mm shift by changing a digit)
    modified_content = content.replace('APX-C4B3B579-001-002-TES', 'APX-C4B3B579-002-002-TES')

    # Write tampered version
    with open(output_path, 'w') as f:
        f.write(modified_content)

    print(f"❌ Forgery created: {output_path}")

def create_ghost_layer_forgery(original_path: Path, output_path: Path):
    """TS-02: Ghost layer forgery - add white-out box over text"""
    print(f"⚠️ Creating TS-02 Ghost-Layer forgery from: {original_path}")

    # Read original
    with open(original_path, 'r') as f:
        content = f.read()

    # Simulate white-out by replacing text
    modified_content = content
    name_line = content.find("Name: ")
    if name_line != -1:
        end_line = content.find("\n", name_line)
        if end_line != -1:
            original_name = content[name_line:end_line]
            modified_content = content.replace(original_name, "Name: [REDACTED]")

    # Write tampered version
    with open(output_path, 'w') as f:
        f.write(modified_content)

    print(f"❌ Forgery created: {output_path}")

def create_seal_swap_forgery(original_path: Path, output_path: Path, seal_path: Path):
    """TS-03: Seal swap forgery - modify seal metadata"""
    print(f"⚠️ Creating TS-03 Seal-Swap forgery from: {original_path}")

    # Copy PDF
    copy2(original_path, output_path)

    # Modify seal file to have wrong signature
    if seal_path.exists():
        with open(seal_path, 'r') as f:
            seal_data = json.load(f)

        # Tamper with signature
        seal_data['signature_hex'] = '0' * len(seal_data['signature_hex'])

        tampered_seal_path = output_path.with_suffix('.seal.json')
        with open(tampered_seal_path, 'w') as f:
            json.dump(seal_data, f)

    print(f"❌ Forgery created: {output_path}")

def create_metadata_mimic_forgery(original_path: Path, output_path: Path, seal_path: Path):
    """TS-04: Metadata mimic forgery - fake signature in metadata"""
    print(f"⚠️ Creating TS-04 Metadata-Mimic forgery from: {original_path}")

    # Copy PDF
    copy2(original_path, output_path)

    # Create fake seal file
    fake_seal = {
        "origin": "Axiom Protocol Elite X (APEX)",
        "cert_id": "FAKE-SERIAL-123",
        "signature_hex": "fake_signature_" + "0" * 100,
        "standard": "GOAT-GOLD-2026",
        "doc_hash": "fake_hash_" + "0" * 32
    }

    tampered_seal_path = output_path.with_suffix('.seal.json')
    with open(tampered_seal_path, 'w') as f:
        json.dump(fake_seal, f)

    print(f"❌ Forgery created: {output_path}")

def generate_test_suite():
    """Generate all four test forgeries"""

    # Find a valid document to tamper with
    test_docs = list(Path("storage/apex_certificates/TEST001").glob("*.pdf"))
    if not test_docs:
        print("❌ No test documents found. Generate a batch first.")
        return

    original_pdf = test_docs[0]
    original_seal = original_pdf.with_suffix('.seal.json')

    print("🔬 Generating APEX Adversarial Test Suite...")
    print("=" * 50)

    # TS-01: Pixel Shift
    ts01_path = Path("test_forgery_TS01.pdf")
    create_pixel_shift_forgery(original_pdf, ts01_path)

    # TS-02: Ghost Layer
    ts02_path = Path("test_forgery_TS02.pdf")
    create_ghost_layer_forgery(original_pdf, ts02_path)

    # TS-03: Seal Swap
    ts03_path = Path("test_forgery_TS03.pdf")
    create_seal_swap_forgery(original_pdf, ts03_path, original_seal)

    # TS-04: Metadata Mimic
    ts04_path = Path("test_forgery_TS04.pdf")
    create_metadata_mimic_forgery(original_pdf, ts04_path, original_seal)

    print("\n" + "=" * 50)
    print("🎯 Test Suite Generated!")
    print("Run: python apex_cli.py verify-document --pdf-path test_forgery_TS01.pdf --dals-serial [serial]")
    print("Expected: Shepherd detects breaches in Layers 4, 8, 5, and 11 respectively")

if __name__ == "__main__":
    generate_test_suite()