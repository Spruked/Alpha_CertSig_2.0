# Axiom v1 (APEX Protocol Elite X), preserved

This folder holds the Axiom v1 source exactly as it was in the initial commit
(January 12, 2026), moved here with history intact. It is not imported by the
`axiom` engine.

What carried forward into the engine:
- Batch chain linking (`apex_protocol/batch_conductor.py`) -> `axiom/chain.py`
- Ed25519 document sealing (`apex_protocol/apex_sealer.py`) -> `axiom/crypto.py`

What stays here only:
- The e-commerce API (`api/`), CLI and demo scripts.
- `apex_sealer.BlockchainAnchor`, which in this copy returns simulated
  transactions for pipeline testing. A local version with live anchoring may
  exist outside this repository; it should be brought in as an
  `AnchorProvider` once its behaviour is established.

Committed sample outputs (text placeholder PDFs, metadata JSON, sample student
and document data) were removed from the tree and remain in git history.
