# Meshing a pixel image created using SIMP

SIMP (Solid Isotropic Material with Penalisation) can produce a pixelated
topology. The sample image is `tests/SIMP/Inputs/261217_example_1.png`.

## Application

Launch the Tkinter application from the repository root:

```text
python -m abaqus_file_creator.simp
```

The app accepts a PNG, solid length in the x direction, solid height in the y
direction, maximum element size, Abaqus shell element type, and `.inp` output
path. The image may include white margins: length and height describe the
bounding box from the first to last solid (black) pixel, not the full raster
dimensions. The black-pixel bounding box is mapped to `(0, 0, 0)` through
`(length, height, 0)`; pixel rows are flipped so the top of the image has the
largest y coordinate.

The PNG reader ignores alpha and converts pixels to luminance. Pixels with
luminance below 128 are solid. Pale pixels are treated as void. Only the solid
pixel cells are meshed. The raster cell proportions are stretched to fit the
entered length and height.

The mesh is a quadrilateral pixel grid. The maximum element size is an upper
bound: a source pixel is subdivided along x and/or y if its scaled physical
dimensions exceed the limit. Neighboring elements share corner and midside
nodes. There is no pixel merging or boundary smoothing, so the pixelated shape
is retained. Node and element labels are deterministic.

Element choices are:

- `S4`: four-node, linear quadrilateral shell element.
- `S8R`: eight-node, quadratic quadrilateral shell element with reduced
  integration.
- `S8R5`: eight-node, quadratic quadrilateral shell element with five degrees
  of freedom where possible.

The generated input file defines the mesh as a part and one instance and
includes no material, section, assembly loading, boundary conditions, or
analysis step. Those are added manually in Abaqus/CAE. Abaqus/CAE supports
importing nodes and elements from an input file using **File > Import >
Model**; the exact supported keyword behavior follows the installed Abaqus
version.

The app uses Python's standard library and does not import Abaqus Python
modules. The core mesh API also works without a graphical display:

```python
from abaqus_file_creator.simp import mesh_from_image, write_inp

mesh = mesh_from_image(
    "tests/SIMP/261217_example_1.png",
    length=100.0,
    height=50.0,
    max_element_size=2.0,
    element_type="S4",
)
write_inp(mesh, "simp_mesh.inp")
```

## Abaqus references

The input writer follows Abaqus' node and element definitions and the model
import workflow:

- [Node definition](https://docs.software.vt.edu/abaqusv2025/English/SIMACAEMODRefMap/simamod-c-node.htm)
- [Element definition](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEMODRefMap/simamod-c-element.htm)
- [Importing a model from an Abaqus input file](https://docs.software.vt.edu/abaqusv2026/English/SIMACAECAERefMap/simacae-c-impinputfiles.htm)
- [Choosing a shell element](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEELMRefMap/simaelm-c-shellelem.htm)

The beam-methodology PDF is not used to infer an image threshold, pixel
interpretation, or meshing algorithm. Those choices follow the user-approved
requirements above.
