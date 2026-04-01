"""SDS200 Favorites List programmer — CLI interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from scanner.favorites import parse_hpe, write_hpe
from scanner.models import FavoriteList
from scanner.sdcard import find_sdcard, get_favorites_dir, list_hpe_files


def _resolve_sdcard(args: argparse.Namespace) -> Path:
    """Return the SD card root from --sdcard or auto-detection."""
    if args.sdcard:
        root = Path(args.sdcard)
        if not root.is_dir():
            sys.exit(f"Error: {root} is not a directory")
        return root
    root = find_sdcard()
    if root is None:
        sys.exit(
            "Error: SDS200 SD card not found. "
            "Mount the card or use --sdcard <path>."
        )
    return root


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

def cmd_list(args: argparse.Namespace) -> None:
    """List all Favorites Lists on the SD card."""
    root = _resolve_sdcard(args)
    fav_dir = get_favorites_dir(root)
    files = list_hpe_files(fav_dir)
    if not files:
        print("No .hpe files found.")
        return
    for f in files:
        try:
            fav = parse_hpe(f)
            systems = len(fav.systems)
            print(f"  {fav.name:<30} ({systems} system{'s' if systems != 1 else ''})  [{f.name}]")
        except Exception as exc:
            print(f"  [error] {f.name}: {exc}")


def cmd_show(args: argparse.Namespace) -> None:
    """Parse and display a Favorites List."""
    root = _resolve_sdcard(args)
    fav_dir = get_favorites_dir(root)
    target = args.name
    # Match by filename (with or without .hpe) or by list name.
    hpe_path = fav_dir / (target if target.endswith(".hpe") else target + ".hpe")
    if not hpe_path.is_file():
        # Try matching by FavoriteList name inside the files.
        for f in list_hpe_files(fav_dir):
            try:
                fav = parse_hpe(f)
                if fav.name.lower() == target.lower():
                    hpe_path = f
                    break
            except Exception:
                continue
        else:
            sys.exit(f"Error: No Favorites List matching '{target}' found.")

    fav = parse_hpe(hpe_path)
    _print_tree(fav)


def _print_tree(fav: FavoriteList) -> None:
    """Pretty-print a FavoriteList hierarchy."""
    print(f"Favorites List: {fav.name}")
    if fav.extras:
        for k, v in fav.extras.items():
            print(f"  {k}: {v}")
    for sys in fav.systems:
        stype = f" ({sys.type})" if sys.type else ""
        print(f"  System: {sys.name}{stype}")
        for dept in sys.departments:
            print(f"    Department: {dept.name}")
            for ch in dept.channels:
                print(f"      Channel: {ch.name}  {ch.frequency} MHz")


def cmd_create(args: argparse.Namespace) -> None:
    """Create a new empty Favorites List."""
    root = _resolve_sdcard(args)
    fav_dir = get_favorites_dir(root)
    name = args.name
    filename = name.replace(" ", "_") + ".hpe"
    hpe_path = fav_dir / filename
    if hpe_path.exists():
        sys.exit(f"Error: {hpe_path} already exists.")
    fav = FavoriteList(name=name, file_path=hpe_path)
    write_hpe(fav, hpe_path, sdcard_root=root)
    print(f"Created: {hpe_path}")


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="sds200",
        description="SDS200 Favorites List programmer (Linux)",
    )
    parser.add_argument(
        "--sdcard", metavar="PATH",
        help="Path to SD card root (auto-detected if omitted)",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list", help="List Favorites Lists on the SD card")

    show_p = sub.add_parser("show", help="Display a Favorites List")
    show_p.add_argument("name", help="List name or .hpe filename")

    create_p = sub.add_parser("create", help="Create an empty Favorites List")
    create_p.add_argument("name", help="Name for the new list")

    return parser


def main() -> None:
    """Entry point."""
    parser = build_parser()
    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        sys.exit(1)
    commands = {
        "list": cmd_list,
        "show": cmd_show,
        "create": cmd_create,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
