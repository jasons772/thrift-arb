"""
thrift_arb/config.py

JSON-file config loader with a small get()-with-default helper.
Fresh minimal implementation informed by the trading bot's
`src/core/config_manager.py` pattern; not an import.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "config.json"


class Config:
    def __init__(self, path: Path = CONFIG_FILE) -> None:
        self._path = path
        self._data: dict[str, Any] = {}
        self._loaded = False

    def load(self) -> None:
        if self._path.exists():
            with self._path.open() as f:
                self._data = json.load(f)
        else:
            self._data = {}
        self._loaded = True

    def get(self, key: str, default: Any = None) -> Any:
        """Dot-notation lookup: get('scanner.cadence_hours', 4)."""
        if not self._loaded:
            self.load()
        cur: Any = self._data
        for part in key.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def as_dict(self) -> dict[str, Any]:
        if not self._loaded:
            self.load()
        return dict(self._data)
