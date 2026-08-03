"""Command line entry point: ``gcode2mesh input.gcode output.stl``."""

from __future__ import annotations

import argparse
import logging
import sys

from . import __version__, convert
from .mesh import DEFAULT_RADIUS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gcode2mesh",
        description="Reconstruct a 3D mesh from G-code toolpaths.",
        epilog=(
            "G-code holds machine moves, not geometry, so the result is an "
            "approximation of the printed or machined shape — not the model the "
            "slicer started from."
        ),
    )
    parser.add_argument("input", help="input .gcode or .nc file")
    parser.add_argument("output", help="output mesh (.stl, .obj, .glb, .ply, ...)")
    parser.add_argument(
        "-r",
        "--radius",
        type=float,
        default=DEFAULT_RADIUS,
        help=(
            "half the deposited bead width, in the file's units "
            f"(default: {DEFAULT_RADIUS}, which suits a 0.4 mm nozzle)"
        ),
    )
    parser.add_argument(
        "-q", "--quiet", action="store_true", help="only report errors"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="report reconstruction detail"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    level = logging.INFO
    if args.quiet:
        level = logging.ERROR
    elif args.verbose:
        level = logging.DEBUG
    logging.basicConfig(level=level, format="%(message)s", stream=sys.stderr)

    try:
        convert(args.input, args.output, radius=args.radius)
    except FileNotFoundError as exc:
        print(f"error: no such file: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
