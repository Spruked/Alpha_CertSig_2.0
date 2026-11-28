"""Axiom: product-agnostic forensic certificate engine.

Axiom renders, signs, seals and records forensic certificates. It does not
know which product is calling it: branding, certificate profiles, paths and
every external dependency (timestamp, anchor, registry, vault, governance,
keys) are supplied through configuration and provider interfaces.
"""

from .versions import ENGINE_VERSION, RENDERER_VERSION
from .core import AxiomEngine, IssueMode
from .config import AxiomConfig, BrandProfile, CertificateProfile, load_config

__all__ = [
    "ENGINE_VERSION",
    "RENDERER_VERSION",
    "AxiomEngine",
    "IssueMode",
    "AxiomConfig",
    "BrandProfile",
    "CertificateProfile",
    "load_config",
]
