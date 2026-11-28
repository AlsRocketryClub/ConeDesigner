# ConeDesigner

A small Python application for designing a rocket / nosecone profile and
exporting flat **gore** sheets that can be printed, taped together and cut out
in fiberglass (or paper/cardboard).

A gore is a narrow surface strip running from the nosecone tip to the base.
`ConeDesigner` develops the curved surface of a body-of-revolution nosecone into a
2‑D pattern using a geometric flattening that preserves meridian length and
circumferential width at each station.

## Supported nosecone shapes

* Conical
* Tangent ogive
* Elliptical
* Parabolic (adjustable shape factor `k`)
* Power series (adjustable exponent `n`)
* Von Kármán / LV-Haack

## Installation

Requires Python 3.9+.

```bash
cd ConeDesigner
python -m pip install -e .
```

## Running the GUI

```bash
python main.py
```

## Prebuilt executables

GitHub Actions builds a Windows `.exe` and a Linux `.AppImage` for tagged
releases. Create a release by pushing a version tag:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The executables are also available as workflow artifacts from the
**Build release executables** workflow, including manual workflow runs.

### Run directly

- **Windows:** download `ConeDesigner.exe` and double-click it. It is a portable,
  standalone executable and does not require a separate Python installation.
- **Linux:** download `ConeDesigner-x86_64.AppImage`, mark it executable, and
  run it:

  ```bash
  chmod +x ConeDesigner-x86_64.AppImage
  ./ConeDesigner-x86_64.AppImage
  ```

The GUI lets you:

* set length, diameter and shape,
* choose the number of gores and side overlap,
* preview the side profile and developed gore,
* export a multi-page PDF (one gore per page, with a profile summary page),
* export a single-page SVG.

PDF export supports:

* **Fit to page** — scales the gore to fit on the selected paper size.
* **1:1 scale** — prints at full size. If the gore is larger than the page it
  is automatically split into tiled pages with a small overlap so the sheets
  can be aligned and taped together.

## Units

All dimensions in the program are **millimetres**. When you export to PDF the
page sizes are also in mm, so the printed output matches the dimensions shown.

## Example (scripted)

```python
from conedesigner.nosecone import NoseCone
from conedesigner.gore import GorePattern
from conedesigner.exporter import export_pdf

nosecone = NoseCone(length=300, diameter=100, shape="ogive")
pattern = GorePattern(nosecone, num_gores=8, overlap=10)
export_pdf(
    nosecone,
    pattern,
    "gores.pdf",
    count=8,
    page="A4",
    orientation="auto",
    scale_mode="1:1",
)
```

## Notes

* The flattening is a very good approximation for the narrow gores typical of
  fiberglass work (6–12 gores). It is exact for a cone.
* The exported **outer** solid line includes the requested side overlap. The
  dashed **inner** line shows the true edge of the surface strip.
* Always do a test print and check critical dimensions before cutting expensive
  fiberglass.

## License

This project is licensed under the [MIT License](LICENSE).
