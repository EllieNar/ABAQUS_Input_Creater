# Abaqus File Creator

Python package for generating deterministic Abaqus input files. The core
package does not require Abaqus/CAE or Excel.

## SIMP image mesher

The SIMP mesher provides a small desktop app that turns a black-and-white PNG
into a mesh-only Abaqus `.inp` file. It meshes dark pixels as solid and omits
light pixels. The app scales the bounding box of the solid pixels to the
entered length and height; blank margins in the source image do not affect
the model dimensions. Coordinates lie in the XY plane at Z = 0.

Start the app from the repository root after installing the package:

```text
python -m pip install -e .
python -m abaqus_file_creator.simp
```

The app asks for image, solid length, solid height, maximum element size,
element type, and output path. Each solid source pixel forms a pixel-grid
quadrilateral. A pixel is subdivided as needed so its element dimensions do
not exceed the maximum element size. Element choices are S4 (linear), S8R,
and S8R5 (quadratic). The generated file contains nodes, elements, and a part
instance for import into Abaqus/CAE. It does not define material, shell
section, loads, boundary conditions, or analysis steps; add those in CAE.

The default image is `tests/SIMP/261217_example_1.png` when running from the
repository checkout.

## Development environment

The supported Python version is 3.12. Create the development environment with:

```text
conda env create -f environment.yml
conda activate abaqus-file-creator
```

Run the tests with:

```text
pytest
```
