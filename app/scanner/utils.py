"""Utility helpers for the SDS200 programmer."""

from __future__ import annotations

import shutil
from pathlib import Path


class ParseError(Exception):
    """Raised when an .hpe file cannot be parsed."""

    def __init__(self, message: str, path: Path | None = None, line: int | None = None) -> None:
        self.path = path
        self.line = line
        detail = ""
        if path:
            detail += f" in {path}"
        if line is not None:
            detail += f" at line {line}"
        super().__init__(f"{message}{detail}")


def backup_file(path: Path) -> Path:
    """Copy *path* to *path*.bak before overwriting.

    Returns the backup path.  Overwrites any previous .bak file.
    """
    if not path.is_file():
        raise FileNotFoundError(f"Cannot back up non-existent file: {path}")
    bak = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, bak)
    return bak


def validate_path(path: Path, allowed_root: Path) -> None:
    """Ensure *path* is inside *allowed_root*.

    Raises ValueError on path traversal attempts.
    """
    try:
        path.resolve().relative_to(allowed_root.resolve())
    except ValueError:
        raise ValueError(
            f"Path {path} is outside the allowed root {allowed_root}"
        ) from None
