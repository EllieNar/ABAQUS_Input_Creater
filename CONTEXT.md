## CONTEXT.md

This file is intended to record:
- A concise summary of what solutions/approaches were explored in latest query
- Durable project decisions
- Accepted engineering assumptions
- Validation results
- Unresolved issues

Every entry should begin with the following formatting:
- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
		DD / MM / YY  - TIME
- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #

- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
		17 / 12 / 26  - 12:29
- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
## SIMP raster pixel-grid orphan mesh

Implemented a standard-library PNG reader, deterministic pixel-grid mesh API,
and Tkinter application for generating mesh-only Abaqus input files. Black
pixels are solid; white pixels are void; alpha is ignored. The solid pixel
bounding box maps to the supplied length and height. S4, S8R, and S8R5
connectivities are supported, with subdivisions when a source pixel exceeds
the maximum element size. Abaqus model import and element syntax references
are documented in docs/SIMP_mesher.md. User approved the image interpretation,
physical dimensions, and pixel-grid approach. Automated tests are in
tests/test_simp_mesher.py. `PYTHONPATH=src pytest` could not run because pytest
is not installed in the active Python; the configured Conda environment could
not be used because no writable environment directory is configured. Python
compilation and manual integration checks on the supplied image passed.
