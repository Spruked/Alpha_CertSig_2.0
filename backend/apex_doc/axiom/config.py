"""Configuration: brand profile, certificate profile and engine settings.

Everything product-specific lives here, loaded from versioned JSON files.
Relative paths resolve against the file that declares them.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .errors import ConfigurationError, TaxonomyError
from .versions import BRAND_SCHEMA, CERTIFICATE_PROFILE_SCHEMA, CONFIG_SCHEMA


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ConfigurationError(f"Configuration file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise ConfigurationError(f"Configuration file is not valid JSON: {path} ({error})") from error


def _require_schema(data: Dict[str, Any], expected: str, path: Path) -> None:
    found = data.get("schema_version")
    if found != expected:
        raise ConfigurationError(f"{path} declares schema '{found}', expected '{expected}'.")


@dataclass(frozen=True)
class BrandProfile:
    """Everything that makes a certificate belong to a house."""

    brand_id: str
    version: str
    house_name: str
    certificate_prefix: str
    registered_mark: bool
    subtitle: str
    certificate_number_label: str
    verification_id_label: str
    officer: str
    pdf_author: str
    seal_text: List[str]
    palette: Dict[str, str]
    class_palettes: Dict[str, Dict[str, str]]
    assets: Dict[str, Optional[Path]]
    seal_knockout_dark_background: bool = False
    nft_mat_color: str = "#1B1F24"
    source_path: Optional[Path] = None

    @classmethod
    def load(cls, path: Path) -> "BrandProfile":
        data = _read_json(path)
        _require_schema(data, BRAND_SCHEMA, path)
        base = path.parent
        assets_root = (base / data.get("assets_root", ".")).resolve()
        assets: Dict[str, Optional[Path]] = {}
        for key in ("logo", "watermark_signature", "watermark_compact", "seal"):
            value = data.get("assets", {}).get(key)
            if value:
                resolved = (assets_root / value).resolve()
                if not resolved.is_file():
                    raise ConfigurationError(f"Brand asset '{key}' not found: {resolved}")
                assets[key] = resolved
            else:
                assets[key] = None
        try:
            return cls(
                brand_id=data["brand_id"],
                version=data["version"],
                house_name=data["house_name"],
                certificate_prefix=data["certificate_prefix"],
                registered_mark=bool(data.get("registered_mark", False)),
                subtitle=data["subtitle"],
                certificate_number_label=data["certificate_number_label"],
                verification_id_label=data["verification_id_label"],
                officer=data.get("officer", ""),
                pdf_author=data.get("pdf_author", "Axiom"),
                seal_text=list(data.get("seal_text", [])),
                palette=dict(data["palette"]),
                class_palettes={k: dict(v) for k, v in data.get("class_palettes", {}).items()},
                assets=assets,
                seal_knockout_dark_background=bool(data.get("assets", {}).get("seal_knockout_dark_background", False)),
                nft_mat_color=data.get("nft_mat_color", "#1B1F24"),
                source_path=path.resolve(),
            )
        except KeyError as error:
            raise ConfigurationError(f"Brand profile {path} is missing '{error.args[0]}'.") from error


@dataclass(frozen=True)
class CertificateClass:
    code: str
    name: str
    licensable: bool
    palette: str


@dataclass(frozen=True)
class FieldSpec:
    label: str
    key: str
    max_chars: Optional[int] = None
    optional: bool = False


@dataclass(frozen=True)
class CertificateProfile:
    """Taxonomy, field layout and permitted depths."""

    profile_id: str
    version: str
    classes: Dict[str, CertificateClass]
    retired_classes: Dict[str, str]
    allowed_layer_counts: List[int]
    default_layer_count: int
    default_frame_id: str
    fields: List[FieldSpec]
    source_path: Optional[Path] = None

    @classmethod
    def load(cls, path: Path) -> "CertificateProfile":
        data = _read_json(path)
        _require_schema(data, CERTIFICATE_PROFILE_SCHEMA, path)
        try:
            classes = {
                c["code"].upper(): CertificateClass(
                    code=c["code"].upper(),
                    name=c["name"],
                    licensable=bool(c.get("licensable", False)),
                    palette=c.get("palette", "knowledge"),
                )
                for c in data["classes"]
            }
            fields = [
                FieldSpec(
                    label=f["label"],
                    key=f["key"],
                    max_chars=f.get("max_chars"),
                    optional=bool(f.get("optional", False)),
                )
                for f in data["fields"]
            ]
            return cls(
                profile_id=data["profile_id"],
                version=data["version"],
                classes=classes,
                retired_classes={k.upper(): v for k, v in data.get("retired_classes", {}).items()},
                allowed_layer_counts=[int(x) for x in data["allowed_layer_counts"]],
                default_layer_count=int(data["default_layer_count"]),
                default_frame_id=data["default_frame_id"],
                fields=fields,
                source_path=path.resolve(),
            )
        except KeyError as error:
            raise ConfigurationError(f"Certificate profile {path} is missing '{error.args[0]}'.") from error

    def resolve_class(self, code: str) -> CertificateClass:
        key = str(code or "").upper().replace("-NFT", "")
        if key in self.retired_classes:
            raise TaxonomyError(f"Certificate class '{key}' is retired: {self.retired_classes[key]}")
        if key not in self.classes:
            raise TaxonomyError(
                f"Unknown certificate class '{key}'. Active classes: {', '.join(sorted(self.classes))}"
            )
        return self.classes[key]

    def resolve_layer_count(self, value: Optional[int]) -> int:
        count = int(value if value is not None else self.default_layer_count)
        if count not in self.allowed_layer_counts:
            raise ConfigurationError(
                f"Layer count {count} is not permitted by profile '{self.profile_id}'. "
                f"Allowed: {self.allowed_layer_counts}"
            )
        return count


@dataclass
class AxiomConfig:
    brand: BrandProfile
    certificate_profile: CertificateProfile
    frames_dir: Path
    output_dir: Path
    vault_dir: Path
    issuer_id: str
    signing_key_path: Optional[Path]
    content_key_path: Optional[Path]
    providers: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    classic_designs_path: Optional[Path] = None
    fonts_dir: Optional[Path] = None
    source_path: Optional[Path] = None


def load_config(path: str | Path) -> AxiomConfig:
    """Load an engine configuration file and everything it references."""
    path = Path(path).resolve()
    data = _read_json(path)
    _require_schema(data, CONFIG_SCHEMA, path)
    base = path.parent

    def resolve(value: Optional[str]) -> Optional[Path]:
        return (base / value).resolve() if value else None

    try:
        brand = BrandProfile.load(resolve(data["brand"]))
        profile = CertificateProfile.load(resolve(data["certificate_profile"]))
        paths = data["paths"]
        keys = data.get("keys", {})
        return AxiomConfig(
            brand=brand,
            certificate_profile=profile,
            frames_dir=resolve(paths["frames_dir"]),
            output_dir=resolve(paths["output_dir"]),
            vault_dir=resolve(paths["vault_dir"]),
            issuer_id=data["issuer_id"],
            signing_key_path=resolve(keys.get("signing_key")),
            content_key_path=resolve(keys.get("content_key")),
            providers=dict(data.get("providers", {})),
            classic_designs_path=resolve(paths.get("classic_designs")),
            fonts_dir=resolve(paths.get("fonts_dir")),
            source_path=path,
        )
    except KeyError as error:
        raise ConfigurationError(f"Configuration {path} is missing '{error.args[0]}'.") from error
