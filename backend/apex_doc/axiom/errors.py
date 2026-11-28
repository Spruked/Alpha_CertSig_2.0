"""Axiom error types. Authoritative issuance fails closed on all of them."""


class AxiomError(Exception):
    """Base class for Axiom errors."""


class ConfigurationError(AxiomError):
    """Configuration, profile or asset problem."""


class TaxonomyError(AxiomError):
    """Unknown or retired certificate class."""


class AuthorizationError(AxiomError):
    """Governance refused or authorization is missing."""


class KeyAuthorityError(AxiomError):
    """Signing or content keys are missing or unusable."""


class ProviderError(AxiomError):
    """A provider returned an invalid or unverifiable result."""


class VaultIntegrityError(AxiomError):
    """The vault audit chain is malformed or broken."""
