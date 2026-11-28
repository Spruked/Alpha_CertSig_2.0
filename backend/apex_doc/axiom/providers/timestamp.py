"""Timestamp providers.

ISSTimestampProvider uses the existing ISS module (no reimplementation); point
it at the folder that contains the `iss_module` package. SystemClockProvider
is the offline fallback and labels itself as an unverified local clock.
"""

from __future__ import annotations

import importlib
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from ..errors import ConfigurationError


class SystemClockProvider:
    provider_id = "system-clock"

    def __init__(self, clock_id: Optional[str] = None):
        self.clock_id = clock_id or f"system:{socket.gethostname()}"

    def now(self) -> Dict[str, Any]:
        ns = time.time_ns()
        utc = datetime.fromtimestamp(ns / 1e9, timezone.utc)
        return {
            "source": "system-clock",
            "clock_id": self.clock_id,
            "utc_iso": utc.isoformat(),
            "time_ns": ns,
            "display_label": "UTC CLOCK",
            "display_value": utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "display_ns_label": "UNIX_TIME_NS",
            "provenance": "Local system clock; not independently synchronized or verified.",
            "uncertainty_ns": None,
        }


class ISSTimestampProvider:
    provider_id = "iss"

    def __init__(self, iss_module_path: str | Path, clock_id: str = "ISS-SYSTEM-CLOCK-01"):
        root = Path(iss_module_path).resolve()
        if not (root / "iss_module").is_dir():
            raise ConfigurationError(f"No iss_module package under {root}")
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        try:
            self._utils = importlib.import_module("iss_module.core.utils")
        except Exception as error:
            raise ConfigurationError(f"ISS module could not be loaded from {root}: {error}") from error
        self.clock_id = clock_id

    def now(self) -> Dict[str, Any]:
        envelope = self._utils.canonical_timestamp(clock_id=self.clock_id, source="ISS")
        timecodes = self._utils.current_timecodes()
        iss_ns = envelope["iss_time_ns"]
        return {
            "source": "ISS",
            "clock_id": self.clock_id,
            "utc_iso": timecodes["iso_timestamp"],
            "time_ns": iss_ns,
            "display_label": "ISS SCALE",
            "display_value": self._utils.format_iss_time(iss_ns, precision="milliseconds"),
            "display_ns_label": "ISS_TIME_NS",
            "provenance": "ISS canonical timestamp from the local system clock (clock provenance recorded).",
            "uncertainty_ns": envelope.get("uncertainty_ns"),
            "iss_envelope": envelope,
            "julian_date": timecodes.get("julian_date"),
        }


def build_timestamp_provider(settings: Dict[str, Any], base_dir: Path):
    kind = (settings or {}).get("type", "system")
    if kind == "system":
        return SystemClockProvider(settings.get("clock_id") if settings else None)
    if kind == "iss":
        path = settings.get("iss_module_path")
        if not path:
            raise ConfigurationError("ISS timestamp provider needs 'iss_module_path'.")
        return ISSTimestampProvider((base_dir / path), settings.get("clock_id", "ISS-SYSTEM-CLOCK-01"))
    raise ConfigurationError(f"Unknown timestamp provider type '{kind}'.")
