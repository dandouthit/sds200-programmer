"""Parse and write SDS200 Favorites List .hpe files."""

from __future__ import annotations

import re
from pathlib import Path

from .models import Channel, Department, FavoriteList, System
from .utils import ParseError, backup_file, validate_path

_SECTION_RE = re.compile(r"^\[(.+)\]$")


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def parse_hpe(path: Path) -> FavoriteList:
    """Parse an .hpe file into a ``FavoriteList``.

    The parser uses a state-machine approach: section headers determine what
    object is being populated, and key=value lines fill in its attributes.
    Sections are assumed to nest by order of appearance:

    * ``[FavoriteList]`` starts the top-level list.
    * ``[System]`` starts a new system under the current list.
    * ``[Department]`` starts a new department under the current system.
    * ``[Channel]`` starts a new channel under the current department.

    Unknown keys are stored in the ``extras`` dict of the current object so that
    round-tripping preserves data even when the format is not fully understood.
    """
    if not path.is_file():
        raise FileNotFoundError(f"HPE file not found: {path}")

    text = path.read_text(encoding="utf-8-sig")  # handle optional BOM
    lines = text.splitlines()

    fav: FavoriteList | None = None
    current_system: System | None = None
    current_dept: Department | None = None
    current_channel: Channel | None = None
    # Which object are we filling right now?
    target: str | None = None

    for lineno, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue

        # --- section header ---
        m = _SECTION_RE.match(line)
        if m:
            section = m.group(1)
            if section == "FavoriteList":
                if fav is not None:
                    raise ParseError(
                        "Multiple [FavoriteList] sections not supported",
                        path=path, line=lineno,
                    )
                fav = FavoriteList(name="", file_path=path)
                target = "FavoriteList"
            elif section == "System":
                if fav is None:
                    raise ParseError(
                        "[System] before [FavoriteList]", path=path, line=lineno
                    )
                current_system = System(name="")
                fav.systems.append(current_system)
                current_dept = None
                current_channel = None
                target = "System"
            elif section == "Department":
                if current_system is None:
                    raise ParseError(
                        "[Department] before [System]", path=path, line=lineno
                    )
                current_dept = Department(name="")
                current_system.departments.append(current_dept)
                current_channel = None
                target = "Department"
            elif section == "Channel":
                if current_dept is None:
                    raise ParseError(
                        "[Channel] before [Department]", path=path, line=lineno
                    )
                current_channel = Channel(name="", frequency=0.0)
                current_dept.channels.append(current_channel)
                target = "Channel"
            else:
                # Unknown section — skip its contents gracefully.
                target = None
            continue

        # --- key=value ---
        if "=" not in line:
            continue  # tolerate stray lines

        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()

        if target == "FavoriteList" and fav is not None:
            if key.lower() == "name":
                fav.name = value
            else:
                fav.extras[key] = value
        elif target == "System" and current_system is not None:
            if key.lower() == "name":
                current_system.name = value
            elif key.lower() == "type":
                current_system.type = value
            else:
                current_system.extras[key] = value
        elif target == "Department" and current_dept is not None:
            if key.lower() == "name":
                current_dept.name = value
            else:
                current_dept.extras[key] = value
        elif target == "Channel" and current_channel is not None:
            if key.lower() == "name":
                current_channel.name = value
            elif key.lower() == "frequency":
                try:
                    current_channel.frequency = float(value)
                except ValueError:
                    raise ParseError(
                        f"Invalid frequency value: {value!r}",
                        path=path, line=lineno,
                    ) from None
            else:
                current_channel.extras[key] = value

    if fav is None:
        raise ParseError("No [FavoriteList] section found", path=path)

    return fav


# ---------------------------------------------------------------------------
# Writer
# ---------------------------------------------------------------------------

def _write_section(lines: list[str], header: str, kvs: list[tuple[str, str]]) -> None:
    """Append a section header and its key=value pairs to *lines*."""
    lines.append(f"[{header}]")
    for k, v in kvs:
        lines.append(f"{k}={v}")
    lines.append("")  # blank separator


def write_hpe(fav: FavoriteList, path: Path, sdcard_root: Path | None = None) -> None:
    """Write a ``FavoriteList`` to an .hpe file.

    If *path* already exists a ``.bak`` copy is created first.
    When *sdcard_root* is provided the write is constrained to that directory
    tree (prevents accidental path-traversal writes).
    """
    if sdcard_root is not None:
        validate_path(path, sdcard_root)

    if path.is_file():
        backup_file(path)

    lines: list[str] = []

    # --- FavoriteList header ---
    kvs: list[tuple[str, str]] = [("Name", fav.name)]
    kvs.extend(fav.extras.items())
    _write_section(lines, "FavoriteList", kvs)

    for sys in fav.systems:
        sys_kvs: list[tuple[str, str]] = [("Name", sys.name)]
        if sys.type:
            sys_kvs.append(("Type", sys.type))
        sys_kvs.extend(sys.extras.items())
        _write_section(lines, "System", sys_kvs)

        for dept in sys.departments:
            dept_kvs: list[tuple[str, str]] = [("Name", dept.name)]
            dept_kvs.extend(dept.extras.items())
            _write_section(lines, "Department", dept_kvs)

            for ch in dept.channels:
                ch_kvs: list[tuple[str, str]] = [
                    ("Name", ch.name),
                    ("Frequency", str(ch.frequency)),
                ]
                ch_kvs.extend(ch.extras.items())
                _write_section(lines, "Channel", ch_kvs)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
