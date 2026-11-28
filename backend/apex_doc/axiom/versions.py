"""Version identifiers recorded in every certificate record.

Bump RENDERER_VERSION whenever a change could alter rendered output, so a
certificate can always be reproduced with the renderer that made it.
"""

ENGINE_VERSION = "1.0.0"
RENDERER_VERSION = "2.2.0"  # forge v2.0 lineage; 2.1 deterministic + brand-configurable; 2.2 Classic designs + marketplace image

CONFIG_SCHEMA = "axiom.config/1"
BRAND_SCHEMA = "axiom.brand/1"
CERTIFICATE_PROFILE_SCHEMA = "axiom.certificate_profile/1"
RECORD_SCHEMA = "axiom.record/1"
MANIFEST_SCHEMA = "axiom.manifest/1"
VAULT_EVENT_SCHEMA = "axiom.vault_event/1"
CLASSIC_SCHEMA = "axiom.classic_certificate/1"
CLASSIC_DESIGNS_SCHEMA = "axiom.classic_designs/1"
