"""Data models for SDS200 scanner programming."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Channel:
    """A single scannable channel (frequency or talkgroup)."""

    name: str
    frequency: float
    extras: dict[str, str] = field(default_factory=dict)


@dataclass
class Department:
    """A department grouping related channels."""

    name: str
    channels: list[Channel] = field(default_factory=list)
    extras: dict[str, str] = field(default_factory=dict)


@dataclass
class System:
    """A radio system containing departments."""

    name: str
    type: str = ""
    departments: list[Department] = field(default_factory=list)
    extras: dict[str, str] = field(default_factory=dict)


@dataclass
class FavoriteList:
    """A Favorites List stored as an .hpe file on the SD card."""

    name: str
    systems: list[System] = field(default_factory=list)
    file_path: Path | None = None
    extras: dict[str, str] = field(default_factory=dict)
