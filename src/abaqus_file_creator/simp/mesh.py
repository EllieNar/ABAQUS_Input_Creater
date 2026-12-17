"""Deterministic pixel-grid orphan mesh generation."""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil, isfinite
from pathlib import Path

from abaqus_file_creator.simp.image import read_solid_mask


@dataclass(frozen=True)
class Mesh:
    """A planar quadrilateral mesh with Abaqus node and element labels."""

    nodes: tuple[tuple[int, float, float, float], ...]
    elements: tuple[tuple[int, tuple[int, ...]], ...]
    element_type: str
    width: float
    height: float
    pixel_bounds: tuple[int, int, int, int]


def mesh_from_image(
    image_path: str | Path,
    length: float,
    height: float,
    max_element_size: float,
    element_type: str = "S4",
) -> Mesh:
    """Mesh dark pixels and scale their bounding box to ``length`` × ``height``.

    Each dark source pixel is represented by a quadrilateral. If the physical
    size of a source pixel exceeds ``max_element_size``, it is uniformly
    subdivided in the relevant direction. Light pixels are omitted.
    """
    for name, value in (("length", length), ("height", height), ("max_element_size", max_element_size)):
        if not isinstance(value, (int, float)) or not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a positive number.")
    if element_type not in {"S4", "S8R", "S8R5"}:
        raise ValueError("element_type must be S4, S8R, or S8R5.")

    mask = read_solid_mask(image_path)
    solid_rows = [r for r, row in enumerate(mask) if any(row)]
    if not solid_rows:
        raise ValueError("The image contains no solid (dark) pixels.")
    solid_cols = [c for row in mask for c, solid in enumerate(row) if solid]
    row_min, row_max = solid_rows[0], solid_rows[-1]
    col_min, col_max = min(solid_cols), max(solid_cols)
    pixel_width = col_max - col_min + 1
    pixel_height = row_max - row_min + 1

    subdivisions_x = max(1, ceil((length / pixel_width) / max_element_size))
    subdivisions_y = max(1, ceil((height / pixel_height) / max_element_size))
    total_x = pixel_width * subdivisions_x
    total_y = pixel_height * subdivisions_y
    node_ids: dict[tuple[int, int], int] = {}
    nodes: list[tuple[int, float, float, float]] = []

    def node_at(x2: int, y2: int) -> int:
        key = (x2, y2)
        if key not in node_ids:
            label = len(nodes) + 1
            node_ids[key] = label
            x = (x2 / 2) * length / total_x
            y = (total_y - y2 / 2) * height / total_y
            nodes.append((label, x, y, 0.0))
        return node_ids[key]

    elements: list[tuple[int, tuple[int, ...]]] = []
    quadratic = element_type in {"S8R", "S8R5"}
    for r in range(row_min, row_max + 1):
        for c in range(col_min, col_max + 1):
            if not mask[r][c]:
                continue
            for sub_y in range(subdivisions_y):
                y0 = (r - row_min) * subdivisions_y + sub_y
                y1 = y0 + 1
                for sub_x in range(subdivisions_x):
                    x0 = (c - col_min) * subdivisions_x + sub_x
                    x1 = x0 + 1
                    corners = (
                        node_at(2 * x0, 2 * y1),
                        node_at(2 * x1, 2 * y1),
                        node_at(2 * x1, 2 * y0),
                        node_at(2 * x0, 2 * y0),
                    )
                    connectivity = corners
                    if quadratic:
                        midsides = (
                            node_at(x0 + x1, 2 * y1),
                            node_at(2 * x1, y0 + y1),
                            node_at(x0 + x1, 2 * y0),
                            node_at(2 * x0, y0 + y1),
                        )
                        connectivity += midsides
                    elements.append((len(elements) + 1, connectivity))

    return Mesh(
        nodes=tuple(nodes),
        elements=tuple(elements),
        element_type=element_type,
        width=float(length),
        height=float(height),
        pixel_bounds=(col_min, row_min, col_max, row_max),
    )


def write_inp(mesh: Mesh, output_path: str | Path) -> Path:
    """Write a mesh-only Abaqus input file suitable for model import."""
    destination = Path(output_path)
    if destination.suffix.lower() != ".inp":
        destination = destination.with_suffix(".inp")
    lines = [
        "*HEADING",
        "SIMP image pixel-grid orphan mesh",
        "*PART, NAME=SIMP_MESH",
        "*NODE, NSET=ALL_NODES",
    ]
    lines.extend(f"{label}, {x:.12g}, {y:.12g}, {z:.12g}" for label, x, y, z in mesh.nodes)
    lines.append(f"*ELEMENT, TYPE={mesh.element_type}, ELSET=SOLID")
    lines.extend(f"{label}, " + ", ".join(map(str, connectivity)) for label, connectivity in mesh.elements)
    lines.extend(
        [
            "*END PART",
            "*ASSEMBLY, NAME=ASSEMBLY",
            "*INSTANCE, NAME=SIMP_MESH-1, PART=SIMP_MESH",
            "*END INSTANCE",
            "*END ASSEMBLY",
            "",
        ]
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines), encoding="ascii", newline="\n")
    return destination
