## Meshing a pixel image created using SIMP

SIMP (Solid Isotropic Material with Penalisation) is used to create a pixelated image. As an example, see tests/SIMP/261217_example_1.

Create a sub-package which takes the image and produces an orphan mesh (.inp) that can be loaded as an ABAQUS model.

The user provides:
- The image (default to tests/SIMP/261217_example_1)
- The maximum element size
- The type of mesh (structured, sweep, free)
- The type of element (S4, S8R5, S8R)

All material, section, assembly, boundary and loading properties / conditions will be added manually in the .cae model, and does not need to be included in the programme.


