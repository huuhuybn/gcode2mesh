"""Tests for parsing and reconstruction.

The fixtures are tiny on purpose: a five-layer square wall in FDM dialect and a
square pocket in CNC dialect. Between them they cover the branch that actually
broke in production — telling the two dialects apart.
"""

from __future__ import annotations

import os

import pytest

from gcode2mesh import convert, has_extrusion_axis, parse_paths
from gcode2mesh.mesh import paths_to_mesh

HERE = os.path.dirname(__file__)
FDM = os.path.join(HERE, "fixtures", "square_wall.gcode")
CNC = os.path.join(HERE, "fixtures", "pocket_cnc.nc")


def test_detects_fdm_dialect():
    assert has_extrusion_axis(FDM) is True


def test_detects_cnc_dialect():
    """A bare 'E' inside a comment must not read as an extrusion axis."""
    assert has_extrusion_axis(CNC) is False


def test_fdm_drops_travel_moves():
    paths = parse_paths(FDM)
    # Five layers, each one continuous extrusion run broken by a G0 travel.
    assert len(paths) == 5
    for path in paths:
        assert len(path) >= 2


def test_cnc_keeps_cutting_moves():
    paths = parse_paths(CNC)
    assert paths
    assert sum(len(p) for p in paths) >= 4


def test_empty_file_is_rejected(tmp_path):
    empty = tmp_path / "empty.gcode"
    empty.write_text("; nothing but a comment\n")
    with pytest.raises(ValueError):
        parse_paths(str(empty))


def test_mesh_has_geometry():
    mesh = paths_to_mesh(parse_paths(FDM))
    assert len(mesh.faces) > 0
    assert len(mesh.vertices) > 0


def test_convert_writes_stl(tmp_path):
    out = tmp_path / "wall.stl"
    convert(FDM, str(out))
    assert out.exists()
    # An STL with no triangles is 84 bytes of header; anything real is larger.
    assert out.stat().st_size > 84


def test_missing_input_raises():
    with pytest.raises(FileNotFoundError):
        convert("does-not-exist.gcode", "out.stl")
