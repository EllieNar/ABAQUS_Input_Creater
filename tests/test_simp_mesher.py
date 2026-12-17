"""Tests for pixel-grid SIMP orphan mesh generation."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

import pytest

from abaqus_file_creator.simp import mesh_from_image, write_inp
from abaqus_file_creator.simp.image import PNG_SIGNATURE, read_solid_mask


def _write_rgba_png(path: Path, rows: list[list[tuple[int, int, int, int]]]) -> None:
    height = len(rows)
    width = len(rows[0])
    raw = b"".join(
        b"\x00" + bytes(channel for pixel in row for channel in pixel)
        for row in rows
    )

    def chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    data = PNG_SIGNATURE
    data += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(raw))
    data += chunk(b"IEND", b"")
    path.write_bytes(data)


def _single_pixel_image(path: Path) -> None:
    white = (255, 255, 255, 255)
    black = (0, 0, 0, 0)  # Alpha is intentionally transparent.
    _write_rgba_png(path, [[white, white, white], [white, black, white], [white, white, white]])


def test_mask_uses_dark_pixels_and_ignores_alpha(tmp_path: Path) -> None:
    image = tmp_path / "binary.png"
    _single_pixel_image(image)

    mask = read_solid_mask(image)

    assert mask == [[False, False, False], [False, True, False], [False, False, False]]


def test_s4_mesh_maps_solid_bounds_and_subdivides_to_maximum_size(tmp_path: Path) -> None:
    image = tmp_path / "single-pixel.png"
    _single_pixel_image(image)

    mesh = mesh_from_image(image, length=4, height=2, max_element_size=1, element_type="S4")

    assert mesh.pixel_bounds == (1, 1, 1, 1)
    assert len(mesh.elements) == 8
    assert all(len(connectivity) == 4 for _, connectivity in mesh.elements)
    assert min(node[1] for node in mesh.nodes) == 0
    assert max(node[1] for node in mesh.nodes) == 4
    assert min(node[2] for node in mesh.nodes) == 0
    assert max(node[2] for node in mesh.nodes) == 2
    assert max(abs(mesh.nodes[connectivity[1] - 1][1] - mesh.nodes[connectivity[0] - 1][1]) for _, connectivity in mesh.elements) <= 1
    assert len({label for label, *_ in mesh.nodes}) == len(mesh.nodes)
    assert len({label for label, _ in mesh.elements}) == len(mesh.elements)
    known_nodes = {label for label, *_ in mesh.nodes}
    for _, connectivity in mesh.elements:
        assert set(connectivity) <= known_nodes
        corners = [mesh.nodes[label - 1] for label in connectivity]
        twice_area = sum(
            corners[i][1] * corners[(i + 1) % 4][2]
            - corners[(i + 1) % 4][1] * corners[i][2]
            for i in range(4)
        )
        assert twice_area > 0


@pytest.mark.parametrize("element_type", ["S8R", "S8R5"])
def test_quadratic_connectivity_has_eight_shared_nodes(tmp_path: Path, element_type: str) -> None:
    image = tmp_path / "single-pixel.png"
    _single_pixel_image(image)

    mesh = mesh_from_image(image, length=4, height=2, max_element_size=1, element_type=element_type)

    assert len(mesh.elements) == 8
    assert all(len(connectivity) == 8 for _, connectivity in mesh.elements)
    assert len(mesh.nodes) == 45


def test_mesh_and_input_file_are_deterministic(tmp_path: Path) -> None:
    image = tmp_path / "single-pixel.png"
    _single_pixel_image(image)
    mesh = mesh_from_image(image, 1, 1, 1, "S4")

    first = write_inp(mesh, tmp_path / "first.inp")
    second = write_inp(mesh, tmp_path / "second.inp")

    assert first.read_bytes() == second.read_bytes()
    text = first.read_text(encoding="ascii")
    assert "*ELEMENT, TYPE=S4, ELSET=SOLID" in text
    assert "*ASSEMBLY, NAME=ASSEMBLY" in text
    assert "*SHELL SECTION" not in text


def test_supplied_example_uses_solid_pixel_bounds() -> None:
    image = Path(__file__).parent / "SIMP" / "261217_example_1.png"

    mesh = mesh_from_image(image, length=10, height=5, max_element_size=1)

    assert mesh.pixel_bounds == (14, 68, 683, 402)
    assert len(mesh.elements) == 119744


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf")])
def test_mesh_rejects_nonpositive_or_nonfinite_dimensions(tmp_path: Path, value: float) -> None:
    image = tmp_path / "single-pixel.png"
    _single_pixel_image(image)

    with pytest.raises(ValueError):
        mesh_from_image(image, value, 1, 1)
