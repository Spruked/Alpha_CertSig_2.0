# apex_protocol/batch_conductor.py
"""
APEX Batch Conductor
Creates cryptographically-linked document sets with mechanical numbering simulation
"""

import hashlib
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime
import random

@dataclass
class BatchAnchor:
    """Root of a document set - cryptographically secures entire batch"""
    batch_id: str
    batch_name: str
    total_documents: int
    created_at: str
    anchor_hash: str
    organization_id: str
    metadata: Dict[str, Any]

@dataclass
class ChainedDocument:
    """Single document with cryptographic link to batch"""
    serial_number: str
    batch_id: str
    ordinal: int
    previous_doc_hash: str
    document_hash: str
    chain_link: str  # Hash of [previous_hash + current_hash + ordinal]
    physical_variance: Dict[str, float]  # Mechanical numbering artifacts
    timestamp: str

class APEXBatchConductor:
    """
    APEX Intelligent Serialization Engine
    Creates documents where #1 through #N are mathematically inseparable
    """
    
    def __init__(self, storage_path: Path = Path("storage/apex_batches")):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Mechanical numbering machine parameters
        self.ink_spread_curve = {
            'low': (0.85, 1.0),    # Early numbers have tight ink
            'mid': (0.95, 1.15),   # Mid-batch has normal spread
            'high': (1.1, 1.4)     # High numbers have worn stamp bleed
        }
    
    def create_batch(self, batch_name: str, total_docs: int, 
                    organization_id: str, metadata: Dict[str, Any]) -> BatchAnchor:
        """
        Create new cryptographically secured batch
        Returns batch anchor for document generation
        
        Example:
            batch = conductor.create_batch("Harvard2026-CS", 100, "HVD001", {
                "program": "Computer Science",
                "graduation_year": 2026
            })
        """
        
        # Generate batch ID from name + timestamp + organization
        timestamp = datetime.now().isoformat()
        raw_id = f"{batch_name}{total_docs}{timestamp}{organization_id}"
        batch_id = f"APX-{hashlib.sha256(raw_id.encode()).hexdigest()[:8].upper()}"
        
        # Create anchor hash (root of trust)
        anchor_data = {
            "batch_id": batch_id,
            "batch_name": batch_name,
            "total_documents": total_docs,
            "organization_id": organization_id,
            "metadata": metadata,
            "created_at": timestamp
        }
        
        anchor_hash = hashlib.sha256(json.dumps(anchor_data, sort_keys=True).encode()).hexdigest()
        
        anchor = BatchAnchor(
            batch_id=batch_id,
            batch_name=batch_name,
            total_documents=total_docs,
            created_at=timestamp,
            anchor_hash=anchor_hash,
            organization_id=organization_id,
            metadata=metadata
        )
        
        # Store anchor
        self._store_anchor(anchor)
        
        print(f"[BATCH CONDUCTOR] Created batch {batch_id} with {total_docs} documents")
        return anchor
    
    def mint_document(self, batch_anchor: BatchAnchor, ordinal: int, 
                     document_data: Dict[str, Any]) -> ChainedDocument:
        """
        Mint individual document with cryptographic chain linking
        
        Args:
            batch_anchor: The batch anchor from create_batch
            ordinal: Position in sequence (1 to N)
            document_data: Certificate-specific data (name, wallet, etc.)
        """
        
        if ordinal < 1 or ordinal > batch_anchor.total_documents:
            raise ValueError(f"Ordinal {ordinal} out of range for batch")
        
        # Create document hash from data
        doc_content = f"{batch_anchor.batch_id}{ordinal}{json.dumps(document_data, sort_keys=True)}"
        document_hash = hashlib.sha256(doc_content.encode()).hexdigest()
        
        # Get previous document's hash (if ordinal > 1)
        if ordinal == 1:
            previous_hash = "GENESIS-" + batch_anchor.anchor_hash[:16]
        else:
            prev_doc = self._load_document(batch_anchor.batch_id, ordinal - 1)
            previous_hash = prev_doc.document_hash if prev_doc else "MISSING_CHAIN"
        
        # Create chain link (Layer 10 cryptography)
        chain_data = f"{previous_hash}{document_hash}{ordinal}"
        chain_link = hashlib.sha256(chain_data.encode()).hexdigest()
        
        # Simulate mechanical numbering artifacts
        physical_variance = self._simulate_mechanical_stamp(ordinal, batch_anchor.total_documents)
        
        # Build DALS serial with batch encoding
        # Format: APX-[BATCH]-[ORDINAL]/[TOTAL]-[ORG]
        # Example: APX-HVD2026-CS-084/100-HVD
        serial_parts = [
            "APX",
            batch_anchor.batch_id.split('-')[1],  # Short batch code
            f"{ordinal:03d}",
            f"{batch_anchor.total_documents:03d}",
            batch_anchor.organization_id[:3].upper()
        ]
        dals_serial = "-".join(serial_parts)
        
        doc = ChainedDocument(
            serial_number=dals_serial,
            batch_id=batch_anchor.batch_id,
            ordinal=ordinal,
            previous_doc_hash=previous_hash,
            document_hash=document_hash,
            chain_link=chain_link,
            physical_variance=physical_variance,
            timestamp=datetime.now().isoformat()
        )
        
        # Add DALS serial to document data
        document_data['dals_serial'] = dals_serial
        
        # Store document
        self._store_document(doc)
        
        print(f"[BATCH CONDUCTOR] Minted document {ordinal}/{batch_anchor.total_documents}: {dals_serial}")
        
        return doc
    
    def _simulate_mechanical_stamp(self, ordinal: int, total: int) -> Dict[str, float]:
        """
        Simulate real mechanical numbering machine artifacts
        Returns physical variance parameters for Layer 4/5
        """
        
        # Determine ink spread based on position in batch
        if ordinal <= total * 0.3:
            spread_range = self.ink_spread_curve['low']
        elif ordinal >= total * 0.7:
            spread_range = self.ink_spread_curve['high']
        else:
            spread_range = self.ink_spread_curve['mid']
        
        # Physical stamping artifacts
        return {
            "ink_spread_factor": random.uniform(*spread_range),
            "stamp_pressure_variation": random.uniform(-0.5, 0.5),  # Affects emboss depth
            "character_baseline_drift": random.uniform(-0.03, 0.03),  # Mechanical misalignment
            "digit_wear_score": ordinal / total,  # Digits wear down over batch
            "temperature_effect": random.uniform(0.98, 1.02)  # Heat expands metal stamp
        }
    
    def verify_batch_integrity(self, batch_id: str) -> Dict[str, Any]:
        """
        Verify entire batch chain is unbroken
        Returns tamper evidence if any document altered
        """
        
        anchor = self._load_anchor(batch_id)
        if not anchor:
            return {"valid": False, "error": "Batch anchor not found"}
        
        # Load all documents in batch
        documents = []
        for ordinal in range(1, anchor.total_documents + 1):
            doc = self._load_document(batch_id, ordinal)
            if not doc:
                return {
                    "valid": False,
                    "error": f"Document {ordinal} missing from batch",
                    "integrity_breach": True
                }
            documents.append(doc)
        
        # Verify chain links
        breaches = []
        for i, doc in enumerate(documents):
            expected_previous = "GENESIS-" + anchor.anchor_hash[:16] if i == 0 else documents[i-1].document_hash
            
            if doc.previous_doc_hash != expected_previous:
                breaches.append({
                    "ordinal": doc.ordinal,
                    "expected_previous": expected_previous[:16] + "...",
                    "actual_previous": doc.previous_doc_hash[:16] + "...",
                    "severity": "CRITICAL"
                })
            
            # Verify chain link calculation
            chain_data = f"{doc.previous_doc_hash}{doc.document_hash}{doc.ordinal}"
            expected_link = hashlib.sha256(chain_data.encode()).hexdigest()
            
            if doc.chain_link != expected_link:
                breaches.append({
                    "ordinal": doc.ordinal,
                    "issue": "Chain link tampered",
                    "severity": "MODERATE"
                })
        
        return {
            "valid": len(breaches) == 0,
            "batch_id": batch_id,
            "total_documents": len(documents),
            "integrity_breaches": breaches,
            "verification_score": (len(documents) - len(breaches)) / len(documents)
        }
    
    def get_sequential_set(self, batch_id: str) -> List[ChainedDocument]:
        """Load entire batch in order"""
        
        anchor = self._load_anchor(batch_id)
        if not anchor:
            return []
        
        documents = []
        for ordinal in range(1, anchor.total_documents + 1):
            doc = self._load_document(batch_id, ordinal)
            if doc:
                documents.append(doc)
        
        return documents
    
    # Storage helpers
    def _store_anchor(self, anchor: BatchAnchor):
        path = self.storage_path / f"{anchor.batch_id}.anchor.json"
        with open(path, 'w') as f:
            json.dump(asdict(anchor), f, indent=2)
    
    def _load_anchor(self, batch_id: str) -> Optional[BatchAnchor]:
        path = self.storage_path / f"{batch_id}.anchor.json"
        if path.exists():
            with open(path, 'r') as f:
                data = json.load(f)
            return BatchAnchor(**data)
        return None
    
    def _store_document(self, doc: ChainedDocument):
        path = self.storage_path / f"{doc.batch_id}.{doc.ordinal:03d}.json"
        with open(path, 'w') as f:
            json.dump(asdict(doc), f, indent=2)
    
    def _load_document(self, batch_id: str, ordinal: int) -> Optional[ChainedDocument]:
        path = self.storage_path / f"{batch_id}.{ordinal:03d}.json"
        if path.exists():
            with open(path, 'r') as f:
                data = json.load(f)
            return ChainedDocument(**data)
        return None