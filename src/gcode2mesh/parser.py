"""Parsing G-code into toolpaths.

G-code is a stream of machine instructions, not a geometry format, so there is
no mesh to read out of it — the shape has to be reconstructed from where the
machine was told to move.

Two dialects need different treatment and the difference is not declared
anywhere in the file:

* **FDM / 3D printing** moves extrude plastic, and only moves where the ``E``
  axis advances lay material down. Travel moves have to be dropped or the model
  ends up webbed together by lines that were never printed.
* **CNC / subtractive** has no ``E`` axis at all. There, every cutting move is
  meaningful and the reconstruction is a visualisation of the toolpath rather
  than of the finished part.

So the parser sniffs for a real ``E`` word first and switches strategy.
"""

from __future__ import annotations

import logging
import re
from typing import Iterator, List, Sequence

__all__ = ["parse_paths", "has_extrusion_axis"]

log = logging.getLogger(__name__)

Point = List[float]
Path = List[Point]

# A letter followed by a number: "G1", "X10.5", "E-0.8".
_WORD_RE = re.compile(r"([A-Za-z])\s*([-+]?\d*\.?\d+)")
# An E word carrying an actual number, used only for dialect detection.
_E_WORD_RE = re.compile(r"[Ee]\s*[-+]?\d*\.?\d+")

_AXES = ("X", "Y", "Z", "E")


def _strip_comment(line: str) -> str:
    """Remove ``;`` and ``(...)`` comments, returning the code part only."""
    for marker in (";", "("):
        idx = line.find(marker)
        if idx != -1:
            line = line[:idx]
    return line.strip()


def _code_lines(path: str) -> Iterator[str]:
    """Yield comment-free, non-empty lines from a G-code file."""
    with open(path, "r", errors="replace") as handle:
        for raw in handle:
            line = _strip_comment(raw.strip())
            if line:
                yield line


def has_extrusion_axis(path: str) -> bool:
    """True when the file is FDM-style, i.e. it drives an ``E`` axis.

    Detection deliberately requires ``E`` to be followed by a number on a line
    that is not a comment. A bare ``E`` shows up inside CNC header comments such
    as ``;ModelNumber=`` and ``;ActualInstep=``; treating those as extrusion
    made every CNC move look like a travel move and produced an empty mesh.
    """
    for line in _code_lines(path):
        if _E_WORD_RE.search(line):
            return True
    return False


def parse_paths(path: str) -> List[Path]:
    """Read a G-code file and return the toolpaths that put material down.

    Args:
        path: Path to a ``.gcode`` or ``.nc`` file.

    Returns:
        A list of paths, each a list of ``[x, y, z]`` points. Travel moves are
        excluded on FDM files; on CNC files every cutting move is kept.

    Raises:
        ValueError: If the file contains no usable movement commands.
    """
    fdm = has_extrusion_axis(path)
    log.debug("dialect detected: %s", "FDM (E axis)" if fdm else "CNC (no E axis)")

    paths: List[Path] = []
    current: Path = []
    pos = {"X": 0.0, "Y": 0.0, "Z": 0.0, "E": 0.0}

    for line in _code_lines(path):
        words = _WORD_RE.findall(line)
        if not words:
            continue
        values = {letter.upper(): float(number) for letter, number in words}

        g = values.get("G")
        moving = g in (0, 1, 2, 3) or (
            g is None and any(axis in values for axis in _AXES)
        )
        if not moving:
            continue

        nxt = dict(pos)
        for axis in _AXES:
            if axis in values:
                nxt[axis] = values[axis]

        if fdm:
            # Material is only deposited while E advances.
            laying_material = nxt["E"] > pos["E"]
        else:
            # G0 is a rapid positioning move; everything else cuts.
            laying_material = g in (1, 2, 3) or g is None

        if laying_material:
            if not current:
                current.append([pos["X"], pos["Y"], pos["Z"]])
            current.append([nxt["X"], nxt["Y"], nxt["Z"]])
        elif len(current) > 1:
            paths.append(current)
            current = []
        else:
            current = []

        pos = nxt

    if len(current) > 1:
        paths.append(current)

    if not paths:
        raise ValueError(f"no movement commands found in {path}")

    log.info(
        "parsed %d points across %d paths", sum(len(p) for p in paths), len(paths)
    )
    return paths


def path_bounds(paths: Sequence[Path]) -> tuple[list[float], list[float]]:
    """Return ``(min_xyz, max_xyz)`` across every point in ``paths``."""
    lo = [min(p[i] for path in paths for p in path) for i in range(3)]
    hi = [max(p[i] for path in paths for p in path) for i in range(3)]
    return lo, hi
