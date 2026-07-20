"""
thrift_arb/state.py

Minimal JSON-file persistence with atomic writes. Not a class per
resource; one StateStore per file. Fresh minimal implementation
informed by the trading bot's `src/core/state_manager.py` pattern;
not an import (the trading bot's version is 1200 lines of
trading-domain state, none of which applies here).
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


class StateStore:
    """One JSON file, treated as a dict. Atomic write on save()."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._data: dict[str, Any] = {}
        self._loaded = False

    def _load(self) -> None:
        if self._path.exists():
            with self._path.open() as f:
                self._data = json.load(f)
        else:
            self._data = {}
        self._loaded = True

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            self._load()

    def get(self, key: str, default: Any = None) -> Any:
        self._ensure_loaded()
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._ensure_loaded()
        self._data[key] = value
        self._save()

    def update(self, updates: dict[str, Any]) -> None:
        self._ensure_loaded()
        self._data.update(updates)
        self._save()

    def delete(self, key: str) -> None:
        self._ensure_loaded()
        if key in self._data:
            del self._data[key]
            self._save()

    def as_dict(self) -> dict[str, Any]:
        self._ensure_loaded()
        return dict(self._data)

    def _save(self) -> None:
        """Atomic write: temp file + rename. Prevents corruption on crash."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w", dir=self._path.parent, delete=False, suffix=".tmp"
        ) as tmp:
            json.dump(self._data, tmp, indent=2, sort_keys=True, default=str)
            tmp_path = tmp.name
        os.replace(tmp_path, self._path)
