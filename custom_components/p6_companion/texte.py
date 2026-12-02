"""Display texts by key.

The neutral defaults ship in data/texte.yaml. <config>/p6_companion/texte.yaml may override any key; it is
written by the integration only when the userscript uploads a file (the old one is kept as .sik). Texts may contain {placeholders} that the caller fills in.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

_LOGGER = logging.getLogger(__name__)

DEFAULT_FILE = Path(__file__).parent / "data" / "texte.yaml"
USER_FILE = "texte.yaml"


def _flat(d: Any, prefix: str = "") -> dict[str, str]:
    """{"a": {"b": "x"}} -> {"a.b": "x"} (keys may also be written with dots directly)."""
    out: dict[str, str] = {}
    if not isinstance(d, dict):
        return out
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flat(v, key + "."))
        elif v is not None and k != "version":
            out[key] = str(v)
    return out


def _read(path: Path) -> dict[str, str]:
    try:
        with path.open(encoding="utf-8") as fh:
            return _flat(yaml.safe_load(fh) or {})
    except FileNotFoundError:
        return {}
    except (OSError, yaml.YAMLError) as err:
        _LOGGER.error("Datei %s konnte nicht gelesen werden: %s", path, err)
        return {}


# read once when the module is imported (Home Assistant imports integrations in an executor)
DEFAULTS = _read(DEFAULT_FILE)


class Texte:
    """Merged texts: defaults, then the user's file."""

    def __init__(self, defaults: dict[str, str] | None = None, user: dict[str, str] | None = None) -> None:
        self.defaults = dict(defaults or {})
        self.user = {k: v for k, v in (user or {}).items() if k in self.defaults}
        self.unknown = sorted(k for k in (user or {}) if k not in self.defaults)

    @classmethod
    def load(cls, user_dir: Path | None) -> Texte:
        """Blocking I/O: read the defaults and the user's file."""
        texte = cls(DEFAULTS, _read(user_dir / USER_FILE) if user_dir else {})
        if texte.unknown:
            _LOGGER.warning("Unbekannte Schlüssel in %s: %s", USER_FILE, ", ".join(texte.unknown))
        return texte

    def __call__(self, key: str, **kw: Any) -> str:
        text = self.user.get(key, self.defaults.get(key, key))
        if not kw:
            return text
        try:
            return text.format(**kw)
        except (KeyError, IndexError, ValueError) as err:
            _LOGGER.warning("Text %s: Platzhalter passt nicht (%s)", key, err)
            return self.defaults.get(key, key).format(**kw)

    def overridden(self, key: str) -> bool:
        return key in self.user

    def all(self) -> dict[str, str]:
        return {**self.defaults, **self.user}
