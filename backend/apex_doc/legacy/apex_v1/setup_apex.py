# setup_apex.py
"""
APEX Protocol Elite X - Setup Script
Creates complete directory structure and installs dependencies
"""

import os
import subprocess
from pathlib import Path
import sys
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

def setup_apex_environment():
    """Complete APEX environment setup"""
    
    print("🚀 Setting up Axiom Protocol Elite X...")
    
    # Create directory structure
    directories = [
        "apex_protocol/layers",
        "apex_protocol/verification",
        "apex_protocol/renderer",
        "workers/apex_worker/job",
        "workers/apex_worker/logic",
        "workers/apex_worker/location",
        "workers/apex_worker/vault",
        "workers/apex_worker/trace",
        "storage/templates",
        "storage/apex_certificates",
        "storage/apex_batches",
        "storage/gold_standards",
        "api"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    # Install dependencies
    dependencies = [
        "cryptography",
        "pynacl",
        "python-dotenv",
        "reportlab",
        "Pillow",
        "qrcode",
        "PyMuPDF",
        "opencv-python",
        "numpy",
        "fastapi",
        "uvicorn",
        "pydantic",
        "sqlalchemy",
        "bcrypt",
        "python-jose[cryptography]",
        "passlib[bcrypt]",
        "python-multipart",
        "stripe",
        "emails",
        "jinja2"
    ]
    
    print("Installing Python dependencies...")
    for dep in dependencies:
        subprocess.run([sys.executable, "-m", "pip", "install", dep])
    
    # Create .env file
    env_content = """# APEX Protocol Configuration
APEX_STORAGE_PATH=storage/apex_certificates
APEX_TEMPLATE_PATH=storage/templates
APEX_BATCH_STORAGE=storage/apex_batches
APEX_GOLD_STANDARD_STORAGE=storage/gold_standards

# Blockchain Configuration
POLYGON_RPC_URL=https://polygon-rpc.com
APEX_CONTRACT_ADDRESS=0x...

# Database
DATABASE_URL=postgresql://user:pass@localhost/goat_apex
"""
    
    with open(".env", "w") as f:
        f.write(env_content)
    
    # Generate APEX Private Key
    print("Generating APEX cryptographic keypair...")
    private_key = ed25519.Ed25519PrivateKey.generate()
    pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    with open("apex_private_key.pem", "wb") as f:
        f.write(pem)
    
    # Update .env with key path
    with open(".env", "a") as f:
        f.write("\nAPEX_PRIVATE_KEY_PATH=apex_private_key.pem\n")
    
    print("✅ APEX Protocol Elite X setup complete!")
    print("\nNext steps:")
    print("1. Configure .env with your credentials")
    print("2. Run: python apex_cli.py --help")
    print("3. Start API: uvicorn api.main:app --reload")

if __name__ == "__main__":
    setup_apex_environment()