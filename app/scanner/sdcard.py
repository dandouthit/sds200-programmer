"""SD card detection and path helpers for the SDS200."""

from __future__ import annotations

from pathlib import Path


# Directories expected at the root of an SDS200 SD card.
_REQUIRED_DIRS = ("FavoriteLists", "DB")

# Common Linux mount roots to search.
_MOUNT_ROOTS = (
    Path("/media"),
    Path("/mnt"),
    Path("/run/media"),
)


def _is_sds200_root(path: Path) -> bool:
    """Return True if *path* looks like an SDS200 SD card root."""
    return all((path / d).is_dir() for d in _REQUIRED_DIRS)


def find_sdcard() -> Path | None:
    """Scan common mount points for an SDS200 SD card.

    Checks each mount root and one level of subdirectories (to cover
    user-specific mounts like ``/run/media/$USER/SDCARD``).

    Returns the SD card root path, or ``None`` if none is found.
    """
    for root in _MOUNT_ROOTS:
        if not root.is_dir():
            continue
        # Check the root itself (unlikely but cheap).
        if _is_sds200_root(root):
            return root
        # Check one level of subdirectories.
        for child in root.iterdir():
            if not child.is_dir():
                continue
            if _is_sds200_root(child):
                return child
            # Two levels deep for /run/media/<user>/<volume>.
            for grandchild in child.iterdir():
                if grandchild.is_dir() and _is_sds200_root(grandchild):
                    return grandchild
    return None


def get_favorites_dir(sdcard_root: Path) -> Path:
    """Return the FavoriteLists directory on the SD card.

    Raises FileNotFoundError if the directory does not exist.
    """
    fav = sdcard_root / "FavoriteLists"
    if not fav.is_dir():
        raise FileNotFoundError(f"FavoriteLists directory not found at {fav}")
    return fav


def list_hpe_files(favorites_dir: Path) -> list[Path]:
    """Return sorted list of .hpe files in *favorites_dir*."""
    return sorted(favorites_dir.glob("*.hpe"))
