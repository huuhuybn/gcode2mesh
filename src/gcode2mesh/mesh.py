"""Turning toolpaths into a mesh.

Two strategies, in order of preference:

1. **Voxel + marching cubes** (needs ``scipy`` and ``scikit-image``). The paths
   are rasterised into a grid, a distance transform gives the distance to the
   nearest deposited point, and the surface is taken at ``radius``. Overlapping
   beads fuse into one watertight-ish shell, which is what a printed part
   actually looks like.
2. **Tube fallback** (``trimesh`` only). Each segment becomes its own tube and
   the tubes are concatenated. Cheaper and dependency-free, but the beads do not
   merge, so the result is a bundle of touching tubes rather than a solid.

Install the ``voxel`` extra to get the first one.
"""

from __future__ import annotations

import logging
from typing import List, Sequence

__all__ = ["paths_to_mesh", "DEFAULT_RADIUS", "MAX_FALLBACK_PATHS"]

log = logging.getLogger(__name__)

#: Half the width of the deposited bead, in the file's own units (usually mm).
#: 0.2 matches a 0.4 mm nozzle, the most common FDM setup.
DEFAULT_RADIUS = 0.2

#: The tube fallback builds one mesh per path and concatenates, which is
#: memory-hungry. Past this many paths only the longest are kept — the short
#: ones contribute the least shape per byte.
MAX_FALLBACK_PATHS = 2000

#: Cap on the voxel grid's longest axis. The grid is dense, so cost grows with
#: the cube of this; 250 keeps a large print inside a few hundred MB.
MAX_GRID_STEPS = 250


def _voxel_mesh(paths: Sequence[Sequence[Sequence[float]]], radius: float):
    """Reconstruct via voxelisation. Returns None if the optional deps are absent."""
    try:
        import numpy as np
        import trimesh
        from scipy.ndimage import distance_transform_edt
        from skimage.measure import marching_cubes
    except ImportError:
        log.debug("scipy/scikit-image not installed, skipping voxel reconstruction")
        return None

    points = np.vstack([np.asarray(p, dtype=float) for p in paths])
    lo = points.min(axis=0) - radius * 2
    hi = points.max(axis=0) + radius * 2

    longest = float(np.max(hi - lo))
    # Never let a voxel be smaller than the bead it is meant to represent, and
    # never let the grid exceed MAX_GRID_STEPS on its longest axis.
    voxel = max(radius * 1.5, longest / MAX_GRID_STEPS)
    shape = np.ceil((hi - lo) / voxel).astype(int) + 1
    log.debug("voxel grid %s at %.4f units", tuple(shape), voxel)

    grid = np.zeros(shape, dtype=np.uint8)
    for path in paths:
        pts = np.asarray(path, dtype=float)
        for a, b in zip(pts[:-1], pts[1:]):
            span = float(np.linalg.norm(b - a))
            # Sample twice per voxel so no cell is stepped over.
            steps = max(2, int(np.ceil(span / (voxel * 0.5))))
            t = np.linspace(0.0, 1.0, steps)[:, None]
            samples = a * (1 - t) + b * t
            idx = np.round((samples - lo) / voxel).astype(int)
            idx = np.clip(idx, 0, shape - 1)
            grid[idx[:, 0], idx[:, 1], idx[:, 2]] = 1

    if not grid.any():
        return None

    distances = distance_transform_edt(1 - grid)
    verts, faces, _normals, _values = marching_cubes(distances, level=radius / voxel)
    verts = verts * voxel + lo
    mesh = trimesh.Trimesh(vertices=verts, faces=faces)
    log.info("voxel mesh: %d vertices, %d faces", len(verts), len(faces))
    return mesh


def _tube_mesh(paths: Sequence[Sequence[Sequence[float]]]):
    """Reconstruct by sweeping a tube along each path."""
    import numpy as np
    import trimesh

    ordered = sorted(paths, key=len, reverse=True)
    if len(ordered) > MAX_FALLBACK_PATHS:
        log.warning(
            "%d paths is too many for the tube fallback; keeping the %d longest",
            len(ordered),
            MAX_FALLBACK_PATHS,
        )
        ordered = ordered[:MAX_FALLBACK_PATHS]

    meshes = []
    for path in ordered:
        pts = np.asarray(path, dtype=float)
        if len(pts) < 2:
            continue
        try:
            path3d = trimesh.path.Path3D(
                entities=[
                    trimesh.path.entities.Line([i, i + 1]) for i in range(len(pts) - 1)
                ],
                vertices=pts,
            )
            swept = path3d.to_3D() if hasattr(path3d, "to_3D") else None
            if swept is not None and len(getattr(swept, "vertices", [])) > 0:
                meshes.append(swept)
        except Exception:  # noqa: BLE001 - one bad path must not lose the rest
            continue

    if not meshes:
        raise ValueError("could not build a mesh from the parsed toolpaths")

    log.info("tube mesh from %d paths", len(meshes))
    return trimesh.util.concatenate(meshes)


def paths_to_mesh(
    paths: Sequence[Sequence[Sequence[float]]], radius: float = DEFAULT_RADIUS
):
    """Build a :class:`trimesh.Trimesh` from parsed toolpaths.

    Args:
        paths: Output of :func:`gcode2mesh.parser.parse_paths`.
        radius: Half the deposited bead width, in the file's units.

    Returns:
        A ``trimesh.Trimesh``.

    Raises:
        ValueError: If no geometry could be produced.
    """
    if not paths:
        raise ValueError("no toolpaths to convert")

    try:
        mesh = _voxel_mesh(paths, radius)
    except Exception as exc:  # noqa: BLE001 - fall back rather than fail outright
        log.warning("voxel reconstruction failed (%s), falling back to tubes", exc)
        mesh = None

    return mesh if mesh is not None else _tube_mesh(paths)
