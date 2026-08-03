"""Reconstruct a 3D mesh from G-code toolpaths.

G-code describes machine movement, not geometry, so there is no model inside the
file to extract — the shape has to be inferred from where the machine was told
to go. This package parses the moves, keeps the ones that put material down, and
sweeps a bead along them to approximate the printed or machined part.

    from gcode2mesh import convert
    convert("benchy.gcode", "benchy.stl")

Or from a shell::

    gcode2mesh benchy.gcode benchy.stl --radius 0.2

Output format follows the extension: ``.stl``, ``.obj``, ``.glb``, ``.ply`` and
anything else :mod:`trimesh` can export.

Built by `MiConvert <https://miconvert.com/en/gcode-to-stl?utm_source=pypi&utm_medium=listing&utm_campaign=gcode2mesh>`_,
which runs the same conversion in the browser if you would rather not install
anything.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

from .mesh import DEFAULT_RADIUS, paths_to_mesh
from .parser import has_extrusion_axis, parse_paths

__all__ = [
    "convert",
    "parse_paths",
    "paths_to_mesh",
    "has_extrusion_axis",
    "DEFAULT_RADIUS",
    "__version__",
]

__version__ = "0.1.0"

log = logging.getLogger(__name__)


def convert(
    input_path: str,
    output_path: str,
    radius: float = DEFAULT_RADIUS,
    file_type: Optional[str] = None,
) -> str:
    """Convert a G-code file to a mesh file.

    Args:
        input_path: A ``.gcode`` or ``.nc`` file.
        output_path: Destination; the extension selects the format.
        radius: Half the deposited bead width, in the file's units (usually mm).
        file_type: Override the format instead of taking it from the extension.

    Returns:
        ``output_path``.

    Raises:
        FileNotFoundError: If ``input_path`` does not exist.
        ValueError: If the file has no usable moves, or the result is empty.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(input_path)

    paths = parse_paths(input_path)
    mesh = paths_to_mesh(paths, radius=radius)

    if mesh is None or len(mesh.faces) == 0:
        raise ValueError("reconstruction produced no faces")

    mesh.fix_normals()
    ext = file_type or os.path.splitext(output_path)[1].lower().lstrip(".")
    if not ext:
        raise ValueError("cannot infer output format: give an extension or file_type")

    mesh.export(output_path, file_type=ext)
    log.info("wrote %s (%d bytes)", output_path, os.path.getsize(output_path))
    return output_path
