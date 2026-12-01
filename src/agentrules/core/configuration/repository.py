"""Persistence adapters for CLI configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from agentrules.core.utils.file_creation.atomic_write import atomic_write_text

from .constants import CONFIG_FILE
from .models import CLIConfig
from .serde import config_from_dict, config_to_dict

try:  # Python 3.11+
    import tomllib as tomli  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover - fallback for older interpreters
    import tomli  # type: ignore[no-redef]
import tomli_w


class ConfigRepository(Protocol):
    """Abstraction for loading and persisting CLI configuration."""

    def load(self) -> CLIConfig:
        ...

    def save(self, config: CLIConfig) -> None:
        ...


class TomlConfigRepository(ConfigRepository):
    """Stores configuration in a TOML file."""

    def __init__(self, path: Path = CONFIG_FILE) -> None:
        self._path = path

    def load(self) -> CLIConfig:
        if not self._path.exists():
            return CLIConfig()
        with self._path.open("rb") as fh:
            payload = tomli.load(fh)
        return config_from_dict(payload)

    def save(self, config: CLIConfig) -> None:
        # Follow the same path as load when settings are managed through a symlink.
        atomic_write_text(self._path.resolve(), tomli_w.dumps(config_to_dict(config)))

